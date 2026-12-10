# Registro de decisiones

**Proyecto:** RAG sobre legislación nacional argentina

**Inicio del registro:** 2026-10-15

**Última actualización:** 2026-10-30

Este archivo es continuo. Cada cambio relevante de corpus, representación, evaluación,
recuperación, presupuesto o alcance debe quedar registrado con su evidencia y consecuencia.
Cualquier modificación posterior del conjunto de evaluación congelado deberá agregarse como una
nueva entrada, sin borrar la decisión anterior.

## Presupuesto y plan inicial

### Recursos conocidos

- Entorno de ejecución objetivo: Google Colab con GPU Tesla T4.
- VRAM observada: 15,64 GB.
- Generador: `qwen3:8b` servido por Ollama.
- Ventana configurada: `num_ctx=8192`.
- Persistencia: artefactos pesados en Google Drive; código, notebooks limpios y documentación en
  GitHub.
- Corpus limpio final: 2.540.750 tokens, aproximadamente 310 ventanas de 8.192.
- Unidad estructural: artículos; la corrida final produjo 12.716 secciones, de las cuales 12.408
  son artículos detectados.

### Costos medidos hasta ahora

| etapa | tiempo de pared | llamadas al LLM | observación |
|---|---:|---:|---|
| `00_auditoria_r3` | 284,4 s | 13 | Incluye preparación del modelo y cinco preguntas a libro cerrado. |
| `01_documents` | 76,6 s | 0 | Limpieza, segmentación, validación y conteo de tokens. |

### Plan de trabajo

1. Cerrar la auditoría con lectura humana de diez documentos y documentar el corpus.
2. Corregir y validar la segmentación antes de considerar estable `documents.jsonl`.
3. Crear la evaluación solo con identificadores de sección definitivos y congelarla antes de
   observar resultados de recuperación.
4. Implementar y comparar recuperación sobre el mismo conjunto congelado.
5. Construir respuestas fundamentadas con citas y presupuesto de tokens verificado.
6. Medir conversación y memoria manteniendo explícito el reparto de la ventana.

Las Etapas 1 y 2 son obligatorias. La prioridad experimental posterior será llegar a la Etapa 5,
porque allí se mide el reparto entre contexto recuperado e historial. Las Etapas 6 y 7 se decidirán
según el tiempo medido, la VRAM y el beneficio conceptual. Esto no implica reducir el corpus.

## Decisiones

### D-001 · Elegir R3: legislación nacional argentina

**Fecha:** 2026-10-15

**Estado:** vigente

**Decisión.** Usar `legalize-ar` como fuente de textos y las relaciones de InfoLEG como fuente de
modificatorias.

**Motivo.** El corpus tiene identificadores jurídicos explícitos, estructura por artículo,
relaciones entre normas y un componente temporal real. Permite evaluar no solo similitud textual,
sino también vigencia y confusión entre una norma y sus reformas.

**Costo aceptado.** Los metadatos de vigencia no son confiables, los encabezados varían y el
historial de reformas tiene cobertura desigual. Estas dificultades forman parte del experimento y
deben medirse, no ocultarse.

### D-002 · Fijar las fuentes por contenido y no por “última versión”

**Fecha:** 2026-10-15

**Estado:** vigente

**Decisión.** Fijar `legalize-ar` en el commit
`3d2450b5c09aafcdd59a085360a5c7ec19b65205` y el ZIP de modificatorias por SHA-256
`f4f46774e30ba8400a533ee64fa92566d82e23117c03535afd8db3f7c6bdbb2c`.

**Motivo.** Las fuentes cambian y la URL de InfoLEG puede servir contenido nuevo sin cambiar de
nombre. Además, las fechas de commits de `legalize-ar` representan publicaciones jurídicas y no
permiten identificar de forma segura cuál fue la descarga usada.

**Consecuencia.** Una actualización futura del corpus será una nueva versión experimental y
deberá generar nuevos hashes y una entrada adicional en este registro.

### D-003 · Mantener el subconjunto completo de 282 normas

**Fecha:** 2026-10-15

**Estado:** vigente

**Decisión.** Conservar las seis normas centrales más todas sus modificatorias presentes en
`legalize-ar`. No achicar el corpus después de conocer su tamaño.

**Motivo.** Las modificatorias son los vecinos confundibles que vuelven significativa la
evaluación. Quitarlas facilitaría artificialmente la recuperación y eliminaría parte del problema
jurídico que se quiere estudiar.

**Alternativa descartada.** Elegir solo las seis normas centrales o una muestra pequeña de
modificatorias.

**Costo aceptado.** 2.540.750 tokens limpios, documentos de hasta 317.174 tokens y 12.716
secciones en la corrida final. El corpus no entra en contexto y exige recuperación.

### D-004 · Definir documento como norma y sección como artículo

**Fecha:** 2026-10-15

**Estado:** vigente y validada

**Decisión.** Representar cada norma como un `Document` y cada artículo como una sección. Usar el
`identifier` de la fuente como `doc_id` y derivar `section_id` del documento, bloque y número de
artículo.

**Motivo.** Los usuarios y las respuestas jurídicas citan normas y artículos. Esa unidad mantiene
trazabilidad y permite construir claves de evaluación comprensibles.

**Implementación validada.** El parser final separa anexos y reinicios en bloques, reconoce
variantes de puntuación y sufijos, y evita abrir una sección nueva para los artículos ajenos que
una norma modificatoria reproduce. Los diez documentos revisados y otros casos límite del corpus
se convirtieron en pruebas de regresión.

**Límite aceptado.** Algunas secciones estructurales exceden la ventana del modelo. La Etapa 3 las
subdividirá en chunks sin cambiar los identificadores de documento y sección fijados acá.

### D-005 · Limpiar conservando identificadores y contenido jurídico

**Fecha:** 2026-10-15

**Estado:** vigente y validada

**Decisión.** Unir líneas artificialmente cortadas, retirar markup y navegación, conservar el texto
visible de los enlaces y normalizar los ordinales `°`/`º`.

**Motivo.** El texto visible de un enlace suele ser el nombre de una norma citada y es útil para
BM25 y para responder. En cambio, la URL y los enlaces internos de navegación no son contenido
jurídico relevante.

**Evidencia.** La limpieza final redujo 9.565.796 caracteres crudos a 9.234.411 y 131.435 párrafos
a 45.236. La lectura humana de diez documentos confirmó que deben preservarse con especial cuidado
las estructuras internas, los anexos, los incisos y los artículos reproducidos por normas
modificatorias; el detalle se conserva en `revision_10_documentos.md`.

