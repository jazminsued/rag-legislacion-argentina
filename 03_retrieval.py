# %% [markdown]
r"""
# Etapa 3 · Recuperación sobre nuestro corpus (R3 · legislación nacional argentina)

Construimos el índice sobre el `documents.jsonl` fijado en la Etapa 1 y medimos, contra el conjunto
congelado en la Etapa 2, **qué piezas del pipeline se ganan su costo en este corpus**.

**Protocolo.** Congelamos la vara, movemos **una sola variable por fila** y leemos la tabla con una
cota de ruido declarada antes de mirar resultados. Las filas, en orden:

| fila | qué agrega | pregunta que responde |
|---|---|---|
| `bm25` | línea de base léxica (sin prefijo) | ¿cuánto se resuelve con coincidencia de palabras? |
| `dense` | línea de base densa (`BAAI/bge-m3`, sin prefijo) | ¿cuánto se resuelve por significado? |
| `+prefix` | prefijo contextual desde metadatos | ¿ayuda que cada chunk diga de qué norma y artículo es? |
| `+lexical` | BM25 fusionado con RRF (k = 60) | ¿se complementan los dos canales? |
| `+rerank` | cross-encoder multilingüe sobre los hijos | ¿vale la pena reordenar? |
| `+parent` | se entrega el artículo (padre) en vez del chunk | ¿muchos hijos o pocos padres, con los mismos tokens? |
| `+meta_filter` | filtro por norma nombrada en la pregunta | ¿ayuda restringir a la familia de una norma? |

**Lo que fijamos antes de ver números** (y por qué):

- **Presupuesto de entrega:** 3.000 tokens del generador (`qwen3:8b`) por pregunta, igual en todas
  las filas. Comparamos por presupuesto, no por `k` (trampa "el mismo k").
- **Métricas primarias:** `answer_delivered` (la clave de respuesta llegó al texto entregado) y
  `sec@5` (la sección gold está entre las 5 primeras secciones). Las de documento se reportan,
  pero en este corpus un acierto de documento dice poco: el CCyC tiene 2.671 artículos.
- **Cota de ruido:** intervalo bootstrap del 95% por fila y test de signos exacto sobre las
  preguntas discordantes entre filas consecutivas. Reportamos sobre `test`.

**Qué NO cambia entre filas:** el corpus, los chunks, el embedder, el reranker, el presupuesto,
la cantidad de candidatos por canal. Los dos BM25 (con y sin prefijo) comparten la misma
normalización de identificadores.

Esta etapa **no llama al LLM**: solo usa el tokenizer de `qwen3:8b` para contar tokens. No hace
falta levantar Ollama.
"""

# %%
import environment  # importar primero: configura JAX, cachés y rutas

environment.summary()

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
import math
import random
import re
import time
import unicodedata

import numpy as np

import llm
import schema
from console import StageRun, clip, print_table, verdict
from schema import Document
from store import (ResultsLog, build_or_load, cached_matrix, check_manifest, read_jsonl,
                   sha256_json, write_jsonl, write_manifest)

SMOKE_TEST = False  # True: corpus smoke de la Etapa 1 + modelos chicos (los números no significan nada)
SEED = 1337
PROFILE = "smoke" if SMOKE_TEST else "full"
ART = environment.artifacts_dir(SMOKE_TEST)
DOCUMENTS_PATH = ART / "documents.jsonl"
INDEX_DIR = ART / "index"
RESULTS_PATH = ART / "results" / "03_retrieval.jsonl"

# --- modelos (tags fijados; las revisiones exactas se registran en el manifiesto) -----------------
if SMOKE_TEST:
    EMBEDDER = "intfloat/multilingual-e5-small"
    QUERY_PREFIX, PASSAGE_PREFIX = "query: ", "passage: "   # la familia e5 los exige
else:
    EMBEDDER = "BAAI/bge-m3"
    QUERY_PREFIX, PASSAGE_PREFIX = "", ""                   # bge-m3 no usa prefijos de instrucción
RERANKER = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"   # multilingüe; uno solo-inglés empeora el español
GENERATOR = "qwen3:8b"                                     # solo su tokenizer: contamos lo que se entrega

# --- parámetros del índice (§7.1 del enunciado; elegidos antes de ver resultados) -----------------
EMBED_MAX_SEQ = 512        # bge-m3 declara 8.192, pero nuestros hijos no pasan de ~300 tokens
RERANK_MAX_LEN = 512       # ventana real del cross-encoder
CHILD_TOKENS = 300         # tope del hijo en tokens DEL RERANKER, prefijo incluido
OVERLAP_TOKENS = 45        # ~15% de solapamiento entre hijos consecutivos de un mismo artículo
PARENT_MAX_TOKENS = 1200   # tope del padre en tokens DEL GENERADOR

# --- parámetros de la recuperación ---------------------------------------------------------------
N_CANDIDATES = 100         # candidatos por canal antes de fusionar
RRF_K = 60                 # constante del paper original: no se ajusta con 30 preguntas
RERANK_TOP = 50            # hijos que lee el cross-encoder
BUDGET_TOKENS = 3000       # entregados al generador, contados en SU tokenizer
MAX_SCAN = 60              # unidades que se intentan meter en el presupuesto antes de rendirse
TOKEN_TOLERANCE = 0.10     # aviso si dos filas consecutivas entregan >10% de tokens distintos
KS = (1, 5, 10)
N_BOOT = 2000

random.seed(SEED)
np.random.seed(SEED)

run = StageRun.start("03_retrieval", ART, profile=PROFILE, config={
    "embedder": EMBEDDER, "reranker": RERANKER, "generator_tokenizer": GENERATOR,
    "child_tokens": CHILD_TOKENS, "overlap_tokens": OVERLAP_TOKENS,
    "parent_max_tokens": PARENT_MAX_TOKENS, "n_candidates": N_CANDIDATES, "rrf_k": RRF_K,
    "rerank_top": RERANK_TOP, "budget_tokens": BUDGET_TOKENS, "seed": SEED})

if not DOCUMENTS_PATH.is_file():
    raise FileNotFoundError(f"No existe {DOCUMENTS_PATH}. Ejecutá primero la Etapa 1 con Drive montado.")

# %% [markdown]
r"""
## 1 · Corpus y vara congelada

`schema.load_eval(..., documents_path=...)` rechaza un conjunto editado **o** un corpus distinto
del que se usó para congelar. En `SMOKE_TEST` el corpus es otro (el subconjunto de la Etapa 1), así
que solo verificamos el congelamiento de la vara y descartamos las preguntas cuyo gold no está en
el corpus smoke.
"""

# %%
documents = read_jsonl(DOCUMENTS_PATH, Document)
docs_by_id = {d.doc_id: d for d in documents}
corpus_sha = schema.documents_hash(documents)
print(f"corpus: {len(documents)} documentos, {sum(len(d.sections) for d in documents):,} secciones")
print("hash del corpus:", corpus_sha)

