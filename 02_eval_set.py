# %% [markdown]
r"""
# Etapa 2 · La vara de medir

Este notebook **no genera preguntas automáticamente**: carga los tres archivos redactados por el
grupo, comprueba que respeten el contrato de `schema.py`, verifica que cada `gold` exista en el
corpus final y aplica dos controles previos al congelamiento:

1. contaminación por copia literal del pasaje;
2. recuperación léxica BM25 como detector de preguntas demasiado fáciles o gold dudosos.

El conjunto incluido en el repositorio es un **borrador asistido por IA**. Cada fila está marcada
en `notes` y debe recibir revisión humana. `FREEZE_AFTER_HUMAN_REVIEW` permanece en `False` hasta
que el grupo apruebe los tres archivos.
"""

# %%
import environment  # importar primero: configura JAX, cachés y rutas

environment.summary()

from collections import Counter
from pathlib import Path
import re

import schema
from schema import Dialogue, Document, EvalItem, Scenario
from store import read_jsonl

ART = environment.artifacts_dir(False)
DOCUMENTS_PATH = ART / "documents.jsonl"
EVAL_DIR = Path("eval")

print("Corpus:", DOCUMENTS_PATH)
print("Evaluación:", EVAL_DIR.resolve())
if not DOCUMENTS_PATH.is_file():
    raise FileNotFoundError(
        f"No existe {DOCUMENTS_PATH}. Ejecutá primero la Etapa 1 completa con Drive montado."
    )

# %% [markdown]
r"""
## Carga y validación estructural

`schema.validate_eval` revisa el JSONL fila por fila y contrasta cada `doc_id` y `section_id`
contra el `documents.jsonl` fijado en la Etapa 1. Después agregamos las cantidades mínimas del
assignment, que el schema deliberadamente no impone.
"""

# %%
documents = read_jsonl(DOCUMENTS_PATH, Document)
items = read_jsonl(EVAL_DIR / "single_turn.jsonl", EvalItem)
dialogues = read_jsonl(EVAL_DIR / "dialogues.jsonl", Dialogue)
scenarios = read_jsonl(EVAL_DIR / "scenarios.jsonl", Scenario)

report = schema.validate_eval(EVAL_DIR, DOCUMENTS_PATH)
report.show()
report.raise_if_failed()

by_category = Counter(item.category for item in items)
by_split = Counter(item.split for item in items)
dialogue_splits = Counter(dialogue.split for dialogue in dialogues)
scenario_splits = Counter(scenario.split for scenario in scenarios)
ability_counts = Counter(probe.ability for scenario in scenarios for probe in scenario.probes)

assert len(items) >= 30
assert by_category["out_of_corpus"] >= 3
assert by_category["identifier"] >= 5
assert by_category["metadata"] >= 5
assert all(3 <= len(dialogue.turns) <= 6 for dialogue in dialogues)
assert 8 <= len(dialogues) <= 15
assert 3 <= len(scenarios) <= 6
assert all(2 <= len(scenario.sessions) <= 4 for scenario in scenarios)
assert all(5 <= len(scenario.probes) <= 10 for scenario in scenarios)
assert set(by_split) == {"dev", "test"}
assert set(dialogue_splits) == {"dev", "test"}
assert set(scenario_splits) == {"dev", "test"}

print("\nConteos del borrador")
print("  single-turn:", len(items), dict(by_category), dict(by_split))
print("  diálogos:", len(dialogues), "turnos:", sum(len(d.turns) for d in dialogues))
print("  escenarios:", len(scenarios), "sondas:", sum(len(s.probes) for s in scenarios))
print("  habilidades:", dict(ability_counts))

# %% [markdown]
r"""
## Texto exacto de cada gold

Las secciones son offsets dentro de `Document.text`. Esta función reconstruye el pasaje gold sin
buscar por número de artículo ni por posición de fila.
"""

# %%
docs_by_id = {doc.doc_id: doc for doc in documents}
sections_by_id = {
    section.section_id: (doc, section)
    for doc in documents
    for section in doc.sections
}


def section_text(section_id: str) -> str:
    doc, section = sections_by_id[section_id]
    return doc.text[section.start:section.end]


def gold_text(item: EvalItem) -> str:
    return "\n".join(section_text(g.section_id) for g in item.gold if g.section_id)


for item in items:
    if item.answerable:
        assert item.gold and all(g.section_id for g in item.gold), item.item_id

print("Todos los ítems respondibles tienen gold a nivel de sección.")

# %% [markdown]
r"""
## Chequeo de contaminación

Usamos la misma tokenización léxica que alimentará BM25: minúsculas, stopwords y stemming en
español. Un fragmento compartido de cinco tokens de contenido o más se marca para revisión.

Las preguntas `identifier` son deliberadamente literales; se reportan, pero no se reescriben solo
por ese motivo.
"""

# %%
import Stemmer

