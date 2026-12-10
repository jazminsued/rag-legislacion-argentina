# %% [markdown]
r"""
# Etapa 4 · Respuestas fundamentadas con un presupuesto en el que podemos confiar

La Etapa 3 midió si el artículo correcto **llega**. Esta etapa mide si el modelo **lo usa bien**:
`qwen3:8b` lee los pasajes y responde con citas. Y construye la pieza de la que dependen las
Etapas 5 y 6: un **ensamblador** que llena un presupuesto de tokens con una cuenta que
verificamos contra la del propio servidor.

**Tres filas sobre las mismas preguntas:**

| fila | qué recibe el modelo | para qué |
|---|---|---|
| `closed_book` | solo la pregunta | ¿cuánto sabe de memoria? (si responde la mitad, la vara mide preentrenamiento) |
| `retrieval` | los pasajes de la configuración elegida en la Etapa 3 (`+parent`, 3.000 tokens) | el sistema real |
| `oracle` | directamente la sección gold | el techo de la generación: si acá falla, no es culpa de la recuperación |

**Lo que fijamos antes de ver resultados** (D-018):

- `qwen3:8b`, `think=False`, temperatura 0, semilla 0, `num_ctx = 8.192`, `num_predict = 700`, en
  cada llamada, por la API nativa.
- Salida estructurada con razonamiento primero (`analysis`), respuesta, `can_answer` y citas.
- Puntuación **sin juez**: abstención desde el booleano; contención de la clave; veredicto aparte
  para las de sí/no; citas contra lo entregado y contra el gold.
- Métrica primaria: `correct` = la clave está en la respuesta **y** (si es de sí/no) el veredicto
  es el correcto. Cota de ruido igual que en la Etapa 3.
- Reportamos sobre `test`; las preguntas `dev` se corren igual, para mirarlas.

**Segunda corrida (D-019).** En la primera, el modelo respondía muchas veces solo "Sí" o "No"
(la instrucción decía "empezá con Sí o No"), así que la clave nunca podía aparecer en la
respuesta: el veredicto acertaba el 92% y `correct` daba 33%, con el oráculo por **debajo** de la
recuperación. Corregimos la instrucción (una o dos oraciones con el dato concreto, y nunca un "Sí"
pelado) y pusimos un largo mínimo a `answer`. La columna `solo sí/no` controla que no vuelva a
pasar. Los resultados de la primera corrida quedan en el mismo archivo, bajo otra configuración.
"""

# %%
import environment  # importar primero: configura JAX, cachés y rutas

environment.summary()

from collections import Counter
from dataclasses import asdict
import math
import time

import numpy as np

import llm
import schema
from answering import (GroundedAnswer, SYSTEM_CLOSED, SYSTEM_RAG, assemble, closed_messages,
                       rag_messages, score)
from console import StageRun, clip, print_table, verdict, wrap
from retrieval import BEST_CONFIG, Retriever
from store import ResultsLog, read_jsonl, sha256_json

SMOKE_TEST = False  # True: corpus smoke + qwen3:1.7b (los números no significan nada)
SEED = 1337
PROFILE = "smoke" if SMOKE_TEST else "full"
ART = environment.artifacts_dir(SMOKE_TEST)
DOCUMENTS_PATH = ART / "documents.jsonl"

MODEL = "qwen3:1.7b" if SMOKE_TEST else "qwen3:8b"
NUM_CTX = 8192          # fijo en todo el experimento: cambiarlo recarga el modelo
NUM_PREDICT = 700       # reserva de salida: análisis (≤600 caracteres) + respuesta (≤1.200) + citas
BUDGET_TOKENS = BEST_CONFIG.budget_tokens   # 3.000 tokens de pasajes, igual que en la Etapa 3
N_BOOT = 2000

run = StageRun.start("04_grounded_answers", ART, profile=PROFILE, config={
    "model": MODEL, "num_ctx": NUM_CTX, "num_predict": NUM_PREDICT, "budget_tokens": BUDGET_TOKENS,
    "retrieval": asdict(BEST_CONFIG), "seed": SEED})