ev = schema.load_eval("eval", documents_path=None if SMOKE_TEST else DOCUMENTS_PATH)
print("vara congelada:", ev.key()[:16], "·", len(ev.items), "preguntas,", len(ev.dialogues), "diálogos")
run.note("corpus_sha256", corpus_sha)
run.note("eval_key", ev.key())

# %% [markdown]
r"""
## 2 · El conjunto de consultas

Dos fuentes, que se reportan **por separado**:

1. **Las 41 preguntas de un solo turno** (`single_turn.jsonl`). La tabla principal se calcula
   sobre las de `split == "test"`.
2. **Las reescrituras oráculo de los diálogos** (`oracle_rewrite`, escritas y verificadas a mano en
   la Etapa 2). Son preguntas autónomas con gold de sección: una segunda muestra que reduce el
   ruido de la tabla principal. No reemplazan la Etapa 5: acá no hay historial.
"""


# %%
@dataclass
class Query:
    qid: str
    source: str            # "single_turn" | "rewrite"
    question: str
    category: str
    split: str
    answerable: bool
    gold_docs: frozenset
    gold_sections: frozenset
    answer_key: tuple


queries: list[Query] = []
for it in ev.items:
    queries.append(Query(it.item_id, "single_turn", it.question, it.category, it.split, it.answerable,
                         frozenset(g.doc_id for g in it.gold),
                         frozenset(g.section_id for g in it.gold if g.section_id),
                         tuple(it.answer_key or ())))
for dlg in ev.dialogues:
    for t in dlg.turns:
        if not t.oracle_rewrite:
            continue
        queries.append(Query(f"{dlg.dialogue_id}/t{t.turn}", "rewrite", t.oracle_rewrite,
                             f"rewrite:{t.depends_on}", dlg.split, t.answerable,
                             frozenset(g.doc_id for g in t.gold),
                             frozenset(g.section_id for g in t.gold if g.section_id),
                             tuple(t.answer_key or ())))

if SMOKE_TEST:
    present = {s.section_id for d in documents for s in d.sections}
    before = len(queries)
    queries = [q for q in queries if not q.answerable or q.gold_sections <= present]
    print(f"SMOKE: {before - len(queries)} consultas descartadas (gold fuera del corpus smoke)")

print(Counter((q.source, q.split) for q in queries))
print(Counter(q.category for q in queries if q.source == "single_turn"))

# %% [markdown]
r"""
## 3 · Modelos

Cargamos el embedder y el reranker (los dos entran holgados en la T4: ~2,3 GB y ~0,5 GB en fp16) y
el tokenizer del generador. Registramos el **commit exacto** de cada modelo en HuggingFace: un tag
puede moverse, un commit no.
"""

# %%
from huggingface_hub import HfApi
from sentence_transformers import CrossEncoder, SentenceTransformer


def hf_revision(repo: str) -> str:
    return HfApi().model_info(repo).sha


DEVICE = environment.device()
EMBEDDER_REV = hf_revision(EMBEDDER)
RERANKER_REV = hf_revision(RERANKER)

embedder = SentenceTransformer(EMBEDDER, revision=EMBEDDER_REV, device=DEVICE)
embedder.max_seq_length = EMBED_MAX_SEQ
if DEVICE == "cuda":
    embedder.half()
reranker = CrossEncoder(RERANKER, revision=RERANKER_REV, max_length=RERANK_MAX_LEN, device=DEVICE)

rerank_tok = reranker.tokenizer
embed_tok = embedder.tokenizer


def n_rerank(texts: list[str]) -> list[int]:
    return [len(x) for x in rerank_tok(texts, add_special_tokens=False)["input_ids"]]


def n_embed(texts: list[str]) -> list[int]:
    return [len(x) for x in embed_tok(texts, add_special_tokens=False)["input_ids"]]


def n_gen(text: str) -> int:
    n = llm.count_tokens(text, GENERATOR)
    if n is None:
        raise RuntimeError(f"sin tokenizer para {GENERATOR}: agregalo a llm.HF_TOKENIZERS")
    return n


print(f"embedder {EMBEDDER}@{EMBEDDER_REV[:10]} · reranker {RERANKER}@{RERANKER_REV[:10]} · device {DEVICE}")
environment.gpu_report("modelos cargados")
run.note("models", {"embedder": EMBEDDER, "embedder_revision": EMBEDDER_REV,
                    "reranker": RERANKER, "reranker_revision": RERANKER_REV,
                    "generator_tokenizer": llm.HF_TOKENIZERS.get(GENERATOR)})

# %% [markdown]
r"""
## 4 · Hijos, padres y prefijo contextual

- **Padre = el artículo** (la sección de la Etapa 1), con tope de 1.200 tokens del generador. Un
  artículo más largo (hay de hasta ~19.600 tokens) se parte en varios padres consecutivos.
- **Hijo = un pedazo del artículo** de hasta 300 tokens del reranker, **prefijo incluido**,
  cortado en límites de párrafo; si un párrafo no entra, por oraciones; si una oración no entra,
  por palabras. Solapamiento de ~45 tokens entre hijos del mismo artículo. Un hijo nunca cruza
  dos artículos.
- **Prefijo contextual** armado con plantilla desde los metadatos (no lo escribe un LLM):
  `Ley 24.240 · DEFENSA DEL CONSUMIDOR · Artículo 8 bis · 1993 · vigente`. Lleva el número de la
  norma, porque las preguntas citan "la ley 24.240" y el cuerpo del artículo casi nunca lo repite;
  y lleva el año y el estado derivado en la Etapa 1, porque el corpus mezcla versiones viejas y
  nuevas de las mismas reglas.

Los hijos se dimensionan **con** el prefijo puesto, así la fila sin prefijo y la fila con prefijo
usan exactamente los mismos cortes: lo único que cambia es el texto que se indexa.
"""

# %%
RANK_NAMES = {"LEY": "Ley", "DEC": "Decreto", "DNU": "DNU", "DL": "Decreto-ley"}


def norm_label(doc_id: str) -> str:
    """`LEY-24240` -> `Ley 24.240`; `DEC-390-1976` -> `Decreto 390/1976`."""
    kind, _, rest = doc_id.partition("-")
    parts = rest.split("-")
    number = parts[0]
    if kind == "LEY" and number.isdigit() and len(number) > 3:   # las leyes se citan "24.240"
        number = f"{int(number):,}".replace(",", ".")
    label = f"{RANK_NAMES.get(kind, kind)} {number}"
    return label + (f"/{parts[1]}" if len(parts) > 1 else "")