### D-006 · No confiar en `status` ni en `last_updated`

**Fecha:** 2026-10-15

**Estado:** vigente

**Decisión.** Conservar los campos originales para trazabilidad, pero derivar una primera señal de
vigencia desde `observaciones` y las notas de reforma del cuerpo. Tratar `1900-01-01` como dato
faltante.

**Motivo.** Todas las 31.326 normas aparecen como `in_force`, aunque 1.148 se contradicen en
`observaciones`; 24.548 usan `1900-01-01` como fecha de relleno. En el subconjunto final se
detectaron 27 desacuerdos de vigencia.

**Límite.** La regla automática no constituye interpretación jurídica y puede fallar ante
derogaciones parciales o relaciones no expresadas en el texto. La recuperación deberá exponer la
fuente y la fecha, no presentar la señal derivada como certeza legal.

### D-007 · No eliminar automáticamente los casi duplicados

**Fecha:** 2026-10-15

**Estado:** vigente

**Decisión.** Medir similitud, pero no marcar ni borrar automáticamente documentos por superar un
umbral léxico.

**Motivo.** Un texto ordenado y una ley, o dos reformas similares, pueden ser intercambiables para
una consulta y diferentes para otra. La vigencia y la fecha pueden importar más que la similitud.

**Evidencia.** La primera corrida detectó ocho pares con Jaccard ≥ 0,5 o contención ≥ 0,8. No se
asignó ningún `duplicate_of` automáticamente.

### D-008 · Considerar provisoria la primera salida de la Etapa 1

**Fecha:** 2026-10-18

**Estado:** superada el 2026-10-19 por la corrida final

**Decisión.** No usar todavía el hash
`8f10b7b4dd36dcda4b3124aff98d1df8691806c6ddda656826bf893950348af2` para crear o congelar la
evaluación.

**Motivo.** La validación encontró cuatro normas sin artículos, 348 números duplicados dentro de
un bloque, los artículos 762 y 1536 ausentes en el CCyC y una sección `art-1` cuyo texto comienza
en el artículo 673. Además, una sección estimada en 81.557 tokens es incompatible con la unidad
conceptual elegida.

**Resultado.** Convertimos los defectos anteriores en pruebas. La corrida final recuperó la
cobertura numérica 1–2.671 del Anexo I del CCyC, redujo los duplicados dentro de bloque de 348 a
105, dejó tres documentos sin artículos por razones explicadas de la fuente y redujo el mayor
artículo estimado a 19.629 tokens. El defecto de contenido de `LEY-26994#anexoi/art-1` no se
inventó ni ocultó: quedó registrado en `source_issues`.

### D-009 · Separar código reproducible, resultados pesados y evidencia ejecutada

**Fecha:** 2026-10-18

**Estado:** vigente

**Decisión.** Mantener en GitHub notebooks limpios y documentación; guardar los artefactos pesados
en `MyDrive/projecto_rag/artifacts`; conservar aparte copias de los notebooks ejecutados para la
entrega final.

**Motivo.** Evita subir salidas grandes o tokens secretos, permite reproducir desde Colab y protege
los resultados ante el reinicio de la máquina virtual.

**Repositorio de trabajo.** `https://github.com/lourdesMV/Proyecto-RAG.git`, con el repositorio del
curso configurado como `upstream`.

### D-010 · Posponer la Etapa 2 hasta estabilizar los identificadores

**Fecha:** 2026-10-18

**Estado:** cumplida el 2026-10-19

**Decisión.** No redactar ni congelar todavía los ítems de evaluación.

**Motivo.** Los `gold_section_ids` dependen de la segmentación. Corregirla después de congelar la
evaluación obligaría a editar el conjunto congelado o dejaría referencias inválidas.

**Condición de salida cumplida.** La cobertura del CCyC y las pruebas de secciones son
satisfactorias, `documents.jsonl` valida y el hash definitivo quedó registrado en D-012.

### D-011 · Cerrar la revisión humana de diez documentos crudos

**Fecha:** 2026-10-18

**Estado:** completada

**Decisión.** Dar por cumplida la lectura integral y verificación manual de los diez documentos
seleccionados por la auditoría con semilla fija.

**Evidencia.** El grupo leyó cada archivo completo, comprobó su estructura y registró los hallazgos
en [`revision_10_documentos.md`](revision_10_documentos.md). La revisión confirmó casos de normas
modificatorias que reproducen artículos ajenos, incisos que no deben convertirse en secciones
independientes y otros patrones que el parser debe tratar explícitamente.

**Consecuencia.** La lectura humana de la Etapa 0 queda cerrada. Los defectos encontrados pasan a
ser requisitos y casos de prueba para corregir la segmentación de la Etapa 1 antes de regenerar y
congelar `documents.jsonl`.

### D-012 · Cerrar la Etapa 1 y fijar la versión del corpus

**Fecha:** 2026-10-19

**Estado:** completada

**Decisión.** Dar por estable la representación documental producida por `01_documents.ipynb` y
usarla como base de la evaluación de la Etapa 2.

**Evidencia.** La corrida completa terminó con estado `ok`, sin llamadas al LLM ni errores. El
archivo `documents.jsonl` validó contra `schema.Document` con 282 documentos, 12.716 secciones y
9.234.411 caracteres. Las pruebas de regresión verificaron los diez documentos revisados, los 22
artículos del DNU 332/2020, los 22 artículos del anexo de la Ley 24.658, los 8 artículos de la Ley
9.667 y la cobertura numérica 1–2.671 del Anexo I del Código Civil y Comercial.

**Versión fijada.** El hash del corpus final es
`d7b5354303d2f1c19bc3fa039e71630fe5f7a84f9b4d3c75f6e387b944d0c3b1`. El artefacto y su
manifiesto se guardan en `MyDrive/projecto_rag/artifacts/full/`.

**Limitaciones aceptadas.** Tres fuentes no contienen artículos utilizables y cinco documentos
tienen problemas expresamente registrados en `source_issues`. La sección corrupta
`LEY-26994#anexoi/art-1` no se usará como evidencia gold. Las secciones que exceden la ventana se
subdividirán recién en la Etapa 3.

**Consecuencia.** Los `doc_id` y `section_id` quedan fijados para redactar, verificar y congelar la
evaluación. Cualquier cambio posterior en limpieza, subconjunto o segmentación requiere un nuevo
hash y una nueva entrada en este registro.

### D-013 · Preparar un borrador asistido de la evaluación sin congelarlo

**Fecha:** 2026-10-20

**Estado:** cumplida el 2026-10-20; ver D-014