# %% [markdown]
r"""
## 1 · La vara congelada y el recuperador de la Etapa 3

`retrieval.py` carga el índice que construyó la Etapa 3 (no lo reconstruye) y los modelos en las
**revisiones exactas** que ella registró. Después comprobamos que, pregunta por pregunta, el
recuperador devuelve **lo mismo** que quedó guardado en `results/03_retrieval.jsonl` para la fila
`+parent`. Si no coincidiera, la fila `retrieval` de esta etapa no sería la de la tabla de la
Etapa 3.
"""

# %%
ev = schema.load_eval("eval", documents_path=None if SMOKE_TEST else DOCUMENTS_PATH)
items = list(ev.items)
print("vara congelada:", ev.key()[:16], "·", Counter((i.split, i.category) for i in items))

ret = Retriever.load(ART, smoke=SMOKE_TEST)
present = {c["section_id"] for c in ret.children}
if SMOKE_TEST:
    items = [i for i in items if not i.answerable or {g.section_id for g in i.gold} <= present]
missing = sorted({g.section_id for i in items for g in i.gold} - present)
if missing:
    raise RuntimeError(f"ids gold que no están en el índice: {missing}")

stage3 = {r["item_id"]: r for r in read_jsonl(ART / "results" / "03_retrieval.jsonl")
          if r.get("arm") == "+parent" and r.get("source") == "single_turn"}
retrieved = {}
mismatch = []
for it in items:
    out = ret.retrieve(it.question, BEST_CONFIG)
    delivered, used = ret.deliver(out["units"], BEST_CONFIG)
    retrieved[it.item_id] = {"out": out, "delivered": delivered, "used": used}
    old = stage3.get(it.item_id)
    if old is None or old["top_sections"] != out["sections"][:5] or \
            old["delivered"] != [p["section_id"] for p in delivered]:
        mismatch.append(it.item_id)
print(verdict(not mismatch, f"el recuperador reproduce la Etapa 3 en las {len(items)} preguntas",
              f"{len(mismatch)} preguntas recuperan distinto que en la Etapa 3: {mismatch}"))
run.note("stage3_reproduction", {"n": len(items), "mismatch": mismatch})

# Ya recuperamos las 41 preguntas: el resto de la etapa solo necesita los textos. Liberamos el
# embedder, el reranker y los índices ANTES de cargar qwen3:8b; juntos no entran en la RAM de Colab.
ret.release_models()

# %% [markdown]
r"""
## 2 · El modelo

Antes de este paso ya liberamos el recuperador: en una primera corrida, tenerlo cargado junto con
Ollama y `qwen3:8b` llenó los ~13 GB de RAM de Colab y se cayó la sesión.

`llm.setup` instala Ollama (en Colab), descarga `qwen3:8b`, y **prueba** tres cosas en este
servidor antes de la primera llamada real:

- que `think=False` se respete (si no, el modelo gasta la reserva de salida pensando);
- en qué orden escribe las claves del JSON (por eso el razonamiento se llama `analysis`: es
  primero en el orden declarado **y** en el alfabético);
- la diferencia entre nuestra cuenta de tokens y la del servidor (calibración).

Después chequeamos que el modelo esté **100% en GPU**: con el embedder y el reranker cargados, un
modelo que no entra se reparte con la CPU y corre varias veces más lento, sin ningún error.
"""

# %%
from retrieval import system_ram

print("antes de cargar el modelo ·", system_ram())
info = llm.setup(MODEL, num_ctx=NUM_CTX)
print("con el modelo cargado ·", system_ram())
llm.use_cache(ART / "llm_cache" / f"{MODEL.replace(':', '_')}.jsonl")
placement = llm.placement(MODEL)
print(verdict("100% GPU" in placement or SMOKE_TEST, placement,
              f"{placement} -- reiniciá el entorno (Desconectar y borrar) y volvé a correr"))
