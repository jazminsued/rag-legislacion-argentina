"""
Respuestas fundamentadas (Etapa 4): el schema de salida, los prompts, el ensamblador con
presupuesto y la puntuación sin juez. Lo reusan las Etapas 5 y 6.

    from answering import GroundedAnswer, SYSTEM_RAG, assemble, rag_messages, score
    delivered, skipped, used = assemble(passages, budget=3000, count=count)
    answer, r = llm.structured(rag_messages(question, delivered), GroundedAnswer, ...)
    metrics = score(item, answer, r, delivered)

Public API:
    AS_OF, SYSTEM_RAG, SYSTEM_CLOSED, GroundedAnswer, assemble, rag_messages, closed_messages,
    match_norm, key_hit, verdict_of, parse_citations, looks_like_abstention, score

DECISIONES QUE VIVEN ACÁ (ver D-018)
------------------------------------
- El razonamiento va PRIMERO en el schema y su nombre también ordena primero
  ("analysis" < "answer" < "can_answer" < "citations"): el modelo razona antes de
  comprometerse, escriba el servidor las claves en orden de declaración o alfabético.
- La abstención se lee del booleano `can_answer`, NUNCA buscando "no lo sé" en el texto.
  El texto solo se usa para levantar banderas de inconsistencia.
- La respuesta tiene que ser una oración con el dato: un "Sí" pelado no puede contener la clave
  (la primera corrida de la Etapa 4 lo mostró, D-019). `terse` cuenta los que igual aparecen.
- El veredicto de las preguntas de sí/no se lee de la PRIMERA palabra de la respuesta, sobre el
  texto crudo: "Sí" (con tilde) es sí, "No" es no, cualquier otra cosa es `unclear`. Una
  abstención no es un "no".
- Una llamada con error (prompt truncado, JSON roto, rechazo del servidor) es su propia
  categoría: ni abstención ni respuesta puntuada.
"""

from __future__ import annotations

import re
import unicodedata

from pydantic import BaseModel, Field

AS_OF = "18 de octubre de 2026"   # la fecha de corte del corpus (Etapa 1): "hoy" para el modelo

SYSTEM_RAG = f"""Sos un asistente que responde preguntas sobre legislación nacional argentina usando ÚNICAMENTE los pasajes que se te entregan. La fecha de hoy es {AS_OF}.

Reglas:
1. Usá solo la información de los pasajes. No completes con conocimiento propio.
2. Cada pasaje empieza con un identificador entre corchetes, por ejemplo [LEY-24240 · LEY-24240#art-8]. En "citations" poné el identificador de la sección (la parte después de "·", por ejemplo LEY-24240#art-8) de cada pasaje que usaste para responder.
3. Si los pasajes no alcanzan para responder, poné "can_answer" en false, decí en "answer" que la información no está en los pasajes y dejá "citations" vacía.
4. En "answer" respondé con una o dos oraciones completas que incluyan el dato concreto que pide la pregunta (la regla, el plazo, el monto, la fecha o el número de ley), con las palabras de los pasajes cuando sea posible. Nunca respondas solo "Sí" o "No": si la pregunta se responde con sí o no, empezá con "Sí," o "No," y seguí con esa explicación.
5. Las leyes cambian: si los pasajes muestran un texto original y una reforma posterior, fijate cuál está vigente a la fecha de hoy y cuál corresponde a lo que se pregunta.
6. En "analysis" razoná brevemente, antes de responder, qué pasajes responden la pregunta."""

SYSTEM_CLOSED = f"""Sos un asistente que responde preguntas sobre legislación nacional argentina. La fecha de hoy es {AS_OF}. No tenés documentos: respondé con lo que sabés.

Reglas:
1. Si no sabés la respuesta o no estás seguro, poné "can_answer" en false y decilo en "answer".
2. En "answer" respondé con una o dos oraciones completas que incluyan el dato concreto que pide la pregunta (la regla, el plazo, el monto, la fecha o el número de ley). Nunca respondas solo "Sí" o "No": si la pregunta se responde con sí o no, empezá con "Sí," o "No," y seguí con esa explicación.
3. Dejá "citations" vacía.
4. En "analysis" razoná brevemente antes de responder."""


class GroundedAnswer(BaseModel):
    # Declarados en el orden en que el modelo debería escribirlos, obligatorios, y con nombres
    # cuyo orden alfabético coincide: el razonamiento viene antes que la respuesta en cualquier
    # servidor.
    analysis: str = Field(max_length=600)       # un tope, para que no se coma num_predict
    # min_length: en la primera corrida (D-019) el modelo escribía solo "Sí" o "No" y la clave de
    # respuesta nunca podía aparecer. La gramática del servidor obliga a escribir más.
    answer: str = Field(min_length=20, max_length=1200)
    can_answer: bool
    citations: list[str]


def assemble(passages: list[dict], budget: int, count) -> tuple[list[dict], list[dict], int]:
    """Llena el presupuesto en orden; un pasaje que no entra se saltea (no corta el loop)."""
    delivered, skipped, used = [], [], 0
    for p in passages:
        n = count(p["text"])
        if used + n > budget:
            skipped.append(p)
            continue
        delivered.append(p)
        used += n
    return delivered, skipped, used