**Decisión.** el grupo generó un primer borrador completo de los tres conjuntos de la
Etapa 2 y reservar el congelamiento hasta que el grupo revise cada fila contra el corpus.

**Motivo.** El grupo prefirió partir de una propuesta amplia y corregirla en conjunto. Congelar el
borrador antes de esa revisión convertiría cada corrección humana en una modificación formal del
benchmark y obligaría a invalidar resultados posteriores.

**Borrador generado.** Se prepararon 36 preguntas individuales (18 `topical`, 6 `identifier`, 8
`metadata` y 4 `out_of_corpus`), 10 diálogos con 44 turnos y 4 escenarios con 24 sondas. Hay 8
preguntas `dev` y 28 `test`; las seis habilidades de memoria aparecen cuatro veces cada una.

**Trazabilidad.** Todas las filas generadas llevan una nota de asistencia. Los `gold` fueron
contrastados automáticamente contra el `documents.jsonl` fijado y se documentaron las revisiones
pendientes en `revision_etapa_2.md`. El notebook `02_eval_set.ipynb` vuelve a validar los ids,
ejecuta el chequeo de contaminación y corre una recuperación BM25 de diagnóstico.

**Condición de salida.** La decisión quedará cumplida cuando el grupo revise y apruebe los tres
archivos, resuelva las observaciones del notebook, genere `eval/FROZEN.json` y lo commitee antes de
calcular resultados de la Etapa 3.

### D-014 · Corregir, verificar y congelar la evaluación

**Fecha:** 2026-10-20

**Estado:** congelada, verificada y commiteada (`39fd916`)

**Decisión.** Corregir el borrador de D-013, verificarlo fila por fila contra el corpus y
congelarlo con `schema.freeze_eval` antes de calcular cualquier resultado de la Etapa 3.

**Problemas del borrador y correcciones.** El grupo las revisó y aprobó. Además, identificó una omisión del
borrador: faltaban preguntas que compararan versiones viejas y nuevas de un artículo. El grupo
consideró importante evaluar esa distinción y pidió incorporarla. La IA asistió en la redacción
de esas incorporaciones; la elección de evaluar ese problema surgió del grupo.

| problema | corrección |
|---|---|
| Casi no había preguntas sobre las normas centrales: 0 de Contrato de Trabajo, 0 de Sociedades, 1 del Código Civil y Comercial. | Nuevas preguntas y un diálogo de Trabajo, una pregunta de Sociedades, preguntas y un diálogo del CCyC. |
| `identifier` preguntaba el número de una ley, que el modelo sabe de memoria, con gold en el preámbulo. | Las 6 preguntas nombran ahora un artículo exacto (14 bis y 42 CN, 2560 CCyC, 245 y 150 LCT, 1 LGS). |
| `metadata` eran solo fechas de sanción o promulgación. | 4 reemplazadas por preguntas de vigencia: Código de Vélez derogado, ley 27.077, teletrabajo y Fondo de Garantía derogados desde el 1/1/2027. |
| No había preguntas que compararan un artículo con su versión modificada. | 5 preguntas nuevas (`st-037` a `st-041`) y un turno nuevo en `dlg-010`, descriptos abajo. |
| `out_of_corpus` eran leyes enteras ausentes, no casos adyacentes. | 2 reemplazadas por artículos inexistentes de normas presentes (art. 2700 del CCyC, art. 130 CN). |
| Preguntas que copiaban la redacción del artículo. | 8 reescritas con lenguaje coloquial. |
| `st-005` tenía veredicto "no" pese a las excepciones del art. 5 de la ley 25.326. | Pasó a pregunta abierta, sin veredicto. |
| `dlg-010` (tarjetas de crédito) dependía de artículos afectados por el DNU 70/2023, difíciles de verificar. | Reemplazado por un diálogo de la Ley de Contrato de Trabajo. |

**Hallazgo: el texto vigente de la LCT está repartido entre tres documentos.**

- `LEY-20744` contiene el texto original de 1974 (`reform_quality: bootstrap-only`), con otra
  numeración: su art. 245 trata de la huelga y las vacaciones están en el art. 164.
- `DEC-390-1976` contiene el texto ordenado de 1976, el que se cita hoy, pero sin actualizar: su
  art. 245 conserva el mínimo de dos meses y el tope de tres salarios mínimos.
- El art. 245 **vigente** está en el art. 51 de la ley 27.802 (B.O. 06/03/2026, vigente desde su
  publicación según su art. 217): mínimo de un mes, tope sobre el promedio del convenio colectivo y
  piso del 67%. Lo mismo pasa con el art. 20 (pluspetición, art. 10 de la ley 27.802) y con el
  art. 2 (ámbito: "servicio doméstico" pasa a ser "personal de casas particulares", art. 1 de la
  ley 27.802).

Consecuencias para la evaluación. Las preguntas que valen para las dos versiones llevan el gold
como **conjunto** (`st-022` y `dlg-010` turnos 3-4: `DEC-390-1976#anexo1/art-245` + `LEY-27802#art-51`).
Las preguntas de comparación apuntan a una sola versión y forman pares:

| ítem | versión | gold | clave |
|---|---|---|---|
| `st-037` | nueva | `LEY-27802#art-51` | mínimo de un mes |
| `st-038` | vieja | `DEC-390-1976#anexo1/art-245` | dos meses |
| `st-039` | nueva | `LEY-27802#art-10` | "sobreestimación de los créditos" |
| `st-040` | nota de sustitución | `LEY-24240#art-4` + `LEY-27250` | ley 27.250 |
| `st-041` | vieja | `DEC-390-1976#anexo1/art-2` | "servicio doméstico" |
| `dlg-010` turno 5 | nueva | `LEY-27802#art-51` (+ texto viejo) | ¿cambió con la reforma? → sí |

Se comprobó que la clave de `st-037` no aparece en el texto viejo y la de `st-038` no aparece en
el nuevo, así que la contención distingue las dos versiones. Un sistema que solo recupere la norma
central responde la versión vieja: es exactamente el caso "fiel al pasaje equivocado" de la
Etapa 4.

**Conjunto congelado.** 41 preguntas individuales (18 `topical`, 6 `identifier`, 13 `metadata`, 4
`out_of_corpus`; 8 `dev` y 33 `test`), 11 diálogos con 50 turnos y 5 escenarios con 29 sondas (5
por habilidad, salvo `preference`, con 4). 45 filas tienen `expected_verdict`. El gold es un
conjunto en 3 de las 37 preguntas con respuesta y en 7 de los 48 turnos con respuesta. El escenario
nuevo `scn-005` usa la fecha simulada de la sesión para cambiar la ley aplicable (teletrabajo
derogado desde el 1/1/2027).