run.note("llm", {k: info.get(k) for k in ("digest", "server", "key_order", "calibration", "thinking")})
run.note("placement", placement)

# %% [markdown]
r"""
## 3 · Schema, prompts y ensamblador

**Salida.** `analysis` (razonamiento, ≤ 600 caracteres), `answer` (≤ 1.200), `can_answer` (si
los pasajes alcanzan) y `citations` (los `section_id` usados).

**Prompt.** Sistema + pasajes delimitados con `[doc_id · section_id]` + pregunta. El sistema le
da la **fecha de hoy** (la fecha de corte del corpus) y le pide atención a versiones: el corpus
mezcla textos originales y reformas, y varias preguntas de la vara preguntan justamente por eso.

**Ensamblador.** Recorre los pasajes en el orden del recuperador y mete cada uno mientras entre en
3.000 tokens del generador; si uno no entra, lo **saltea y sigue** (los siguientes pueden ser más
chicos). Cada pasaje se cuenta con el tokenizer de `qwen3:8b`; el prompt **entero**, con la
plantilla de chat, lo cuenta `llm.chat` antes de mandarlo y lo compara después con el
`prompt_eval_count` del servidor.
"""

# %%
print("SISTEMA (retrieval y oracle):\n" + SYSTEM_RAG)
print("\nSISTEMA (closed_book):\n" + SYSTEM_CLOSED)


def count(text: str) -> int:
    return llm.count_tokens(text, MODEL)


def oracle_passages(it) -> list[dict]:
    out = []
    for g in it.gold:
        out += ret.section_passages(g.section_id)
    return out


def build(row: str, it) -> tuple[list[dict], list[dict]]:
    """(mensajes, pasajes entregados) de una pregunta en una fila."""
    if row == "closed_book":
        return closed_messages(it.question), []
    if row == "retrieval" or not it.answerable:   # sin gold, el oráculo recibe lo recuperado
        candidates = [ret.passage(u, True) for u in retrieved[it.item_id]["out"]["units"][:60]]
    else:
        candidates = oracle_passages(it)
    delivered, skipped, used = assemble(candidates, BUDGET_TOKENS, count)
    return rag_messages(it.question, delivered), delivered


ROWS = ["closed_book", "retrieval", "oracle"]
plans = {(row, it.item_id): build(row, it) for row in ROWS for it in items}

# ¿el ensamblador entrega lo mismo que la Etapa 3?
same = sum([p["section_id"] for p in plans[("retrieval", it.item_id)][1]] ==
           [p["section_id"] for p in retrieved[it.item_id]["delivered"]] for it in items)
print(verdict(same == len(items), "el ensamblador entrega lo mismo que la Etapa 3",
              f"solo {same}/{len(items)} coinciden"))

# chequeo previo: ningún prompt puede pasar num_ctx - num_predict
sizes = {k: llm.count_prompt_tokens(msgs, MODEL) for k, (msgs, _) in plans.items()}
limit = NUM_CTX - NUM_PREDICT
for row in ROWS:
    vals = [v for (r, _), v in sizes.items() if r == row]
    print(f"{row:>12}: prompt mediana {int(np.median(vals)):,} · máx {max(vals):,} tokens (límite {limit:,})")
over = [k for k, v in sizes.items() if v > limit]
if over:
    raise RuntimeError(f"prompts que no entran: {over}")
run.note("prompt_tokens_max", {row: max(v for (r, _), v in sizes.items() if r == row) for row in ROWS})

# %% [markdown]
r"""
## 4 · Las llamadas

`3 filas × 41 preguntas = 123 llamadas`. A ~10-20 s cada una en una T4, unos 25-40 minutos. Cada
resultado se escribe apenas termina (`ResultsLog`) y cada llamada queda en la caché del LLM: si
Colab se desconecta, volver a correr retoma donde quedó.

Una llamada que falla (error del servidor, JSON roto, prompt truncado) se guarda como **error**,
con su motivo: no cuenta como abstención ni como respuesta.
"""