def section_label(section) -> str:
    block = section.section_id.split("#", 1)[1].rsplit("/", 1)[0] if "/" in section.section_id else ""
    title = section.title or section.section_id.split("#", 1)[1]
    return f"{block.replace('anexo', 'Anexo ').strip()} {title}".strip() if block else title


def context_prefix(doc: Document, section) -> str:
    meta = doc.metadata
    year = (meta.date or "")[:4]
    state = {"current": "vigente", "superseded": "derogada"}.get(meta.status, meta.status)
    if getattr(meta, "partially_repealed", False):
        state = "derogada parcialmente"
    parts = [norm_label(doc.doc_id), doc.title, section_label(section), year, state]
    return " · ".join(p for p in parts if p)


assert norm_label("LEY-24240") == "Ley 24.240"
assert norm_label("DEC-390-1976") == "Decreto 390/1976"
print(context_prefix(docs_by_id[documents[0].doc_id], documents[0].sections[0]))

# %%
PARA_SPLIT = re.compile(r"\n+")
SENT_SPLIT = re.compile(r"(?<=[.;:])\s+")


def spans(text: str, start: int, end: int, pattern: re.Pattern) -> list[tuple[int, int]]:
    """Trozos no vacíos de text[start:end] separados por `pattern`, como offsets absolutos."""
    out, pos = [], start
    for m in pattern.finditer(text, start, end):
        if text[pos:m.start()].strip():
            out.append((pos, m.start()))
        pos = m.end()
    if text[pos:end].strip():
        out.append((pos, end))
    return out


def word_windows(text: str, start: int, end: int, limit: int) -> list[tuple[int, int]]:
    """Último recurso: ventanas de palabras de a lo sumo `limit` tokens del reranker."""
    words = [(m.start(), m.end()) for m in re.finditer(r"\S+", text[start:end])]
    counts = n_rerank([text[start + a:start + b] for a, b in words])
    out, lo, used = [], 0, 0
    for i, c in enumerate(counts):
        if used + c > limit and i > lo:
            out.append((start + words[lo][0], start + words[i - 1][1]))
            lo, used = i, 0
        used += c
    out.append((start + words[lo][0], start + words[-1][1]))
    return out


def units_of(text: str, start: int, end: int, limit: int) -> list[tuple[int, int, int]]:
    """(start, end, tokens) de unidades que entran en `limit`: párrafo > oración > palabras."""
    result = []
    paras = spans(text, start, end, PARA_SPLIT)
    for (a, b), n in zip(paras, n_rerank([text[a:b] for a, b in paras])):
        if n <= limit:
            result.append((a, b, n))
            continue
        sents = spans(text, a, b, SENT_SPLIT)
        for (c, d), m in zip(sents, n_rerank([text[c:d] for c, d in sents])):
            if m <= limit:
                result.append((c, d, m))
            else:
                ws = word_windows(text, c, d, limit)
                result.extend((x, y, k) for (x, y), k in zip(ws, n_rerank([text[x:y] for x, y in ws])))
    return result


def pack(units: list[tuple[int, int, int]], limit: int, overlap: int) -> list[tuple[int, int]]:
    """Agrupa unidades consecutivas en hijos de hasta `limit` tokens, con solapamiento."""
    chunks, cur = [], []
    for u in units:
        if cur and sum(x[2] for x in cur) + u[2] > limit:
            chunks.append((cur[0][0], cur[-1][1]))
            tail, used = [], 0
            for x in reversed(cur[1:]):          # nunca arrastra el hijo entero
                if used + x[2] > overlap:
                    break
                tail.insert(0, x)
                used += x[2]
            cur = tail if used + u[2] <= limit else []
        cur.append(u)
    if cur:
        chunks.append((cur[0][0], cur[-1][1]))
    return chunks


def marker(doc_id: str, section_id: str) -> str:
    return f"[{doc_id} · {section_id}]"


def build_index(path) -> None:
    children, parents = [], []
    for doc in documents:
        for sec in doc.sections:
            if not doc.text[sec.start:sec.end].strip():
                continue
            prefix = context_prefix(doc, sec)
            limit = CHILD_TOKENS - n_rerank([prefix + "\n"])[0]
            cuts = pack(units_of(doc.text, sec.start, sec.end, limit), limit, OVERLAP_TOKENS)
            # padres: el artículo entero si entra; si no, grupos consecutivos de hijos
            groups = [cuts]
            if n_gen(doc.text[sec.start:sec.end]) > PARENT_MAX_TOKENS:
                groups, cur = [], []
                for c in cuts:
                    if cur and n_gen(doc.text[cur[0][0]:c[1]]) > PARENT_MAX_TOKENS:
                        groups.append(cur)
                        cur = []
                    cur.append(c)
                groups.append(cur)
            k = 0
            for g, group in enumerate(groups):
                pid = sec.section_id if len(groups) == 1 else f"{sec.section_id}~p{g}"
                p_start, p_end = (sec.start, sec.end) if len(groups) == 1 else (group[0][0], group[-1][1])
                body = doc.text[p_start:p_end].strip()
                parents.append({"parent_id": pid, "doc_id": doc.doc_id, "section_id": sec.section_id,
                                "start": p_start, "end": p_end,
                                "gen_tokens": n_gen(marker(doc.doc_id, sec.section_id) + "\n" + body)})
                for a, b in group:
                    body = doc.text[a:b].strip()
                    children.append({"chunk_id": f"{sec.section_id}~c{k}", "doc_id": doc.doc_id,
                                     "section_id": sec.section_id, "parent_id": pid,
                                     "start": a, "end": b, "prefix": prefix,
                                     "gen_tokens": n_gen(marker(doc.doc_id, sec.section_id) + "\n" + body)})
                    k += 1
    write_jsonl(PARENTS_PATH, parents)
    write_manifest(PARENTS_PATH, INDEX_SPEC)
    write_jsonl(path, children)


CHUNKS_PATH = INDEX_DIR / "chunks.jsonl"
PARENTS_PATH = INDEX_DIR / "parents.jsonl"
INDEX_SPEC = {
    "corpus_sha256": corpus_sha,
    "chunker": {"unit": "article", "child_tokens": CHILD_TOKENS, "overlap_tokens": OVERLAP_TOKENS,
                "parent_max_tokens": PARENT_MAX_TOKENS, "split": "paragraph>sentence>words",
                "prefix_template": "norma · título · sección · año · estado (v1)"},
    "child_tokenizer": {"repo": RERANKER, "revision": RERANKER_REV},
    "parent_tokenizer": llm.HF_TOKENIZERS.get(GENERATOR),
}
t0 = time.time()
build_or_load(CHUNKS_PATH, INDEX_SPEC, build_index)
check_manifest(PARENTS_PATH, INDEX_SPEC)   # se escriben juntos: un padre viejo con hijos nuevos falla acá
children = read_jsonl(CHUNKS_PATH)
parents = {p["parent_id"]: p for p in read_jsonl(PARENTS_PATH)}
print(f"índice: {len(children):,} hijos, {len(parents):,} padres ({time.time() - t0:.0f} s)")