**Controles previos al congelamiento.**

- `schema.validate_eval` contra el `documents.jsonl` final: 0 errores y 0 avisos. El corpus usado
  para congelar se reconstruyó con `01_documents.ipynb` en otra máquina y dio el mismo hash
  `d7b5354303d2f1c19bc3fa039e71630fe5f7a84f9b4d3c75f6e387b944d0c3b1`.
- La clave de respuesta de cada ítem respondible aparece en el texto de al menos una de sus
  secciones gold.
- Contaminación, con stemming en español: fuera de la categoría `identifier`, ningún ítem comparte
  5 o más palabras consecutivas con su sección gold. Antes de corregir había un ítem marcado
  (`dlg-004`, turno 1) y tres preguntas con 86-100% de vocabulario compartido (`st-006`, `st-011`,
  `st-015`); después, entre 7% y 30%. `st-022` comparte "artículo 245 de la Ley de Contrato de
  Trabajo" con la ley 27.802, que es lo esperado en una pregunta de identificador.
- BM25 de diagnóstico (solo léxico, hit@5 de sección): `topical` 5/18, `identifier` 5/6,
  `metadata` 8/13; 18/37 en total. Que BM25 no se acerque al techo en las preguntas temáticas
  indica que no copian la redacción del corpus. Que sí lo haga en `identifier` es lo esperado,
  porque esas preguntas nombran el artículo. Este número es un diagnóstico de la vara, no un
  resultado de la Etapa 3.

**Huellas.** `eval/FROZEN.json`: `single_turn.jsonl` `4318cd8e…`, `dialogues.jsonl` `6d684910…`,
`scenarios.jsonl` `032d1c64…`, corpus `d7b53543…`. El conjunto se congeló tres veces el mismo día,
siempre antes de calcular cualquier resultado, así que ningún número quedó invalidado: (1) con 36
preguntas y 49 turnos; (2) agregando las comparaciones viejo/nuevo; (3) registrando en `notes` la
verificación humana de esas comparaciones. Solo la tercera vale.

**Verificación humana.** El grupo leyó cada fila junto al texto de su artículo gold en una planilla
de revisión y aprobó el conjunto el 2026-10-20, incluidas las 5 preguntas de comparación y los
turnos 3-5 de `dlg-010`. Cada fila lo indica en `notes`. Pendiente: registrar quién revisó cada
bloque en la tabla de responsables de `revision_etapa_2.md`.

**Consecuencia.** A partir de acá, cualquier edición de `eval/` es una nueva entrada de este
registro, y todo resultado calculado antes de esa edición se vuelve a correr o se descarta.
`schema.load_eval(..., documents_path=...)` rechaza un conjunto o un corpus modificados.

### D-015 · Diseño de la Etapa 3 registrado antes de ver resultados

**Fecha:** 2026-10-22

**Estado:** implementada en `03_retrieval.py` / `03_retrieval.ipynb`; pendiente la corrida completa
en Colab (T4) y la lectura de resultados.

**Decisión.** Medir siete filas sobre el mismo índice y el mismo presupuesto, agregando una pieza
por vez: `bm25` y `dense` como líneas de base, y después `+prefix`, `+lexical` (RRF, k = 60),
`+rerank`, `+parent` y `+meta_filter`. `diff_rows` corta la ejecución si una fila acumulativa
cambia más de una variable. HyDE queda afuera: necesita una llamada al LLM por pregunta y no
apunta a la pregunta central del proyecto (el reparto de la ventana).

**Índice.**

| pieza | valor | motivo |
|---|---|---|
| padre | el artículo (sección de la Etapa 1), tope 1.200 tokens del generador | es la unidad que se cita; los artículos más largos se parten en padres consecutivos |
| hijo | ≤ 300 tokens del reranker **con el prefijo**, ~45 de solapamiento | entra con la consulta en los 512 del cross-encoder; corta por párrafo > oración > palabras y nunca cruza artículos |
| prefijo | `norma · título · artículo · año · estado` desde metadatos, sin LLM | las preguntas citan "la ley 24.240" y el cuerpo del artículo casi nunca repite el número |
| denso | `BAAI/bge-m3`, fp16, `max_seq_length` 512, revisión fijada | multilingüe; nuestros hijos no superan ~300 tokens |
| léxico | `bm25s` + Snowball español + normalización de identificadores | "24.240" = "24240", "8º bis" = "8bis", sin tildes, tokens de un carácter conservados |
| reranker | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, 50 hijos | multilingüe; uno entrenado solo en inglés empeora el español |
| filtro | si la pregunta nombra una norma, se restringe a su familia (`metadata.modifies`) | el art. 245 vigente de la LCT está en la ley 27.802, no en la LCT |

**Comparación por presupuesto, no por k.** Todas las filas entregan hasta 3.000 tokens del
generador (`qwen3:8b`), contados con su tokenizer e incluyendo el marcador `[doc_id · section_id]`
que usará la Etapa 4. El notebook avisa si dos filas consecutivas difieren en más de 10%.

**Métricas primarias, fijadas antes de mirar:** `answer_delivered` (la clave de respuesta llega
al texto entregado) y `sec@5`. `doc@k` se reporta, pero en este corpus un acierto de documento
dice poco (el CCyC tiene 2.671 artículos).

**Cota de ruido.** Bootstrap del 95% por fila (2.000 remuestreos, semilla 1337) y test de signos
exacto sobre las discordantes entre filas consecutivas. Con ~30 preguntas hacen falta al menos 6
discordantes en el mismo sentido para p < 0,05. Una pieza "gana" solo si supera esa cota en las
preguntas de un turno **y** no se invierte en la segunda muestra.

**Segunda muestra.** Además de las 30 preguntas `test` respondibles de un turno, corremos las
mismas filas sobre las `oracle_rewrite` de los diálogos (preguntas autónomas, escritas y
verificadas a mano en la Etapa 2). Se reportan aparte. No se editó ningún archivo de `eval/`.

**Límite conocido del filtro, declarado antes de medir.** InfoLEG solo registra las
modificatorias de las seis normas centrales. Si una pregunta nombra una norma no central y la
respuesta está en otra que la deroga (`st-030`: ley 23.472 → ley 27.802), el filtro excluye el
gold. El notebook imprime qué preguntas pierden el gold por el filtro.

**Verificación previa.** El código se probó de punta a punta en CPU con un corpus reducido
(69 normas, construido con el mismo código de la Etapa 1, sin el ZIP de InfoLEG) y modelos de
juguete: todos los ids gold existen, ningún par (consulta, hijo) supera la ventana del reranker,
la corrida se reanuda sin recalcular nada y ninguna consulta falla. Esos números no se reportan.