# %%
log = ResultsLog(ART / "results" / "04_grounded_answers.jsonl", run_spec={
    "stage": "04_grounded_answers", "eval": ev.key(), "index": ret.index_key,
    "retrieval": asdict(BEST_CONFIG), "model": MODEL, "digest": info.get("digest"),
    "num_ctx": NUM_CTX, "num_predict": NUM_PREDICT, "budget": BUDGET_TOKENS,
    "prompts": sha256_json([SYSTEM_RAG, SYSTEM_CLOSED]), "schema": GroundedAnswer.model_json_schema()})

todo = [(row, it) for row in ROWS for it in items if not log.done(row, it.item_id)]
print(f"{len(todo)} llamadas pendientes de {len(ROWS) * len(items)}")
t0 = time.time()
for n, (row, it) in enumerate(todo, 1):
    messages, delivered = plans[(row, it.item_id)]
    try:
        answer, r = llm.structured(messages, GroundedAnswer, model=MODEL, num_ctx=NUM_CTX,
                                   num_predict=NUM_PREDICT, think=False)
    except llm.ContextOverflow as e:   # no llega como r.error: es una excepción
        answer, r = None, llm.ChatResult(model=MODEL, error=f"CONTEXT_OVERFLOW (client): {e}")
    metrics = score(it, answer, r, delivered, grounded=row != "closed_book")
    log.write({"stage": "04_grounded_answers", "arm": row, "item_id": it.item_id,
               "category": it.category, "split": it.split, "answerable": it.answerable,
               "metrics": metrics, "llm": r.log(),
               "output": answer.model_dump() if answer else {"raw": r.text[:2000]},
               "delivered": [p["section_id"] for p in delivered], "error": metrics.get("error")})
    if n % 10 == 0 or n == len(todo):
        el = time.time() - t0
        print(f"   {n}/{len(todo)} · {el / 60:.1f} min · ~{el / n * (len(todo) - n) / 60:.0f} min restantes")

rows = {row: {r["item_id"]: r for r in log.rows(row)} for row in ROWS}
errors = Counter(r["metrics"].get("error", "").split(":")[0] for rs in rows.values() for r in rs.values()
                 if r["metrics"].get("outcome") == "error")
print(verdict(not errors, "ninguna llamada falló", f"llamadas con error por tipo: {dict(errors)}"))
print("LLM:", llm.STATS)

# %% [markdown]
r"""
### ¿Nuestra cuenta coincide con la del servidor?

Para cada llamada comparamos nuestro conteo (plantilla de chat + tokenizer de `qwen3:8b`) con el
`prompt_eval_count` que devuelve Ollama. Una diferencia de pocos tokens es la plantilla; un
servidor que cuenta **menos** que nosotros por mucho evaluó solo parte del prompt.
"""

# %%
diffs = [(r["llm"]["expected_prompt_tokens"] - r["llm"]["prompt_tokens"])
         for rs in rows.values() for r in rs.values()
         if r["llm"].get("prompt_tokens") is not None and r["llm"].get("expected_prompt_tokens") is not None
         and not r["llm"].get("cached")]
if diffs:
    print(f"nuestra cuenta - la del servidor, en {len(diffs)} llamadas: mín {min(diffs)}, "
          f"mediana {int(np.median(diffs))}, máx {max(diffs)}")
    print(verdict(max(abs(d) for d in diffs) <= 16, "coinciden con una diferencia de pocos tokens",
                  "hay llamadas con una diferencia grande: revisar SILENT_TRUNCATION"))
else:
    print("todas las llamadas vinieron de la caché: no hay conteos nuevos del servidor")
run.note("count_diff", {"n": len(diffs), "min": min(diffs, default=None), "max": max(diffs, default=None)})

# %% [markdown]
r"""
## 5 · Resultados

Sobre las preguntas `test`. `correct` se calcula sobre las respondibles; la abstención correcta
sobre las fuera del corpus, aparte.
"""