def child_body(c: dict) -> str:
    return docs_by_id[c["doc_id"]].text[c["start"]:c["end"]].strip()


def parent_body(p: dict) -> str:
    return docs_by_id[p["doc_id"]].text[p["start"]:p["end"]].strip()


plain_texts = [child_body(c) for c in children]
prefixed_texts = [c["prefix"] + "\n" + body for c, body in zip(children, plain_texts)]
child_idx = {c["chunk_id"]: i for i, c in enumerate(children)}
INDEX_KEY = sha256_json({**INDEX_SPEC, "n_children": len(children)})[:16]
run.note("index", {"children": len(children), "parents": len(parents), "key": INDEX_KEY})

# %% [markdown]
r"""
### Controles del índice

Antes de medir nada:

- **Cada id gold está en el índice** (si no, la pregunta puntúa 0 por un error nuestro, no del
  recuperador).
- **Ventana del reranker:** el cross-encoder lee 512 tokens de (consulta + hijo) y **descarta el
  resto en silencio**. Contamos en su propio tokenizer qué proporción de pares la supera.
- **Ventana del embedder:** lo mismo con `max_seq_length`.
"""

# %%
indexed_sections = {c["section_id"] for c in children}
missing_gold = sorted({s for q in queries for s in q.gold_sections} - indexed_sections)
if missing_gold:
    raise RuntimeError(f"ids gold que no están en el índice: {missing_gold}")
print("todos los ids gold están en el índice")

child_rr = n_rerank(prefixed_texts)
q_rr = n_rerank([q.question for q in queries])
pairs_over = sum(1 for c in child_rr for qn in q_rr if qn + c + 3 > RERANK_MAX_LEN)
child_emb = n_embed([PASSAGE_PREFIX + t for t in prefixed_texts])
gen_child = sorted(c["gen_tokens"] for c in children)
gen_parent = sorted(p["gen_tokens"] for p in parents.values())
pct = lambda xs, p: xs[min(len(xs) - 1, int(len(xs) * p))]

print(f"hijo (tokens del reranker, con prefijo): mediana {pct(sorted(child_rr), .5)} · "
      f"p95 {pct(sorted(child_rr), .95)} · máx {max(child_rr)}")
print(f"consulta más larga: {max(q_rr)} tokens del reranker")
print(verdict(pairs_over == 0,
              f"ningún par (consulta, hijo) supera {RERANK_MAX_LEN} tokens del reranker",
              f"{pairs_over:,} de {len(child_rr) * len(q_rr):,} pares superan {RERANK_MAX_LEN}: "
              "el reranker no lee su final"))
over_emb = sum(n + 2 > EMBED_MAX_SEQ for n in child_emb)
print(verdict(over_emb == 0, f"ningún hijo supera max_seq_length={EMBED_MAX_SEQ} del embedder",
              f"{over_emb} hijos se truncan en el embedder"))
print(f"tokens del generador · hijo: mediana {pct(gen_child, .5)}, máx {gen_child[-1]} · "
      f"padre: mediana {pct(gen_parent, .5)}, máx {gen_parent[-1]}")
over_parent = sum(n > PARENT_MAX_TOKENS + 20 for n in gen_parent)
print(verdict(over_parent == 0, f"ningún padre supera {PARENT_MAX_TOKENS} tokens del generador",
              f"{over_parent} padres superan el tope (un solo hijo más largo que el tope)"))
run.note("index_checks", {"rerank_pairs_over": pairs_over, "embed_over": over_emb,
                          "child_rerank_p95": pct(sorted(child_rr), .95),
                          "parent_gen_median": pct(gen_parent, .5)})

# %% [markdown]
r"""
## 5 · Canal denso

Dos matrices: hijos **sin** prefijo (fila `dense`) y **con** prefijo (filas siguientes).
`store.cached_matrix` las guarda en `ART/embeddings/` con una clave que incluye el modelo, su
revisión, los ids **y los textos**: un prefijo nuevo genera una matriz nueva, nunca reusa una vieja.
"""

# %%
ENCODER_SPEC = {"model": EMBEDDER, "revision": EMBEDDER_REV, "max_seq_length": EMBED_MAX_SEQ,
                "dtype": "fp16" if DEVICE == "cuda" else "fp32", "normalize": True,
                "passage_prefix": PASSAGE_PREFIX}


def encode_passages(texts: list[str]):
    return embedder.encode([PASSAGE_PREFIX + t for t in texts], batch_size=32,
                           normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)


def encode_query(text: str) -> np.ndarray:
    return embedder.encode([QUERY_PREFIX + text], normalize_embeddings=True,
                           convert_to_numpy=True, show_progress_bar=False)[0].astype(np.float32)


ids = [c["chunk_id"] for c in children]
t0 = time.time()
M_plain = cached_matrix("children-plain", ENCODER_SPEC, ids, plain_texts, encode_passages, art_dir=ART)
M_prefix = cached_matrix("children-prefix", ENCODER_SPEC, ids, prefixed_texts, encode_passages, art_dir=ART)
print(f"matrices {M_plain.shape} y {M_prefix.shape} en {time.time() - t0:.0f} s")
environment.gpu_report("después de embeber")

# %% [markdown]
r"""
## 6 · Canal léxico (BM25)

`bm25s` con stemmer de Snowball en español y stopwords. Lo que agregamos **para este corpus**:

- **Números de norma y de artículo.** "Ley 24.240", "ley 24240" y "Ley N° 24.240" tienen que ser
  el mismo token; "8º bis" y "8 bis" también ("8bis"). Sin esto, la pregunta escribe el número de
  una forma y el corpus de otra, y BM25 falla sin ningún error.
- **Acentos.** El corpus mezcla "ARTICULO" y "Artículo"; el stemmer los deja distintos
  (`articul` vs `artícul`). Sacamos las tildes antes de tokenizar.
- **Tokens de un carácter.** El patrón por defecto de `bm25s` descarta palabras de una letra o un
  dígito: "artículo 1" perdería el "1". Usamos `\b\w+\b`.
"""

# %%
import bm25s
import Stemmer

stemmer = Stemmer.Stemmer("spanish")