stemmer = Stemmer.Stemmer("spanish")
STOP = set("de la que el en y los se del las un por con no una su para es al lo como más".split())


def content_words(text: str) -> list[str]:
    return [stemmer.stemWord(w) for w in re.findall(r"\w+", text.lower()) if w not in STOP]


def contamination(question: str, passage: str, n: int = 5) -> dict:
    q, g = content_words(question), content_words(passage)
    overlap = sum(w in set(g) for w in q) / max(len(q), 1)
    grams = lambda ws, k: {tuple(ws[i:i + k]) for i in range(len(ws) - k + 1)}
    shared = max((k for k in range(len(q), 0, -1) if grams(q, k) & grams(g, k)), default=0)
    return {
        "overlap": round(overlap, 2),
        "longest_shared_ngram": shared,
        "flag": shared >= n,
    }


contamination_rows = []
for item in items:
    if not item.answerable:
        continue
    row = {"item_id": item.item_id, "category": item.category}
    row.update(contamination(item.question, gold_text(item)))
    contamination_rows.append(row)

flagged = [row for row in contamination_rows if row["flag"]]
print("Marcados para revisión:", len(flagged))
for row in flagged:
    expected = " (literal esperado)" if row["category"] == "identifier" else ""
    print(" ", row, expected)

# %% [markdown]
r"""
## BM25 de diagnóstico

Este índice es deliberadamente simple y temporal. No es la grilla experimental de la Etapa 3:
solo permite detectar preguntas que copian demasiado el corpus, gold incompletos y confusiones
entre artículos cercanos.
"""

# %%
import bm25s

section_records = []
section_texts = []
for doc in documents:
    for section in doc.sections:
        text = doc.text[section.start:section.end]
        section_records.append({
            "doc_id": doc.doc_id,
            "section_id": section.section_id,
            "title": section.title,
        })
        section_texts.append(f"{doc.title}\n{section.title}\n{text}")

corpus_tokens = bm25s.tokenize(
    section_texts,
    stopwords=list(STOP),
    stemmer=stemmer,
    show_progress=False,
)
bm25 = bm25s.BM25()
bm25.index(corpus_tokens, show_progress=False)

query_tokens = bm25s.tokenize(
    [item.question for item in items],
    stopwords=list(STOP),
    stemmer=stemmer,
    show_progress=False,
)
retrieved, scores = bm25.retrieve(
    query_tokens,
    corpus=section_records,
    k=10,
    show_progress=False,
)

bm25_rows = []
for item, hits, hit_scores in zip(items, retrieved, scores):
    top = list(hits)
    gold_docs = {g.doc_id for g in item.gold}
    gold_sections = {g.section_id for g in item.gold if g.section_id}
    section_rank = next(
        (rank for rank, hit in enumerate(top, 1) if hit["section_id"] in gold_sections),
        None,
    )
    doc_rank = next(
        (rank for rank, hit in enumerate(top, 1) if hit["doc_id"] in gold_docs),
        None,
    )
    bm25_rows.append({
        "item_id": item.item_id,
        "category": item.category,
        "answerable": item.answerable,
        "gold_doc_rank": doc_rank,
        "gold_section_rank": section_rank,
        "top_section": top[0]["section_id"],
        "top_score": round(float(hit_scores[0]), 4),
    })

answerable_rows = [row for row in bm25_rows if row["answerable"]]
print("BM25 diagnóstico")
print("  document hit@10:", sum(r["gold_doc_rank"] is not None for r in answerable_rows), "/", len(answerable_rows))
print("  section hit@10:", sum(r["gold_section_rank"] is not None for r in answerable_rows), "/", len(answerable_rows))
print("\nCasos respondibles sin sección gold en top-10:")
for row in answerable_rows:
    if row["gold_section_rank"] is None:
        print(" ", row)

print("\nTop BM25 para los casos fuera del corpus (revisar falsos amigos):")
for row in bm25_rows:
    if not row["answerable"]:
        print(" ", row)

# %% [markdown]
r"""
## Revisión humana y congelamiento

Antes de cambiar el siguiente flag, el grupo debe completar `revision_etapa_2.md`, corregir todas
las filas observadas y volver a ejecutar el notebook desde el principio.

`FROZEN.json` no se crea durante la preparación del borrador porque congelar antes de la revisión
convertiría cada corrección humana en un cambio formal del benchmark.
"""

# %%
FREEZE_AFTER_HUMAN_REVIEW = False

if FREEZE_AFTER_HUMAN_REVIEW:
    frozen = schema.freeze_eval(EVAL_DIR, DOCUMENTS_PATH)
    print("Evaluación congelada:", EVAL_DIR / "FROZEN.json")
    print(frozen)
else:
    print(
        "BORRADOR NO CONGELADO. Revisar eval/*.jsonl y revision_etapa_2.md; "
        "luego cambiar FREEZE_AFTER_HUMAN_REVIEW a True y ejecutar nuevamente."
    )
