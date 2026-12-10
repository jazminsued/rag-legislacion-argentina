# RAG con memoria sobre legislación nacional argentina

Proyecto de **IA Generativa Avanzada y Sistemas Multi-Agente** (Licenciatura en Tecnología Digital, UTDT, 2026).
Trabajo grupal, hecho junto con [@lourdesMV](https://github.com/lourdesMV).

## Qué hicimos

Construimos un asistente de **recuperación aumentada (RAG)** que responde preguntas sobre leyes argentinas,
usando solo modelos abiertos en una GPU T4 gratuita de Colab.

- **Corpus propio:** 282 normas nacionales (seis normas centrales y sus modificatorias), auditadas y limpiadas
  por nosotros: 12.716 secciones indexadas. Ver `corpus_card.md`.
- **Conjunto de evaluación:** preguntas de un turno y diálogos de varios turnos (`eval/`).
- **Recuperación:** comparamos BM25, búsqueda densa con embeddings, búsqueda híbrida, *reranking* y
  recuperación *parent-child*, agregando una pieza por vez con el mismo presupuesto de tokens.
- **Respuestas fundamentadas:** generación con un LLM abierto (Qwen3 vía Ollama) citando las secciones recuperadas.
- **Evaluación estadística:** intervalos de confianza por bootstrap y test de signos para decidir qué mejoras son reales.

**Resultado principal:** pasar de BM25 a búsqueda densa con *reranking* subió la precisión de recuperación
(sec@5) de 0,27 a 0,70 sobre el conjunto de prueba. Detalle en `informe.md` y `decision_log.md`.

## Estructura

| Archivo | Qué es |
|---|---|
| `01_documents` … `04_grounded_answers` | Las etapas del pipeline (`.py` y notebooks con salidas) |
| `retrieval.py`, `answering.py` | Recuperación y generación de respuestas |
| `eval/` | Conjuntos de evaluación |
| `informe.md`, `decision_log.md`, `corpus_card.md` | Informe, registro de decisiones y ficha del corpus |
| `environment.py`, `llm.py`, `schema.py`, `store.py`, `console.py`, `tools/` | Infraestructura provista por la cátedra (licencia MIT, ver `LICENSE`) |
| `README_curso.md` | Instrucciones originales de puesta en marcha del curso |

**Tecnologías:** Python, sentence-transformers / embeddings, BM25, cross-encoder reranker, Ollama (Qwen3), Google Colab.