# %%
def sign_test(wins: int, losses: int) -> float:
    n = wins + losses
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(wins, losses) + 1)) / 2 ** n)


def bootstrap_ci(values, n_boot: int = N_BOOT, seed: int = SEED):
    if not values:
        return float("nan"), float("nan")
    arr = np.asarray(values, dtype=float)
    means = arr[np.random.default_rng(seed).integers(0, len(arr), (n_boot, len(arr)))].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


TEST = [it for it in items if it.split == "test"]
ANS = [it for it in TEST if it.answerable]
OOC = [it for it in TEST if not it.answerable]


def metric(row: str, its, key: str) -> list:
    return [rows[row][it.item_id]["metrics"].get(key) for it in its
            if it.item_id in rows[row] and rows[row][it.item_id]["metrics"].get(key) is not None]


def mean(xs):
    return round(float(np.mean(xs)), 3) if xs else None


table = []
for row in ROWS:
    c = metric(row, ANS, "correct")
    lo, hi = bootstrap_ci([float(x) for x in c])
    table.append((row, {
        "correct": mean(c), "IC95": f"[{lo:.2f}, {hi:.2f}]",
        "clave": mean(metric(row, ANS, "key_hit")),
        "veredicto": mean(metric(row, ANS, "verdict_ok")),
        "se abstuvo": mean(metric(row, ANS, "abstained")),
        "abstención OOC": mean(metric(row, OOC, "correct")),
        "cita válida": mean(metric(row, ANS, "citations_valid")),
        "cita gold": mean(metric(row, ANS, "cites_gold")),
        "solo sí/no": mean(metric(row, TEST, "terse")),
        "errores": sum(rows[row][it.item_id]["metrics"].get("outcome") == "error" for it in TEST),
    }))
cols = ["correct", "IC95", "clave", "veredicto", "se abstuvo", "abstención OOC", "cita válida",
        "cita gold", "solo sí/no", "errores"]
print_table(f"Etapa 4 · respondibles test (n = {len(ANS)}), fuera del corpus test (n = {len(OOC)})",
            cols, table, smoke=SMOKE_TEST, name_header="fila")
run.note("table", {name: row for name, row in table})

pairs = [("closed_book", "retrieval"), ("retrieval", "oracle")]
ptable = []
for a, b in pairs:
    w = l = t = 0
    for it in ANS:
        va = rows[a].get(it.item_id, {}).get("metrics", {}).get("correct")
        vb = rows[b].get(it.item_id, {}).get("metrics", {}).get("correct")
        if va is None or vb is None:
            continue
        w, l, t = w + (vb > va), l + (vb < va), t + (vb == va)
    ptable.append((f"{a} -> {b}", {"+/-/=": f"{w}/{l}/{t}", "p": round(sign_test(w, l), 3)}))
print_table("Comparaciones pareadas en `correct` (test de signos exacto)", ["+/-/=", "p"], ptable,
            smoke=SMOKE_TEST, name_header="comparación")
run.note("paired", {name: row for name, row in ptable})

# %% [markdown]
r"""
### Por categoría

Descriptivo (5-14 preguntas por categoría). ¿Dónde ayuda la recuperación, y dónde el modelo ya
sabía?
"""

# %%
cats = sorted({it.category for it in ANS})
ctable = []
for row in ROWS:
    ctable.append((row, {f"{c} (n={sum(it.category == c for it in ANS)})":
                         mean(metric(row, [it for it in ANS if it.category == c], "correct")) for c in cats}))
print_table("correct por categoría (test)", list(ctable[0][1]), ctable, smoke=SMOKE_TEST, name_header="fila")

# %% [markdown]
r"""
## 6 · La tabla 2×2: ¿falló la recuperación o la generación?

Para cada pregunta respondible de la fila `retrieval`: **¿llegó la sección gold?** ×
**¿respondió bien?** Las dos celdas que importan:

- **lo tenía, respondió otra cosa:** la recuperación hizo su parte y el modelo no la usó;
- **fiel al pasaje equivocado:** no llegó el gold, y el modelo respondió (mal) apoyado en lo que sí
  le llegó, en vez de abstenerse.
"""