def rag_messages(question: str, delivered: list[dict], system: str = SYSTEM_RAG,
                 history: list[dict] | None = None) -> list[dict]:
    """Sistema + historial (Etapa 5) + pasajes delimitados + pregunta, en ese orden."""
    block = "\n\n".join(p["text"] for p in delivered) if delivered else "(no se recuperó ningún pasaje)"
    return ([{"role": "system", "content": system}] + list(history or []) +
            [{"role": "user", "content": f"Pasajes:\n\n{block}\n\nPregunta: {question}"}])


def closed_messages(question: str) -> list[dict]:
    return [{"role": "system", "content": SYSTEM_CLOSED},
            {"role": "user", "content": f"Pregunta: {question}"}]


# --- puntuación sin juez ------------------------------------------------------------------------
def match_norm(text: str) -> str:
    """Para la contención: minúsculas, sin tildes, números y espacios normalizados."""
    t = "".join(ch for ch in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(ch) != "Mn")
    t = re.sub(r"(?<=\d)\s*[º°ª]", "", t)            # 1º de enero -> 1 de enero
    t = re.sub(r"\(\s*\d+\s*\)", " ", t)              # "un (1) mes" -> "un mes"
    t = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", t)        # 27.077 -> 27077
    t = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", t)
    t = re.sub(r"(?<=\d),(?=\d)", ".", t)             # coma decimal
    return " ".join(t.split())


def key_hit(answer: str, keys) -> bool:
    text = match_norm(answer)
    return any(match_norm(k) in text for k in keys or ())


def verdict_of(answer: str, can_answer: bool) -> str:
    """'yes' / 'no' / 'unclear' / 'abstain', desde la primera palabra del texto CRUDO."""
    if not can_answer:
        return "abstain"
    m = re.match(r"^[\s¿¡\"'«(*_]*([^\W\d_]+)", answer)
    word = m.group(1).lower() if m else ""
    return {"sí": "yes", "no": "no"}.get(word, "unclear")   # "si" sin tilde es el condicional


def parse_citations(citations: list[str]) -> list[str]:
    """'[LEY-1 · LEY-1#art-2]' o 'LEY-1#art-2' -> 'LEY-1#art-2'."""
    out = []
    for c in citations:
        c = c.strip().strip("[]").strip()
        if "·" in c:
            c = c.split("·")[-1].strip()
        if c:
            out.append(c)
    return list(dict.fromkeys(out))


ABSTAIN_RE = re.compile(
    r"no (?:se )?(?:encuentra|menciona|especifica|contiene|incluye|aparece|indica)|"
    r"no (?:hay|tengo|cuento con) (?:suficiente )?informaci|no (?:puedo|es posible) "
    r"(?:determinar|responder|precisar)|los pasajes no|no est[aá] en los pasajes", re.I)


def looks_like_abstention(text: str) -> bool:
    """SOLO para banderas de inconsistencia: la abstención se puntúa con can_answer."""
    return bool(ABSTAIN_RE.search(text))


def score(item, answer: GroundedAnswer | None, result, delivered: list[dict], *,
          grounded: bool = True) -> dict:
    """Métricas de una respuesta. `item` es un EvalItem o un DialogueTurn (mismos campos)."""
    m: dict = {"error": None}
    if answer is None:
        m["error"] = (result.error if result is not None else "NO_CALL") or "UNKNOWN"
        m["outcome"] = "error"
        return m
    gold_sections = {g.section_id for g in item.gold if g.section_id}
    delivered_sections = [p["section_id"] for p in delivered]
    cites = parse_citations(answer.citations)
    abstained = not answer.can_answer
    m.update(abstained=abstained, citations=cites, n_citations=len(cites),
             gold_delivered=bool(gold_sections & set(delivered_sections)) if item.answerable else None)
    if grounded:
        m["citations_valid"] = all(c in delivered_sections for c in cites)
        m["cites_gold"] = bool(set(cites) & gold_sections) if item.answerable else None
    if item.answerable:
        m["key_hit"] = (not abstained) and key_hit(answer.answer, item.answer_key)
        if item.expected_verdict:
            v = verdict_of(answer.answer, answer.can_answer)
            m["verdict"] = v
            m["verdict_ok"] = v == item.expected_verdict
        ok = m["key_hit"] and m.get("verdict_ok", True)
        m["correct"] = ok
        m["outcome"] = "correct" if ok else ("abstained" if abstained else "wrong")
    else:
        m["correct"] = abstained
        m["outcome"] = "abstained_ok" if abstained else "answered_unanswerable"
    # banderas de consistencia: el booleano y el texto se contradicen
    says_missing = looks_like_abstention(answer.answer)
    m["flag_bool_vs_text"] = (abstained and not says_missing and bool(answer.answer.strip())) or \
                             (not abstained and says_missing)
    m["flag_answer_without_citation"] = grounded and not abstained and not cites
    m["terse"] = len(re.findall(r"\w+", answer.answer)) <= 2   # "Sí" / "No" sin explicación
    return m
