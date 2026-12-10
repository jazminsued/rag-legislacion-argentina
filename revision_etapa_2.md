# Revisión humana de la Etapa 2

**Estado:** conjunto aprobado por el grupo, congelado y commiteado (`39fd916`).
**Última actualización documental:** 2026-10-21.
**Corpus de referencia:** 282 documentos, 12.716 secciones.
**Hash del corpus:** `d7b5354303d2f1c19bc3fa039e71630fe5f7a84f9b4d3c75f6e387b944d0c3b1`.

## Elaboración y aportes del grupo

La IA asistió en la redacción de una propuesta inicial de 36 preguntas, 10 diálogos y
4 escenarios, y en las correcciones posteriores. El grupo revisó y aprobó el conjunto contra
el corpus, según lo registrado en D-014 de `decision_log.md`.

El grupo detectó que el borrador no incluía preguntas que compararan versiones viejas y nuevas
de un artículo. Consideró importante evaluar esa distinción y decidió agregarla: recuperar un
texto relacionado puede producir una respuesta incorrecta si corresponde a otra versión.
La decisión del grupo se concretó en cinco preguntas (`st-037` a `st-041`) y un turno adicional
(`dlg-010`, turno 5), redactados con asistencia de IA y verificados por el grupo.

Las notas de asistencia en los archivos registran cómo se redactaron los ítems. El diseño final
incluye las decisiones, observaciones y ampliaciones del grupo; la asistencia en la redacción
no describe por sí sola la autoría de esas decisiones.

## Conjunto final

| Conjunto | Cantidad | Dev | Test |
|---|---:|---:|---:|
| Preguntas individuales | 41 | 8 | 33 |
| Diálogos | 11 | 2 | 9 |
| Escenarios multi-sesión | 5 | 1 | 4 |

Hay 50 turnos de diálogo y 29 sondas de memoria. Las preguntas individuales se distribuyen en
18 `topical`, 6 `identifier`, 13 `metadata` y 4 `out_of_corpus`.
El detalle de las correcciones, evidencias y límites está en D-014.

## Verificación en Colab

La ejecución conservada en `notebooks_con_salidas/02_eval_set.ipynb` terminó sin errores:

- La validación estructural y las referencias al corpus pasaron.
- Todos los ítems respondibles tienen gold a nivel de sección.
- El control de contaminación marcó solo `st-022`, de categoría `identifier`: literalidad esperada.
- BM25 encontró el documento gold en el top 10 en 25/37 casos (67,6 %) y la sección gold en
  21/37 (56,8 %). Los fallos de recuperación son casos para inspección; no implican por sí solos
  que una pregunta o su gold estén mal.
- Para las cuatro preguntas fuera del corpus, BM25 devolvió coincidencias que no deben
  confundirse con evidencia suficiente para responder.

El mensaje final «BORRADOR NO CONGELADO» del notebook ejecutado depende del flag
`FREEZE_AFTER_HUMAN_REVIEW = False`; no verifica la existencia de `eval/FROZEN.json`.
El archivo congelado ya existe. No corresponde volver a congelar por ese mensaje.

## Responsables y trazabilidad

D-014 registra la aprobación grupal del 2026-10-20. Falta completar los nombres de quienes
revisaron cada bloque; no se asignan responsables sin esa información.

| Archivo | Aprobación registrada | Responsables nominales |
|---|---|---|
| `eval/single_turn.jsonl` | Grupal, 2026-10-20 | Por completar |
| `eval/dialogues.jsonl` | Grupal, 2026-10-20 | Por completar |
| `eval/scenarios.jsonl` | Grupal, 2026-10-20 | Por completar |

Las huellas definitivas están en `eval/FROZEN.json`. Cualquier modificación futura del conjunto
requiere una nueva entrada de decisión y volver a calcular los resultados afectados.
Esta actualización documental no modifica la evaluación congelada.