# %%
cells = {"recuperó y respondió bien": [], "lo tenía, respondió otra cosa": [],
         "no lo tenía, respondió bien igual": [], "no lo tenía y se abstuvo": [],
         "fiel al pasaje equivocado": [], "error": []}
for it in ANS:
    m = rows["retrieval"][it.item_id]["metrics"]
    if m.get("outcome") == "error":
        cells["error"].append(it.item_id)
    elif m["gold_delivered"]:
        cells["recuperó y respondió bien" if m["correct"] else "lo tenía, respondió otra cosa"].append(it.item_id)
    elif m["correct"]:
        cells["no lo tenía, respondió bien igual"].append(it.item_id)
    else:
        cells["no lo tenía y se abstuvo" if m["abstained"] else "fiel al pasaje equivocado"].append(it.item_id)
print_table("2×2 de la fila retrieval (test, respondibles)", ["n", "preguntas"],
            [(k, {"n": len(v), "preguntas": ", ".join(v)}) for k, v in cells.items()],
            smoke=SMOKE_TEST, name_header="celda")
run.note("two_by_two", cells)

by_id = {it.item_id: it for it in items}
for cell in ("lo tenía, respondió otra cosa", "fiel al pasaje equivocado"):
    for qid in cells[cell]:
        it, r = by_id[qid], rows["retrieval"][qid]
        print(f"\n[{cell}] {qid} ({it.category}) · {it.question}")
        print(f"   gold: {[g.section_id for g in it.gold]} · clave: {it.answer_key}"
              + (f" · veredicto esperado: {it.expected_verdict}" if it.expected_verdict else ""))
        print(f"   citó: {r['metrics'].get('citations')} · entregado: {r['delivered'][:6]}")
        print(wrap("respuesta: " + r["output"].get("answer", ""), max_lines=6))

# %% [markdown]
r"""
## 7 · Las preguntas de versiones: texto original vs reforma

Son las que el grupo agregó en la Etapa 2 (D-014), más las de derogación y vigencia. Para cada una
mostramos qué **versiones** le llegaron al modelo y qué respondió, en las tres filas. Lo que
buscamos: ¿distingue la versión vieja de la nueva, o responde "fiel al pasaje equivocado"?
"""

# %%
VERSION_ITEMS = ["st-022", "st-037", "st-038", "st-039", "st-040", "st-041",
                 "st-026", "st-027", "st-029", "st-030", "st-031"]
vtable = []
for qid in VERSION_ITEMS:
    if qid not in by_id:
        continue
    it = by_id[qid]
    row = {"split": it.split, "gold": " + ".join(g.section_id for g in it.gold)}
    for name in ROWS:
        m = rows[name].get(qid, {}).get("metrics", {})
        row[name] = {True: "bien", False: "mal"}.get(m.get("correct"), m.get("outcome"))
    row["gold llegó (retrieval)"] = rows["retrieval"].get(qid, {}).get("metrics", {}).get("gold_delivered")
    vtable.append((qid, row))
print_table("Preguntas de versiones y vigencia", ["split", "gold", *ROWS, "gold llegó (retrieval)"],
            vtable, smoke=SMOKE_TEST, name_header="pregunta")

for qid in VERSION_ITEMS:
    if qid not in by_id:
        continue
    it = by_id[qid]
    print(f"\n=== {qid} · {it.question}")
    print(f"    gold: {[g.section_id for g in it.gold]} · clave: {it.answer_key}"
          + (f" · veredicto: {it.expected_verdict}" if it.expected_verdict else ""))
    sent = rows["retrieval"].get(qid, {}).get("delivered", [])
    lct = [s for s in sent if s.startswith(("DEC-390-1976", "LEY-27802", "LEY-20744"))]
    if lct:
        print(f"    versiones de la LCT entregadas (en orden): {lct}")
    for name in ROWS:
        r = rows[name].get(qid)
        if r is None:
            continue
        m = r["metrics"]
        print(f"    [{name}] {m.get('outcome')} · citó {m.get('citations')}")
        print(wrap(r["output"].get("answer", r["output"].get("raw", "")), indent="       ", max_lines=4))