**Costo estimado.** Sin llamadas al LLM. Dos pasadas de `bge-m3` sobre los hijos (con y sin
prefijo) y ~18.000 pares para el reranker. Lo estimamos en 15-25 minutos en una T4; se registra el
tiempo real en `run_report.json`.

### D-016 · Resultados de la Etapa 3 y configuración para la Etapa 4

**Fecha:** 2026-10-24

**Estado:** corrida completa en Colab (T4), leída contra la cota de ruido de D-015.

**Corrida.** Corpus `d7b53543…` (282 documentos, 12.716 secciones), vara `be971bd8…`. Índice de
16.414 hijos y 13.076 padres (las secciones de más de 1.200 tokens se parten en varios padres); `bge-m3@5617a9f61b`, reranker `@1427fd6529`. Ningún par
(consulta, hijo) supera los 512 tokens del reranker, ningún hijo se trunca en el embedder y todos
los ids gold están en el índice. Sin llamadas al LLM. La copia con salidas va en la entrega.

**Tabla principal (un turno, `test`, n = 30, ~2.970 tokens entregados en todas las filas).**

| fila | doc@5 | sec@1 | sec@5 | MRR sec | sec entregada | respuesta entregada | ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| `bm25` | 0,467 | 0,167 | 0,267 | 0,229 | 0,533 | 0,667 | 1 |
| `dense` | 0,600 | 0,267 | 0,500 | 0,400 | 0,733 | 0,833 | 34 |
| `+prefix` | 0,767 | 0,333 | 0,633 | 0,465 | 0,833 | 0,867 | 35 |
| `+lexical` | 0,700 | 0,333 | 0,567 | 0,446 | 0,733 | 0,800 | 36 |
| `+rerank` | 0,767 | 0,467 | 0,700 | 0,590 | 0,800 | 0,867 | 338 |
| `+parent` | 0,767 | 0,467 | 0,700 | 0,590 | 0,800 | 0,867 | 353 |
| `+meta_filter` | 0,767 | 0,467 | 0,700 | 0,586 | 0,767 | 0,833 | 335 |

**Pareadas (sec@5 ganó/perdió; p del test de signos).** `bm25→dense` 8/1, p = 0,039;
`dense→+prefix` 5/1, p = 0,22; `+prefix→+lexical` 3/5, p = 0,73; `+lexical→+rerank` 6/2,
p = 0,29; `+parent` y `+meta_filter` 0/0. En `answer_delivered` ninguna comparación supera la cota.

**Lectura, con el criterio fijado en D-015.**

- **Solo una diferencia supera la cota en la muestra principal:** el canal denso le gana al léxico
  en `sec@5`. Coincide con la Etapa 2: las preguntas temáticas se escribieron en lenguaje coloquial,
  sin copiar el corpus. BM25 sobre hijos sin prefijo queda en 0,267.
- **Prefijo:** mejora en la misma dirección en las dos muestras (5/1 y 5/0) y es significativo solo
  con las dos juntas (10/1, p = 0,012). Ese análisis conjunto es secundario. Cuesta una pasada más
  de embeddings y nada de latencia: lo conservamos.
- **Léxico vía RRF:** baja `sec@5` en temáticas (0,79 → 0,50) y la sube en metadatos (0,36 →
  0,55). No supera la cota en ninguna dirección. Al abrir la caja, en las dos preguntas que perdieron
  la respuesta (`st-002`, `st-011`) BM25 no encontró la sección gold entre sus 100 candidatos, y la
  fusión bajó un acierto denso del puesto 1 al 20 (y del 10 al 19). Con k = 60, un pasaje que solo un
  canal pone primero suma 1/61, y lo superan pasajes que los dos canales ponen en posiciones
  intermedias. RRF supone que los canales aciertan de forma parecida; acá uno no encontró nada.
- **Reranker:** recupera lo que perdió la fusión y mejora la parte alta del ranking (`sec@1`
  0,333 → 0,467, MRR 0,446 → 0,590), sin superar la cota (6/2). Multiplica la latencia por ~10
  (36 → 338 ms por consulta).
- **Hijos vs padres con los mismos tokens:** idénticos (1/1 en respuesta entregada). Es esperable en
  este corpus: el padre mediano mide ~143 tokens del generador y hay solo 3.698 hijos más que
  secciones (16.414 para 12.716), así que al menos 7 de cada 10 secciones son un solo hijo. Con padres se entregan menos pasajes
  (12,1 vs 15,2) y cada uno es un artículo completo, con un solo marcador de cita.
- **Filtro de metadatos:** no cambia ningún ranking por encima de la cota y pierde `st-030`, el caso
  declarado de antemano en D-015.
- **Documento, sección y respuesta.** En la mejor fila, `doc@5` 0,767, `sec@5` 0,700, sección
  entregada 0,800 y respuesta entregada 0,867. Que la respuesta llegue más seguido que la sección
  gold indica que algunas claves (fechas, números de ley) aparecen también en otros artículos. Es la
  trampa de la contención: en la Etapa 4 la puntuación de la respuesta tiene que mirar también las
  citas.
- **Segunda muestra (reescrituras oráculo, n = 38):** casi en el techo desde `dense` (respuesta
  entregada 0,974). Las reescrituras nombran la norma explícitamente y no discriminan entre piezas.
  Para la Etapa 5 esto anticipa que la dificultad estará en convertir el turno conversacional en
  una buena consulta, no en el recuperador.
- **Fuera del corpus:** el puntaje máximo no separa las preguntas sin respuesta. Con el coseno denso,
  49 de 83 respondibles quedan por debajo de la peor sin respuesta; con el reranker, 26 de 83. La
  abstención la tiene que decidir el generador.

**Configuración para la Etapa 4:** fila `+parent` (denso con prefijo + BM25 con RRF + reranker +
artículos completos, 3.000 tokens). Es la mejor fila medida en `sec@1` y MRR, que pesan más cuando
la Etapa 5 achique el presupuesto de pasajes, y entrega artículos enteros con una cita por pasaje.
Una configuración sin el canal léxico no se midió. Probarla ahora sería una rama exploratoria
decidida después de ver los resultados, y la dejamos fuera por tiempo.

**Defecto menor encontrado.** 13 de 13.076 padres superan el tope de 1.200 tokens por hasta 31,
porque al agrupar no se contó el marcador `[doc · sección]`. No afecta las comparaciones: la entrega
cuenta los tokens reales de cada pasaje.