def strip_accents(text: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFD", text) if unicodedata.category(ch) != "Mn")


STOP = sorted({strip_accents(w) for w in
               "de la que el en y los se del las un por con no una su para es al lo como más".split()})
SUFFIXES = r"bis|ter|quater|quinquies|sexies|septies|octies"


def lexical_norm(text: str) -> str:
    t = strip_accents(text.lower())
    t = re.sub(r"(?<=\d)\s*[º°ª]", "", t)                     # 8º -> 8
    t = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", t)                 # 24.240 -> 24240
    t = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", t)                 # 1.000.000 (segunda pasada)
    t = re.sub(rf"\b(\d+)\s+({SUFFIXES})\b", r"\1\2", t)       # 8 bis -> 8bis
    t = re.sub(r"\barts?\.\s*", "articulo ", t)
    t = re.sub(r"\bn(?:ro\.?|[º°])\s*", " ", t)                # N° / Nro.
    return re.sub(r"[ \t]+", " ", t)


def lex_tokens(texts: list[str], return_ids: bool = True):
    return bm25s.tokenize([lexical_norm(t) for t in texts], stopwords=STOP, stemmer=stemmer,
                          token_pattern=r"(?u)\b\w+\b", return_ids=return_ids, show_progress=False)


assert lexical_norm("Ley N° 24.240, art. 8º bis") == "ley 24240, articulo 8bis"

bm25_plain, bm25_prefix = bm25s.BM25(), bm25s.BM25()
bm25_plain.index(lex_tokens(plain_texts), show_progress=False)
bm25_prefix.index(lex_tokens(prefixed_texts), show_progress=False)
bm25_plain.save(str(INDEX_DIR / "bm25_plain"))
bm25_prefix.save(str(INDEX_DIR / "bm25_prefix"))
print("BM25 indexado:", len(plain_texts), "hijos (sin prefijo y con prefijo)")


def bm25_scores(index: "bm25s.BM25", query: str) -> np.ndarray:
    tokens = lex_tokens([query], return_ids=False)[0]
    tokens = [t for t in tokens if t in index.vocab_dict]
    if not tokens:
        return np.zeros(len(children), dtype=np.float32)
    return np.asarray(index.get_scores(tokens), dtype=np.float32)


# %% [markdown]
r"""
## 7 · Filtro de metadatos (parseado de la pregunta)

Si la pregunta **nombra una norma**, restringimos la búsqueda a su *familia*: la norma más las que
la Etapa 1 registró como modificatorias suyas (`metadata.modifies`). La familia importa: el
artículo 245 **vigente** de la LCT está en la ley 27.802, no en la LCT.

Nombres reconocidos: las seis normas centrales por su nombre ("Ley de Contrato de Trabajo",
"Constitución", "Código Civil y Comercial", "Código Civil de Vélez", "Defensa del Consumidor",
"Ley General de Sociedades") y cualquier "ley NNNNN" que exista en el corpus. Si la pregunta no
nombra ninguna, el filtro no hace nada.

**Límite conocido, declarado antes de medir:** InfoLEG solo nos dio las modificatorias **de las
seis centrales**. Si la pregunta nombra una norma no central (ej. "la ley 23.472") y la respuesta
está en otra que la deroga, el filtro la excluye.
"""

# %%
CORE_NAMES = {
    "LEY-20744": [r"contrato de trabajo", r"\blct\b"],
    "LEY-24430": [r"constitucion"],
    "LEY-26994": [r"codigo civil y comercial", r"\bccyc\b"],
    "LEY-340": [r"codigo (?:civil )?de velez", r"velez sarsfield"],
    "LEY-24240": [r"defensa del consumidor"],
    "LEY-19550": [r"ley general de sociedades", r"ley de sociedades"],
}
families: dict[str, set[str]] = defaultdict(set)
for d in documents:
    families[d.doc_id].add(d.doc_id)
    for target in getattr(d.metadata, "modifies", None) or []:
        families[target].add(d.doc_id)


def parse_filter(question: str) -> set[str] | None:
    """Documentos permitidos según las normas nombradas en la pregunta; None = sin filtro."""
    q = lexical_norm(question)
    named = {core for core, pats in CORE_NAMES.items() if any(re.search(p, q) for p in pats)}
    for num in re.findall(r"\bley\s+(\d{3,5})\b", q):
        if f"LEY-{num}" in docs_by_id:
            named.add(f"LEY-{num}")
    if not named:
        return None
    return set().union(*(families[n] for n in named))


doc_of_child = np.array([c["doc_id"] for c in children])
filter_rows = []
for q in queries:
    allowed = parse_filter(q.question)
    if allowed is not None:
        kept = bool(q.gold_docs & allowed) if q.answerable else None   # el gold es un conjunto: alcanza uno
        filter_rows.append((q.qid, {"familia (docs)": len(allowed), "conserva el gold": kept,
                                    "pregunta": clip(q.question, 70)}))
print_table("Preguntas a las que el filtro les restringe la búsqueda",
            ["familia (docs)", "conserva el gold", "pregunta"], filter_rows, smoke=SMOKE_TEST,
            name_header="qid")
lost = [qid for qid, row in filter_rows if row["conserva el gold"] is False]
print(verdict(not lost, "el filtro nunca excluye el gold", f"el filtro excluye el gold en {lost}"))

# %% [markdown]
r"""
## 8 · Una función de recuperación, un flag por pieza

Si un flag pide una pieza que no está cargada, `retrieve` **lanza una excepción** (no la saltea:
una pieza que avisa y sigue produce una fila idéntica a la anterior, y leeríamos "sin efecto" en
una fila que nunca la corrió).

La salida es una lista ordenada de unidades (hijos o padres, sin repetir), y el ranking de cada
canal por separado para poder **abrir la caja** después.
"""


# %%
@dataclass(frozen=True)
class RetrievalConfig:
    dense: bool = True
    prefix: bool = False
    lexical: bool = False
    rerank: bool = False
    parent: bool = False
    metadata_filter: bool = False
    budget_tokens: int = BUDGET_TOKENS


def diff_rows(prev: RetrievalConfig, cur: RetrievalConfig) -> str:
    changed = [k for k, v in asdict(cur).items() if asdict(prev)[k] != v]
    if not changed:
        return "identical configuration -- a duplicate row, not a new one"
    return (f"one variable: {changed[0]}" if len(changed) == 1
            else f"{len(changed)} variables differ ({', '.join(changed)}) -- NOT a cumulative row")


def rrf(ranked_lists: list[list[int]], k: int = RRF_K) -> list[int]:
    scores: dict[int, float] = {}
    for ranking in ranked_lists:
        for rank, idx in enumerate(ranking, start=1):
            scores[idx] = scores.get(idx, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)


def top_n(scores: np.ndarray, n: int) -> list[int]:
    n = min(n, int(np.isfinite(scores).sum()))
    if n == 0:
        return []
    idx = np.argpartition(-scores, n - 1)[:n] if n < len(scores) else np.arange(len(scores))
    return [int(i) for i in idx[np.argsort(-scores[idx], kind="stable")] if np.isfinite(scores[i])]


def retrieve(query: str, cfg: RetrievalConfig) -> dict:
    if cfg.dense and (M_prefix if cfg.prefix else M_plain) is None:
        raise RuntimeError("dense=True but no embedding matrix is loaded")
    if cfg.lexical and (bm25_prefix if cfg.prefix else bm25_plain) is None:
        raise RuntimeError("lexical=True but no BM25 index is loaded")
    if cfg.rerank and reranker is None:
        raise RuntimeError("rerank=True but no reranker is loaded")
    if cfg.parent and not parents:
        raise RuntimeError("parent=True but no child -> parent map is loaded")
    if cfg.metadata_filter and not families:
        raise RuntimeError("metadata_filter=True but no document metadata is loaded")
    if not (cfg.dense or cfg.lexical):
        raise RuntimeError("a row needs at least one channel")

    mask = None
    if cfg.metadata_filter:
        allowed = parse_filter(query)
        if allowed is not None:
            mask = np.isin(doc_of_child, list(allowed))

    channels: dict[str, list[int]] = {}
    top_dense = None
    if cfg.dense:
        s = (M_prefix if cfg.prefix else M_plain) @ encode_query(query)
        if mask is not None:
            s = np.where(mask, s, -np.inf)
        channels["dense"] = top_n(s, N_CANDIDATES)
        top_dense = float(s[channels["dense"][0]]) if channels["dense"] else None
    if cfg.lexical:
        s = bm25_scores(bm25_prefix if cfg.prefix else bm25_plain, query)
        s = np.where(s > 0, s, -np.inf)                 # sin coincidencia léxica no es candidato
        if mask is not None:
            s = np.where(mask, s, -np.inf)
        channels["bm25"] = top_n(s, N_CANDIDATES)

    order = rrf(list(channels.values())) if len(channels) > 1 else next(iter(channels.values()))
    channels["fused"] = order
    top_rerank = None
    if cfg.rerank and order:
        head = order[:RERANK_TOP]
        texts = prefixed_texts if cfg.prefix else plain_texts
        scores = reranker.predict([(query, texts[i]) for i in head], show_progress_bar=False)
        ranked = [head[i] for i in np.argsort(-np.asarray(scores), kind="stable")]
        order = ranked + order[RERANK_TOP:]
        top_rerank = float(np.max(scores))
        channels["rerank"] = ranked

    units, seen = [], set()
    for i in order:
        c = children[i]
        uid = c["parent_id"] if cfg.parent else c["chunk_id"]
        if uid not in seen:
            seen.add(uid)
            units.append(uid)
    return {"units": units, "order": order, "channels": channels,
            "top_dense": top_dense, "top_rerank": top_rerank}


# %% [markdown]
r"""
## 9 · Entrega por presupuesto y métricas

**Entrega.** Recorremos las unidades en orden y metemos cada una (con su marcador
`[doc_id · section_id]`, que la Etapa 4 también usa) mientras entre en 3.000 tokens del generador.
Si una no entra, la salteamos y seguimos: las que vienen pueden ser más chicas.

**Métricas por pregunta:**

- `doc@k`, `sec@k`, `MRR`: sobre la lista de **secciones distintas** en orden de aparición. Así
  hijos y padres se comparan sobre la misma lista.
- `sec_delivered`: la sección gold está en lo que efectivamente se entregó.
- `answer_delivered`: alguna cadena de la clave de respuesta aparece en el texto entregado
  (minúsculas, sin tildes, espacios colapsados).
- `tokens`: los realmente entregados. `latency_ms`: de la consulta a la lista ordenada.
"""


# %%
def match_norm(text: str) -> str:
    t = strip_accents(text.lower()).replace("°", "º")
    return " ".join(t.split())


def deliver(units: list[str], cfg: RetrievalConfig) -> tuple[list[dict], int]:
    delivered, used = [], 0
    for uid in units[:MAX_SCAN]:
        if cfg.parent:
            p = parents[uid]
            item = {"doc_id": p["doc_id"], "section_id": p["section_id"], "tokens": p["gen_tokens"],
                    "text": parent_body(p)}
        else:
            c = children[child_idx[uid]]
            item = {"doc_id": c["doc_id"], "section_id": c["section_id"], "tokens": c["gen_tokens"],
                    "text": child_body(c)}
        if used + item["tokens"] > cfg.budget_tokens:
            continue
        delivered.append(item)
        used += item["tokens"]
    return delivered, used


def first_rank(seq: list[str], gold: frozenset) -> int | None:
    return next((r for r, x in enumerate(seq, 1) if x in gold), None)


def distinct(seq) -> list:
    return list(dict.fromkeys(seq))


def evaluate(q: Query, cfg: RetrievalConfig) -> dict:
    t0 = time.perf_counter()
    out = retrieve(q.question, cfg)
    latency = (time.perf_counter() - t0) * 1000
    delivered, used = deliver(out["units"], cfg)
    sections = distinct(children[i]["section_id"] for i in out["order"])
    metrics = {"tokens": used, "n_passages": len(delivered), "latency_ms": round(latency, 1),
               "top_dense": out["top_dense"], "top_rerank": out["top_rerank"]}
    channel_ranks = {}
    if q.answerable:
        docs_seq = [docs_by_id_of_section[s] for s in sections]
        sec_rank, doc_rank = first_rank(sections, q.gold_sections), first_rank(docs_seq, q.gold_docs)
        for k in KS:
            metrics[f"sec@{k}"] = int(sec_rank is not None and sec_rank <= k)
            metrics[f"doc@{k}"] = int(doc_rank is not None and doc_rank <= k)
        metrics["mrr_sec"] = 1 / sec_rank if sec_rank else 0.0
        metrics["mrr_doc"] = 1 / doc_rank if doc_rank else 0.0
        metrics["sec_rank"], metrics["doc_rank"] = sec_rank, doc_rank
        metrics["sec_delivered"] = int(any(d["section_id"] in q.gold_sections for d in delivered))
        text = match_norm("\n".join(d["text"] for d in delivered))
        metrics["answer_delivered"] = int(any(match_norm(k) in text for k in q.answer_key)) \
            if q.answer_key else None
        for name, ranking in out["channels"].items():
            channel_ranks[name] = first_rank(distinct(children[i]["section_id"] for i in ranking),
                                             q.gold_sections)
    return {"metrics": metrics, "channel_ranks": channel_ranks,
            "top_sections": sections[:5], "delivered": [d["section_id"] for d in delivered]}


docs_by_id_of_section = {c["section_id"]: c["doc_id"] for c in children}

# %% [markdown]
r"""
## 10 · Las filas

Cada fila acumulativa agrega **exactamente una pieza** a la anterior; `diff_rows` lo verifica y
corta la ejecución si no. Los resultados por pregunta y por fila se escriben en
`ART/results/03_retrieval.jsonl` con la clave de la vara congelada y del índice, así que una
corrida interrumpida se reanuda y una vara o un índice distintos nunca se mezclan.
"""

# %%
ROWS = [
    ("bm25", RetrievalConfig(dense=False, lexical=True)),
    ("dense", RetrievalConfig()),
    ("+prefix", RetrievalConfig(prefix=True)),
    ("+lexical", RetrievalConfig(prefix=True, lexical=True)),
    ("+rerank", RetrievalConfig(prefix=True, lexical=True, rerank=True)),
    ("+parent", RetrievalConfig(prefix=True, lexical=True, rerank=True, parent=True)),
    ("+meta_filter", RetrievalConfig(prefix=True, lexical=True, rerank=True, parent=True,
                                     metadata_filter=True)),
]
for (pname, prev), (name, cur) in zip(ROWS[1:], ROWS[2:]):
    d = diff_rows(prev, cur)
    print(f"{pname:>12} -> {name:<13} {d}")
    if not d.startswith("one variable"):
        raise RuntimeError(f"{name} no es una fila acumulativa: {d}")

log = ResultsLog(RESULTS_PATH, run_spec={
    "stage": "03_retrieval", "eval": ev.key(), "index": INDEX_KEY, "encoder": ENCODER_SPEC,
    "reranker": {"repo": RERANKER, "revision": RERANKER_REV, "max_length": RERANK_MAX_LEN},
    "n_candidates": N_CANDIDATES, "rrf_k": RRF_K, "rerank_top": RERANK_TOP, "max_scan": MAX_SCAN,
    "query_sets": ["single_turn", "oracle_rewrite"]})

t0 = time.time()
for name, cfg in ROWS:
    for q in queries:
        if log.done(name, q.qid):
            continue
        try:
            row = evaluate(q, cfg)
            log.write({"stage": "03_retrieval", "arm": name, "item_id": q.qid, "config": asdict(cfg),
                       "source": q.source, "category": q.category, "split": q.split,
                       "answerable": q.answerable, **row})
        except Exception as e:  # una falla es una fila, no un promedio silencioso de las demás
            log.write({"stage": "03_retrieval", "arm": name, "item_id": q.qid, "config": asdict(cfg),
                       "source": q.source, "category": q.category, "split": q.split,
                       "answerable": q.answerable, "metrics": {}, "error": f"{type(e).__name__}: {e}"})
    print(f"{name:>13}: listo ({time.time() - t0:.0f} s acumulados)")

rows_by_arm = {name: {r["item_id"]: r for r in log.rows(name)} for name, _ in ROWS}
errors = [(a, r["item_id"], r["error"]) for a, rs in rows_by_arm.items() for r in rs.values() if r.get("error")]
print(verdict(not errors, "ninguna consulta falló", f"{len(errors)} consultas con error: {errors[:5]}"))

# %% [markdown]
r"""
## 11 · Cota de ruido, declarada antes de leer la tabla

Con ~30 preguntas binarias, el intervalo del 95% de **una** fila abarca unos ±12-17 puntos. En una
comparación **pareada** solo informan las preguntas **discordantes** (las que cambiaron de
resultado): si `n` cambiaron y todas para el mismo lado, el test de signos bilateral da
`p = 2 · 0,5^n`. Hacen falta **al menos 6 discordantes en el mismo sentido** para `p < 0,05`.
"""


# %%
def sign_test(wins: int, losses: int) -> float:
    n = wins + losses
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(0, min(wins, losses) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def bootstrap_ci(values: list[float], n_boot: int = N_BOOT, seed: int = SEED) -> tuple[float, float]:
    if not values:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    arr = np.asarray(values, dtype=float)
    means = arr[rng.integers(0, len(arr), size=(n_boot, len(arr)))].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


for n in range(3, 8):
    print(f"{n} discordantes, todas para el mismo lado -> p = {sign_test(n, 0):.3f}")
print("intervalo de una fila con 30 preguntas al 85%:",
      tuple(round(x, 2) for x in bootstrap_ci([1] * 26 + [0] * 4)))


def select(source: str, split: str = "test", answerable: bool = True) -> list[Query]:
    return [q for q in queries if q.source == source and q.split == split and q.answerable == answerable]


def values(arm: str, qs: list[Query], metric: str) -> list[float]:
    out = []
    for q in qs:
        v = rows_by_arm[arm].get(q.qid, {}).get("metrics", {}).get(metric)
        if v is not None:
            out.append(float(v))
    return out


# %% [markdown]
r"""
## 12 · La tabla principal (preguntas de un turno, `test`)
"""


# %%
def main_table(qs: list[Query], title: str) -> list[tuple[str, dict]]:
    table = []
    for name, _ in ROWS:
        row = {}
        for m in ("doc@5", "sec@1", "sec@5", "sec@10", "mrr_sec", "sec_delivered", "answer_delivered"):
            vs = values(name, qs, m)
            row[m] = round(float(np.mean(vs)), 3) if vs else None
        lo, hi = bootstrap_ci(values(name, qs, "answer_delivered"))
        row["answer IC95"] = f"[{lo:.2f}, {hi:.2f}]"
        lo, hi = bootstrap_ci(values(name, qs, "sec@5"))
        row["sec@5 IC95"] = f"[{lo:.2f}, {hi:.2f}]"
        row["tokens"] = round(float(np.mean(values(name, qs, "tokens"))))
        row["pasajes"] = round(float(np.mean(values(name, qs, "n_passages"))), 1)
        row["ms"] = round(float(np.median(values(name, qs, "latency_ms"))))
        table.append((name, row))
    cols = ["doc@5", "sec@1", "sec@5", "sec@10", "mrr_sec", "sec_delivered", "answer_delivered",
            "answer IC95", "sec@5 IC95", "tokens", "pasajes", "ms"]
    print_table(f"{title} (n = {len(qs)})", cols, table, smoke=SMOKE_TEST, name_header="fila")
    for (pname, prow), (name, row) in zip(table, table[1:]):
        if prow["tokens"] and abs(row["tokens"] - prow["tokens"]) / prow["tokens"] > TOKEN_TOLERANCE:
            print(f"AVISO: {pname} -> {name} entregan {prow['tokens']} vs {row['tokens']} tokens "
                  f"(>{TOKEN_TOLERANCE:.0%}): parte de la diferencia puede venir del volumen")
    return table


ST_TEST = select("single_turn")
main = main_table(ST_TEST, "Etapa 3 · preguntas de un turno, test")
run.note("main_table", {name: row for name, row in main})


# %%
def paired_table(qs: list[Query], metrics=("sec@5", "answer_delivered")) -> list[tuple[str, dict]]:
    table = []
    pairs = [(ROWS[0][0], ROWS[1][0])] + [(a[0], b[0]) for a, b in zip(ROWS[1:], ROWS[2:])]
    for a, b in pairs:
        row = {}
        for m in metrics:
            w = l = t = 0
            for q in qs:
                va = rows_by_arm[a].get(q.qid, {}).get("metrics", {}).get(m)
                vb = rows_by_arm[b].get(q.qid, {}).get("metrics", {}).get(m)
                if va is None or vb is None:
                    continue
                w += vb > va
                l += vb < va
                t += vb == va
            row[f"{m} +/-/="] = f"{w}/{l}/{t}"
            row[f"{m} p"] = round(sign_test(w, l), 3)
        table.append((f"{a} -> {b}", row))
    cols = [c for m in metrics for c in (f"{m} +/-/=", f"{m} p")]
    print_table("Comparaciones pareadas (ganó / perdió / empató la fila nueva; test de signos exacto)",
                cols, table, smoke=SMOKE_TEST, name_header="comparación")
    return table


paired = paired_table(ST_TEST)
run.note("paired", {name: row for name, row in paired})

# %% [markdown]
r"""
### Por categoría

Las categorías tienen 5-14 preguntas cada una: **estas columnas son descriptivas**, no alcanzan
para afirmar una diferencia. Sirven para ver *dónde* se mueve cada pieza (ej. el prefijo debería
moverse en `identifier` y `metadata`, donde la pregunta nombra la norma).
"""

# %%
cats = sorted({q.category for q in ST_TEST})
for metric in ("sec@5", "answer_delivered"):
    table = []
    for name, _ in ROWS:
        row = {}
        for c in cats:
            vs = values(name, [q for q in ST_TEST if q.category == c], metric)
            row[f"{c} (n={len(vs)})"] = round(float(np.mean(vs)), 2) if vs else None
        table.append((name, row))
    print_table(f"{metric} por categoría (test)", list(table[0][1]), table, smoke=SMOKE_TEST,
                name_header="fila")

# %% [markdown]
r"""
## 13 · Segunda muestra: reescrituras oráculo de los diálogos (`test`)

Las mismas filas sobre otras ~40 preguntas autónomas. Si una pieza "gana" en la tabla principal y
pierde acá, no la defendemos.
"""

# %%
RW_TEST = select("rewrite")
rw = main_table(RW_TEST, "Etapa 3 · reescrituras oráculo, test")
rw_paired = paired_table(RW_TEST)
BOTH = ST_TEST + RW_TEST
both_paired = paired_table(BOTH)
run.note("rewrite_table", {name: row for name, row in rw})
run.note("paired_both", {name: row for name, row in both_paired})

# %% [markdown]
r"""
## 14 · Abrir la caja en el movimiento más grande

Buscamos el par de filas consecutivas con más preguntas discordantes en `answer_delivered` (sobre
las dos muestras juntas) y miramos, pregunta por pregunta, en qué posición quedó la sección gold
**en cada canal** antes y después de fusionar o reordenar. Así vemos *por qué* ganó (o perdió) la
pieza, no solo *si* ganó.
"""

# %%
pairs = [(a[0], b[0]) for a, b in zip(ROWS, ROWS[1:])]


def discordant(a: str, b: str, m: str = "answer_delivered") -> list[Query]:
    out = []
    for q in BOTH:
        va = rows_by_arm[a].get(q.qid, {}).get("metrics", {}).get(m)
        vb = rows_by_arm[b].get(q.qid, {}).get("metrics", {}).get(m)
        if va is not None and vb is not None and va != vb:
            out.append(q)
    return out


biggest = max(pairs[1:], key=lambda ab: len(discordant(*ab)))   # bm25 -> dense no es acumulativa
a, b = biggest
print(f"movimiento más grande: {a} -> {b} ({len(discordant(a, b))} discordantes)\n")
for q in discordant(a, b):
    ra, rb = rows_by_arm[a][q.qid], rows_by_arm[b][q.qid]
    sign = "GANA" if rb["metrics"]["answer_delivered"] > ra["metrics"]["answer_delivered"] else "PIERDE"
    print(f"[{sign}] {q.qid} ({q.category}) · {clip(q.question, 100)}")
    print(f"   gold: {sorted(q.gold_sections)}")
    print(f"   rango de la sección gold por canal · {a}: {ra['channel_ranks']}")
    print(f"   rango de la sección gold por canal · {b}: {rb['channel_ranks']}")
    print(f"   top-3 {a}: {ra['top_sections'][:3]}")
    print(f"   top-3 {b}: {rb['top_sections'][:3]}\n")
run.note("biggest_move", {"pair": [a, b], "discordant": [q.qid for q in discordant(a, b)]})

# %% [markdown]
r"""
## 15 · Preguntas fuera del corpus: ¿la recuperación sola puede decir "no está"?

Comparamos el puntaje máximo (coseno del denso; logit del reranker) de las preguntas sin respuesta
contra el de las respondibles. Si las distribuciones se solapan, ningún umbral separa "no está"
de "está": la abstención tiene que decidirla el generador (Etapa 4).
"""

# %%
for name in ("dense", "+rerank"):
    key = "top_rerank" if name == "+rerank" else "top_dense"
    ans = sorted(values(name, [q for q in queries if q.answerable], key))
    unans = sorted(values(name, [q for q in queries if not q.answerable], key))
    print(f"{name:>8} · {key}: respondibles mediana {np.median(ans):.3f} (p10 {pct(ans, .1):.3f}) · "
          f"sin respuesta {[round(x, 3) for x in unans]}")
    below = sum(x <= max(unans) for x in ans) if unans else 0
    print(f"          respondibles con puntaje <= al máximo de las sin respuesta: {below}/{len(ans)}")

# %%
run.note("n_queries", {"single_turn_test": len(ST_TEST), "rewrite_test": len(RW_TEST)})
run.finish()
print("resultados por consulta:", RESULTS_PATH)

# %% [markdown]
r"""
## 16 · Para el informe (completar al leer las salidas)

- **¿Qué piezas se ganaron su costo, por encima de la cota de ruido?** Mirar la tabla pareada: una
  pieza "gana" solo si el test de signos da p < 0,05 **y** no se invierte en las reescrituras.
- **Movimiento más grande:** ¿qué mostró abrir la caja? ¿Ganó por la razón que da su paper (RRF
  combina canales que fallan distinto; el cross-encoder lee consulta y pasaje juntos)?
- **Documento vs sección vs respuesta entregada:** brecha entre `doc@5`, `sec@5` y
  `answer_delivered`. ¿Qué predice para la Etapa 4?
- **Con tokens iguales, ¿muchos hijos o pocos padres?** Fila `+rerank` vs `+parent`.
- **¿Ayudó el filtro de metadatos, y en qué categoría?** Ver también qué preguntas perdieron el
  gold por el límite declarado en §7.
- **Fuera del corpus:** ¿separa el puntaje máximo las preguntas sin respuesta?
"""