# %% [markdown]
r"""
## 8 · Ver saltar la guarda, a propósito

Armamos **un** prompt demasiado grande: la misma pregunta con los pasajes del recuperador, sin
presupuesto, hasta pasar holgadamente los 8.192 tokens.

1. Con la guarda puesta (`strict_ctx=True`, el valor por defecto), `llm.chat` cuenta el prompt
   **antes** de mandarlo y lanza `ContextOverflow`: no se manda nada.
2. Con la guarda apagada (`strict_ctx=False`), se lo mandamos igual. Ollama no da error: conserva
   el principio y la **cola** del prompt y descarta el medio. Comparamos nuestra cuenta con la del
   servidor y miramos qué respondió.
"""

# %%
demo = next(it for it in items if it.item_id == "st-002") if "st-002" in by_id else ANS[0]
big = []
for u in retrieved[demo.item_id]["out"]["units"]:      # hasta pasarse con holgura de la ventana
    big.append(ret.passage(u, True))
    if sum(p["tokens"] for p in big) > 1.15 * NUM_CTX:
        break
big_msgs = rag_messages(demo.question, big)
print(f"pregunta: {demo.question}")
print(f"prompt: {llm.count_prompt_tokens(big_msgs, MODEL):,} tokens según nuestra cuenta "
      f"(num_ctx {NUM_CTX:,}, reserva {NUM_PREDICT})")
try:
    llm.structured(big_msgs, GroundedAnswer, model=MODEL, num_ctx=NUM_CTX, num_predict=NUM_PREDICT)
    print("la guarda NO saltó")
except llm.ContextOverflow as e:
    print("1) guarda puesta -> ContextOverflow, no se mandó nada:", e)

ans, r = llm.structured(big_msgs, GroundedAnswer, model=MODEL, num_ctx=NUM_CTX,
                        num_predict=NUM_PREDICT, strict_ctx=False, cache=False)
print(f"2) guarda apagada -> nuestra cuenta {r.expected_prompt_tokens:,} · el servidor evaluó "
      f"{r.prompt_tokens} · done_reason {r.done_reason}")
print(f"   r.error = {r.error}")
print(wrap("   lo que respondió: " + (r.text or "")[:600], max_lines=8))
run.note("guard_demo", {"expected": r.expected_prompt_tokens, "server": r.prompt_tokens,
                        "error": r.error, "text": (r.text or "")[:400]})

# %%
run.note("n_items", {"test_answerable": len(ANS), "test_ooc": len(OOC), "all": len(items)})
run.finish()
print("resultados por pregunta:", ART / "results" / "04_grounded_answers.jsonl")

# %% [markdown]
r"""
## 9 · Para el informe (completar al leer las salidas)

- De las preguntas en las que **llegó** el pasaje con la respuesta, ¿cuántas se respondieron bien,
  y cómo eran las fallas? (celda "lo tenía, respondió otra cosa").
- ¿Qué tan grande es la brecha entre `oracle` y `retrieval`? ¿Y entre `closed_book` y
  `retrieval`? (tabla pareada).
- ¿Con qué frecuencia el modelo citó un pasaje que no se le dio (cita válida), o se abstuvo
  teniendo la respuesta en su contexto?
- El prompt demasiado grande: nuestra cuenta, la del servidor y qué respondió (sección 8).
- **Versiones:** ¿distingue el modelo el texto original de la reforma? (sección 7).
- Posición del pasaje: no la medimos; con ~12 pasajes en ~3.000 tokens, un resultado nulo no
  refutaría *Lost in the Middle*.
"""