### D-017 · La entrega pasa al 1 de noviembre: nuevo plan

**Fecha:** 2026-10-24

**Estado:** vigente

**Decisión.** La entrega se movió del domingo 2026-10-25 al **sábado 2026-11-01**. Con la semana
extra no recortamos la Etapa 5, que es la pregunta central del proyecto. La Etapa 6 queda
condicionada al tiempo que sobre.

| fechas | trabajo | costo estimado |
|---|---|---|
| 24-25/10 | cerrar la Etapa 3: D-016, informe, merge | sin GPU |
| 26-27/10 | Etapa 4: ensamblador con presupuesto verificado y tres filas (libro cerrado, `+parent`, oráculo) sobre las preguntas de un turno | ~37 ítems × 3 filas ≈ 110 llamadas, ~30-40 min de T4 |
| 28-30/10 | Etapa 5: consulta (último turno, conversación, reescritura LLM, oráculo) y reparto de la ventana entre pasajes e historial | a presupuestar con la Etapa 4 medida |
| 31/10 | Etapa 6 solo si las anteriores están cerradas; si no, se recorta y se justifica acá | — |
| 1/11 | informe, zip con notebooks ejecutados y `run_report.json` | — |

**Motivo.** El enunciado recomienda una Etapa 5 real por encima de una Etapa 3 exhaustiva, y
recortar desde el final. El costo de la Etapa 4 se estima con 10-20 s por respuesta en una T4
(§7.3). Los tiempos reales se registran al correr.

### D-018 · Diseño de la Etapa 4 registrado antes de ver resultados

**Fecha:** 2026-10-27

**Estado:** implementada en `04_grounded_answers.py`, `retrieval.py` y `answering.py`; pendiente la
corrida en Colab.

**Tres filas sobre las 41 preguntas de un turno** (se reporta `test`): `closed_book` (solo la
pregunta), `retrieval` (configuración `+parent` de D-016, 3.000 tokens de pasajes) y `oracle` (las
secciones gold, completas). En las preguntas sin respuesta no hay gold: el oráculo recibe lo
recuperado.

**Generación.** `qwen3:8b`, `think=False`, temperatura 0, semilla 0, `num_ctx = 8.192` y
`num_predict = 700` en todas las llamadas, por la API nativa con `llm.structured`. Schema
`analysis → answer → can_answer → citations`: el razonamiento va primero en orden declarado y en
orden alfabético. El sistema le da al modelo la fecha de corte del corpus (18/10/2026) como "hoy" y
le pide distinguir texto original y reforma. Las preguntas de vigencia de la vara se escribieron
con esa misma fecha.

**Puntuación sin juez.**

| medida | cómo |
|---|---|
| abstención | `can_answer == false`; nunca buscando "no lo sé" en el texto |
| clave | contención de alguna `answer_key` tras normalizar tildes, ordinales, `(1)`, miles y coma decimal |
| veredicto | primera palabra del texto crudo: "Sí" = sí, "No" = no, otra cosa = `unclear`; una abstención no es un "no" |
| `correct` (primaria) | no se abstuvo, contiene la clave y, si es de sí/no, el veredicto es correcto |
| citas | válidas si están entre los `section_id` entregados; "cita gold" si alguna es gold |
| banderas | el booleano y el texto se contradicen; responde sin citar |
| errores | `r.error` o `ContextOverflow`: categoría propia, ni abstención ni respuesta |

**Controles.** (1) El recuperador del módulo `retrieval.py` tiene que reproducir pregunta por
pregunta el ranking y la entrega guardados por la Etapa 3. (2) Ningún prompt puede pasar
`num_ctx − num_predict`, verificado antes de la primera llamada. (3) Nuestra cuenta de tokens se
compara con el `prompt_eval_count` del servidor en cada llamada. (4) Una vez, a propósito, se arma
un prompt demasiado grande para ver saltar `ContextOverflow` y después `SILENT_TRUNCATION` con la
guarda apagada.

**Lectura.** Cota de ruido igual que en D-015: bootstrap del 95% y test de signos sobre las
discordantes (`closed_book → retrieval`, `retrieval → oracle`). Tabla 2×2 de la fila `retrieval`:
llegó el gold × respondió bien, separando "lo tenía, respondió otra cosa" de "fiel al pasaje
equivocado".

**Preguntas de versiones.** Una sección propia muestra, para `st-022`, `st-026`, `st-027`,
`st-029`, `st-030`, `st-031` y `st-037` a `st-041`, qué versiones de la norma llegaron al modelo y
qué respondió en cada fila. La contención puede dar falsos negativos cuando el modelo parafrasea
("no puede ser menor a un mes"), así que esas respuestas se imprimen completas para leerlas a mano.

**Fuera de alcance.** El experimento de posición del pasaje: con ~12 pasajes en ~3.000 tokens, un
resultado nulo no refutaría *Lost in the Middle*.

**Costo estimado.** 123 llamadas a 10-20 s cada una: 25-40 minutos de T4, más ~5 minutos de
instalación y descarga de `qwen3:8b`. Todas las llamadas quedan en `llm_cache/` y en
`results/04_grounded_answers.jsonl`, así que una desconexión no repite trabajo.

**Verificación previa.** Probado de punta a punta en CPU con el corpus reducido, los mismos stubs de
modelos de la Etapa 3 y un servidor de Ollama simulado: el recuperador reproduce la Etapa 3 en las
41 preguntas, la guarda salta y la corrida se reanuda sin repetir llamadas. Esos números no se
reportan.

**Corrección del 2026-10-30 (memoria).** La primera corrida en Colab se cayó por falta de RAM: el
recuperador (`bge-m3`, reranker, matrices y BM25) seguía cargado cuando Ollama cargó `qwen3:8b`, y
los dos juntos superan los ~13 GB de la VM. Como la Etapa 4 recupera las 41 preguntas una sola vez,
al principio, ahora libera esos modelos (`Retriever.release_models`) antes de `llm.setup` e imprime
la RAM libre en cada paso. No cambia ninguna decisión del diseño ni ningún resultado: la caída fue
antes de puntuar.

### D-019 · Primera corrida de la Etapa 4: el modelo respondía solo "Sí"/"No"

**Fecha:** 2026-10-30

**Estado:** corregida la instrucción; pendiente la segunda corrida.

**Qué pasó.** La primera corrida completa (123 llamadas, 0 errores, recuperador idéntico al de la
Etapa 3, cuenta de tokens a 4 del servidor en todas las llamadas, `qwen3:8b` 100% en GPU) dio:

| fila | correct | clave | veredicto | se abstuvo | abstención OOC | cita gold |
|---|---:|---:|---:|---:|---:|---:|
| `closed_book` | 0,00 | 0,00 | 0,83 | 0,13 | 0,33 | — |
| `retrieval` | 0,33 | 0,33 | 0,92 | 0,07 | 1,00 | 0,63 |
| `oracle` | 0,23 | 0,23 | 0,83 | 0,17 | 1,00 | 0,83 |

**Diagnóstico: la tabla medía otra cosa.** El oráculo por debajo de la recuperación no es
plausible, así que leímos las respuestas. Muchas eran solo "Sí" o "No", incluso en preguntas que
no son de sí/no ("¿cuál es la indemnización mínima?" → "Sí"). La regla 4 del prompt ("empezá
`answer` con Sí o con No") se entendió como "respondé solo Sí o No". Una respuesta así no puede
contener la clave de respuesta: el veredicto acertaba el 92% y `correct` daba 33%. De las 14
preguntas de la celda "lo tenía, respondió otra cosa", la mayoría eran respuestas de una palabra.

**Corrección.** (1) La regla pasa a pedir una o dos oraciones completas con el dato concreto
(regla, plazo, monto, fecha o número de ley) y prohíbe el "Sí"/"No" sin explicación. En las filas
con pasajes, además, pide usar sus palabras cuando sea posible: es una buena práctica para una
respuesta legal verificable, y declaramos que también acerca la respuesta a la clave. (2) `answer`
tiene un largo mínimo de 20 caracteres, que la gramática del servidor hace cumplir. (3) Una
columna nueva, `solo sí/no`, cuenta las respuestas de una o dos palabras.

**Qué NO cambiamos, a propósito.** La primera corrida también mostró errores que no son de
formato: `st-030` recibió el artículo que deroga el Fondo de Garantía "a partir del 1/1/2027" y
respondió que ya no existe; `st-023` leyó mal la escala de vacaciones (21 días en lugar de 14);
`st-029` respondió con la ley de teletrabajo original porque no le llegó la reforma que la
deroga. No agregamos reglas para esos casos: sería ajustar el prompt contra las preguntas `test`.
La segunda corrida dirá si persisten.

**Hallazgo de la guarda.** Con `strict_ctx=False`, un prompt de 10.720 tokens (por nuestra cuenta)
en `num_ctx = 8.192` llegó al servidor, que evaluó solo **4.098** tokens y respondió un JSON
válido y fluido, sin ningún error. `llm.chat` lo marcó como `SILENT_TRUNCATION`.

**Consecuencia.** Las filas de la primera corrida quedan en `results/04_grounded_answers.jsonl`
bajo su propia clave de configuración y no se mezclan con las de la segunda. El conjunto de
evaluación no cambió.

### D-020 · Resultados de la Etapa 4 (segunda corrida)

**Fecha:** 2026-10-30

**Estado:** corrida completa en Colab (T4); lectura automática y revisión manual de la fila
`retrieval` (a verificar por el grupo).

**Corrida.** 123 llamadas en 19,7 minutos (≈ 10 s por respuesta), 0 errores, 0 respuestas de
una o dos palabras, recuperador idéntico al de la Etapa 3 en las 41 preguntas. La cuenta propia
quedó a −4 tokens del servidor en las 119 llamadas no cacheadas, y `qwen3:8b` corrió 100% en GPU.
Prompts: mediana de 248 tokens (`closed_book`), 3.406 (`retrieval`) y 671 (`oracle`), lejos del
límite de 7.492.

**Tabla (test; 30 respondibles, 3 fuera del corpus).**

| fila | correct [IC 95%] | clave | veredicto | se abstuvo | abstención OOC | cita válida | cita gold |
|---|---|---:|---:|---:|---:|---:|---:|
| `closed_book` | 0,03 [0,00–0,10] | 0,03 | 0,83 | 0,07 | 0/3 | — | — |
| `retrieval` | 0,57 [0,40–0,73] | 0,60 | 0,83 | 0,07 | 2/3 | 0,93 | 0,63 |
| `oracle` | 0,60 [0,40–0,77] | 0,63 | 0,83 | 0,07 | 2/3 | 0,97 | 0,90 |

Pareadas en `correct`: `closed_book → retrieval` 16/0 (p < 0,001); `retrieval → oracle` 8/7
(p = 1,0). Por categoría, `retrieval` / `oracle`: identificador 0,80 / 0,80; metadatos 0,36 / 0,73;
temáticas 0,64 / 0,43.

**Lectura automática.**

- **La vara mide recuperación, no memoria.** A libro cerrado el modelo acierta 1 de 30 e inventa
  leyes con seguridad ("Ley 14.252", "Ley 26.821", "Ley 27.425"). No conoce la reforma de 2026: en
  `st-037` responde que "no existe una reforma laboral de 2026".
- **Entre `retrieval` y `oracle` no hay diferencia medible** (8 a 7): con 3.000 tokens, el límite
  está en la generación y en la puntuación, más que en lo que llega. Las dos filas se reparten
  distinto: el oráculo gana en metadatos (las preguntas de vigencia necesitan el artículo exacto) y
  pierde en temáticas.

**Revisión manual de las 13 respuestas `retrieval` marcadas como incorrectas (propuesta; la
verifica el grupo).**

| tipo | preguntas | lectura |
|---|---|---|
| bien respondidas, la contención no las ve | `st-010`, `st-015`, `st-017`, `st-039` | dicen lo correcto con otras palabras ("no podrá castigarte", "no puede presentarse… delitos y penas") |
| bien respondida con otra fuente | `st-006` | "no", apoyado en el art. 73 de la LCT (prohíbe indagar religión u opinión política) en lugar de la ley de datos personales |
| abstención justificada | `st-003`, `st-038` | el gold no llegó y el modelo dijo que no estaba en los pasajes |
| versión equivocada por recuperación | `st-029`, `st-041` | `st-029` recibió la ley de teletrabajo sin la reforma que la deroga y respondió con el texto viejo; `st-041` recibió solo la reforma y respondió con el término nuevo cuando se preguntaba por el viejo |
| error de generación con el pasaje correcto | `st-023`, `st-027`, `st-030`, `st-037` | escala de vacaciones mal leída (21 días por 14); atribuye a la ley 26.994 lo que fijó la 27.077 (que estaba entregada); trata como ya ocurrida una derogación "a partir del 1/1/2027"; confunde el piso del 67% (que es del tope de la base de cálculo) con la indemnización mínima |

Con esa lectura, `retrieval` respondió bien **22 de 30** (0,73) en lugar de 17: **la contención
subestima unos 17 puntos.** De las 8 restantes, 2 son abstenciones correctas, 2 son fallas de
recuperación de versión y 4 son fallas de generación. No corregimos `correct` en la tabla: la
revisión manual va aparte y es la que tiene que verificar el grupo.

**Versiones (lo que el grupo quería saber).**

- Cuando la pregunta nombra la reforma, el sistema la encuentra y la usa (`st-022`, `st-040`,
  `st-031` bien).
- Cuando pregunta por el texto **anterior** a la reforma (`st-038`, `st-041`), el recuperador trae
  solo la ley 27.802, porque la pregunta dice "reforma laboral de 2026" y el prefijo de la ley nueva
  dice "2026". Con el texto viejo delante (fila `oracle`) las dos se responden bien.
- **Fechas futuras:** en `st-030` las tres filas responden que el Fondo "no existe más" aunque el
  artículo dice que se deroga a partir del 1/1/2027 y "hoy" es 18/10/2026. Es una falla de
  razonamiento temporal del modelo, no de recuperación. No la corregimos con una regla en el prompt
  (sería ajustar contra `test`): queda como hallazgo.

**Citas.** Válidas en 28 de 30 respuestas de `retrieval`. En el oráculo aparece una cita
inventada (`DEC-395-1976#anexo1/art-2` por `DEC-390-1976#anexo1/art-2`): por eso las citas se
verifican contra lo entregado.

**Guarda.** Igual que en D-019: 10.797 tokens según nuestra cuenta, 4.098 evaluados por el
servidor, una respuesta JSON fluida y ningún error del servidor.

**Consecuencia para la Etapa 5.** El ensamblador y la puntuación quedan validados, y se reusan. La
métrica automática subestima: en la Etapa 5 conviene leer a mano una muestra de respuestas por
brazo antes de afirmar diferencias chicas.

## Uso de IA

Usamos un asistente de IA como apoyo para explicar el enunciado, organizar el repositorio,
redactar/actualizar `corpus_card.md` y `decision_log.md` y preparar el primer borrador de las
preguntas, diálogos y escenarios de la Etapa 2. Las cifras provienen de las ejecuciones guardadas de
los notebooks y las contrastamos con el enunciado y con nuestras revisiones del corpus.

La IA **no** reemplazó la lectura humana de los diez documentos crudos: el grupo leyó y verificó
los archivos completos y registró el resultado en `revision_10_documentos.md`. En la Etapa 2, El grupo intervino en el diseño del conjunto: detectó que faltaban
comparaciones entre versiones viejas y nuevas de los artículos y decidió incorporarlas porque
consideraba importante evaluar si el sistema distingue la norma original de sus modificaciones.
Esa decisión se concretó en `st-037` a `st-041` y en el turno 5 de `dlg-010`, con asistencia de IA
para su redacción. El grupo verificó las filas contra sus artículos gold y aprobó el conjunto.
Las notas de asistencia conservan la procedencia de la redacción; las decisiones y aportes del
grupo quedan documentados en D-014. No se calculó ningún resultado reportable de la Etapa 3 antes
del congelamiento.

En la Etapa 3 usamos un asistente de IA para implementar `03_retrieval.py` a partir del diseño del
enunciado y para probarlo con un corpus reducido. Las decisiones de diseño quedaron registradas en
D-015 antes de ver resultados. A partir de las salidas del notebook ejecutado, el asistente
también redactó la lectura de resultados de D-016 y el borrador de la sección de la Etapa 3 en
`informe.md`. El grupo corrió la etapa en Colab, revisó ese borrador contra las salidas y es
responsable de la versión final.

En la Etapa 4, el asistente implementó `retrieval.py`, `answering.py` y
`04_grounded_answers.py` siguiendo el enunciado, y redactó D-018. La sección de preguntas de
versiones responde a un pedido del grupo: verificar que el sistema distinga el texto original de
sus reformas.

## Pendientes inmediatos

- [x] Leer de principio a fin los diez documentos seleccionados por la auditoría y registrar los
  hallazgos en esta bitácora, en `corpus_card.md` y en `revision_10_documentos.md`.
- [x] Corregir el parser de artículos con pruebas de regresión.
- [x] Regenerar `documents.jsonl` y registrar el nuevo hash y las nuevas métricas.
- [x] Cerrar la Etapa 1 y fijar los identificadores contra el hash final.
- [x] Crear el borrador asistido de los tres conjuntos de la Etapa 2.
- [x] Revisar humanamente cada pregunta, turno, respuesta guionada, reescritura y sonda.
- [x] Ejecutar contaminación y BM25, resolver observaciones y congelar `eval/FROZEN.json`.
- [x] Verificar las 5 preguntas de comparación (`st-037` a `st-041`) y el turno 5 de `dlg-010`.
- [ ] Registrar quién revisó cada bloque en `revision_etapa_2.md`.
- [x] Commitear `eval/` junto con `FROZEN.json` antes de calcular resultados de la Etapa 3 (`39fd916`).
- [x] Implementar la Etapa 3 y registrar su diseño antes de ver resultados (D-015).
- [x] Correr `03_retrieval.ipynb` completo en Colab (T4) y guardar la copia con salidas.
- [x] Leer la tabla contra la cota de ruido, abrir la caja y elegir la configuración (D-016).
- [x] Borrador de la sección de la Etapa 3 en `informe.md` (redactado con IA; ver Uso de IA).
- [ ] Revisar y ajustar el borrador de la Etapa 3 antes de la entrega.
- [x] Implementar la Etapa 4 y registrar su diseño antes de ver resultados (D-018).
- [x] Primera corrida de la Etapa 4: problema de formato diagnosticado y corregido (D-019).
- [x] Segunda corrida de `04_grounded_answers.ipynb` y lectura de resultados (D-020).
- [ ] Verificar la revisión manual de D-020 contra los artículos gold, en `revision_etapa_4.md`.

### Registro de ejecución en Colab · 2026-10-21

La copia ejecutada `notebooks_con_salidas/02_eval_set.ipynb` terminó sin errores y validó los
41 ítems, 11 diálogos y 5 escenarios. El chequeo de contaminación marcó únicamente `st-022`,
de categoría `identifier`, por literalidad esperada. BM25 recuperó el documento gold entre los
primeros diez resultados en 25/37 casos y la sección gold en 21/37. Estos valores son un
diagnóstico de la Etapa 2; no justifican reformular preguntas para favorecer al recuperador.
El diagnóstico hit@5 anterior y este hit@10 usan cortes distintos y no se comparan directamente.
Esta actualización documental no modifica los JSONL ni el congelamiento.
