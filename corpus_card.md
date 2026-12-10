# Corpus Card · Legislación nacional argentina

**Estado:** versión consolidada al cierre de la Etapa 1

**Última actualización:** 2026-10-19

**Corpus del menú:** R3 · Legislación nacional argentina (`legalize-ar` + InfoLEG)

## 1. Resumen

Este corpus reúne normas nacionales argentinas en español y se usará para construir y evaluar un
sistema RAG jurídico. El subconjunto contiene seis normas centrales y todas las normas que InfoLEG
registra como modificatorias de alguna de ellas y que también están presentes en `legalize-ar`.

La selección no pretende abarcar toda la legislación argentina. Está diseñada para poner a prueba
la recuperación entre documentos jurídicamente relacionados y difíciles de distinguir: normas
centrales, textos ordenados, reformas y normas que citan o sustituyen los mismos artículos.

No se redujo el subconjunto después de la auditoría. Sus 282 normas se mantienen porque la
similitud entre la norma principal y sus modificatorias es parte del problema experimental, no un
ruido que deba eliminarse antes de medir el recuperador.

## 2. Fuentes, versión y licencia

| componente | fuente | versión fijada |
|---|---|---|
| Texto de las normas | repositorio `legalize-dev/legalize-ar` | commit `3d2450b5c09aafcdd59a085360a5c7ec19b65205` |
| Relaciones entre normas | dataset de normas modificatorias de InfoLEG, Ministerio de Justicia | SHA-256 `f4f46774e30ba8400a533ee64fa92566d82e23117c03535afd8db3f7c6bdbb2c` |

Según la ficha R3 del curso, el material se distribuye bajo **CC BY 4.0** y requiere atribución a
SAIJ / Ministerio de Justicia. La fuente cambia periódicamente: `legalize-ar` se resincroniza con
InfoLEG y el archivo de modificatorias se regenera en la misma URL. Por eso la reproducción de los
resultados depende del commit y del hash anteriores, no de descargar "la última versión".

## 3. Regla del subconjunto

Las seis normas centrales son:

- `LEY-24430`: Constitución Nacional.
- `LEY-26994`: Código Civil y Comercial de la Nación.
- `LEY-340`: Código Civil de Vélez.
- `LEY-20744`: Régimen de Contrato de Trabajo.
- `LEY-24240`: Defensa del Consumidor.
- `LEY-19550`: Ley General de Sociedades.

Entra además toda norma que InfoLEG identifica como modificatoria de al menos una norma central y
que existe en el commit fijado de `legalize-ar`. La regla es mecánica y reproducible; no se
eligieron modificatorias individuales a mano.

InfoLEG lista más modificatorias que las que están disponibles en `legalize-ar`. Para las seis
normas centrales se encontraron, respectivamente, 15/11, 94/25, 62/43, 265/123, 274/31 y 170/61
modificatorias listadas/presentes. La unión, eliminando repeticiones, produce **282 normas**.

## 4. Unidad documental y estructura

- **Documento:** una norma, correspondiente a un archivo Markdown de `legalize-ar`, con su texto
  consolidado al commit fijado.
- **`doc_id`:** el `identifier` de la fuente, por ejemplo `LEY-24240`. En el corpus fuente los
  31.326 identificadores auditados son únicos, coinciden con el nombre del archivo y tienen un
  `infoleg_id` único.
- **Sección:** en principio, un artículo. El contenido anterior al primer artículo se guarda como
  `preambulo` y las notas finales como `antecedentes`.
- **`section_id`:** combinación estable del documento, bloque y artículo, por ejemplo
  `LEY-24240#art-40bis`. Los anexos y reinicios de numeración necesitan bloques separados.

La implementación final distingue artículos propios de artículos ajenos reproducidos por una
norma modificatoria, admite las variantes de encabezado comprobadas en el corpus y conserva los
anexos o reinicios de numeración en bloques separados. Los casos observados durante la lectura
humana quedaron convertidos en pruebas de regresión que se ejecutan antes de escribir el corpus.

## 5. Tamaño medido

| medida | resultado |
|---|---:|
| Normas disponibles en la fuente completa | 31.326 |
| Documentos en el subconjunto | 282 |
| Tokens del texto crudo (`qwen3:8b`) | 2.732.869 |
| Caracteres después de la limpieza | 9.234.411 |
| Tokens después de la limpieza (`qwen3:8b`) | 2.540.750 |
| Ventanas equivalentes de 8.192 tokens | aproximadamente 310 |
| Secciones finales | 12.716 |
| Artículos detectados | 12.408 |
| Tokens por documento: mediana | 2.770 |
| Tokens por documento: percentil 90 | 19.089 |
| Tokens del documento más largo | 317.174 |

El corpus completo no entra en la ventana de contexto de 8.192 tokens usada con `qwen3:8b`.
Incluso la norma más larga excede ampliamente esa ventana. La recuperación y la selección de
secciones son, por lo tanto, necesarias.

## 6. Auditoría frente a las ocho preguntas

| propiedad | evidencia medida | consecuencia y etapa que la paga |
|---|---|---|
| 1. ¿La respuesta está ahí? | En general sí y en español. La cobertura numérica final del Anexo I del CCyC es 1–2.671 sin huecos, pero `LEY-340` es principalmente un índice y algunas fuentes consolidadas omiten o corrompen contenido. | Etapa 2 no debe crear preguntas cuya respuesta no esté realmente en el corpus ni usar como evidencia las secciones marcadas como defectuosas. |
| 2. ¿El texto está limpio? | No. El 90,6% de los 131.435 párrafos crudos tiene menos de 80 caracteres; hay 1.840 enlaces a InfoLEG, 134 enlaces internos de navegación y markup partido. | Etapa 1 une líneas, elimina sintaxis de enlaces conservando sus etiquetas, limpia markup y normaliza espacios y ordinales. |
| 3. ¿Tiene estructura? | Sí, pero se observaron 313 formas distintas de encabezado de artículo, anexos, reinicios y números repetidos. | Etapa 1 necesita un parser tolerante y pruebas de cobertura; Etapa 3 recuperará principalmente artículos. |
| 4. ¿Tiene identificadores estables? | Sí. Los 31.326 `identifier` son únicos, coinciden con los nombres de archivo y tienen `infoleg_id` único. | Se conservan como `doc_id`; los artículos reciben identificadores derivados y reproducibles. |
| 5. ¿Los metadatos son correctos? | No. Las 31.326 normas declaran `status: in_force`; 1.148 contradicen ese estado en `observaciones`. `last_updated` vale `1900-01-01` en 24.548 casos. En el subconjunto final hay 27 desacuerdos de vigencia sobre 282 normas. | Etapa 1 deriva vigencia y conserva el dato original; Etapas 3 y 6 deberán filtrar o priorizar por vigencia y fecha. |
| 6. ¿Cambia o tiene versiones? | Sí. Las fuentes se actualizan periódicamente y el historial reconstruido no tiene la misma calidad para todas las normas. | Etapa 1 fija commit y hash; Etapa 2 debe anotar versión/fecha cuando la respuesta dependa del tiempo. |
| 7. ¿Se puede evaluar? | Sí. Los números de norma y artículo permiten claves verificables; las modificatorias permiten consultas temporales y vecinos difíciles. | Etapa 2 construirá ítems con `gold_section_ids`, evidencia textual y verificación humana antes de congelarlos. |
| 8. ¿Cuán similares son los documentos? | La similitud es alta entre textos ordenados, modificatorias y normas con títulos repetidos. Se detectaron ocho pares con Jaccard ≥ 0,5 o contención ≥ 0,8. | Etapa 3 comparará recuperación léxica/densa, prefijos y reranking; la evaluación debe aceptar conjuntos de evidencia cuando corresponda. |

## 7. Limpieza aplicada

La versión final de `01_documents.ipynb`:

1. une líneas cortadas por la conversión HTML→Markdown sin atravesar estructuras jurídicas;
2. retira la sintaxis Markdown de los enlaces pero conserva el texto identificador de la norma;
3. elimina índices de navegación y enlaces de “Antecedentes Normativos”;
4. retira markup después de reconstruir líneas partidas;
5. elimina residuos de exportación de Word;
6. repara encabezados de artículo partidos o pegados cuando el patrón es inequívoco;
7. normaliza Unicode a NFC y `°` a `º` cuando funciona como ordinal numérico;
8. conserva trazabilidad hacia la norma y su fuente.

La limpieza redujo el texto de 9.565.796 a 9.234.411 caracteres y de 131.435 a 45.236 párrafos.
No intentamos que todos los textos se vieran diferentes: preservamos el contenido jurídico y
modificamos solamente su representación. Las normas que ya venían limpias cambian poco; los
artículos reproducidos por una modificatoria permanecen en el texto, aunque no abren una sección
propia.

## 8. Defectos conocidos y riesgos

- El parser final registra **105 números de artículo repetidos dentro de un bloque** y **29 bloques
  renumerados**. No los elimina: agrega un sufijo estable cuando es necesario y conserva la señal
  para poder revisarla.
- Tres documentos no producen artículos. `DEC-1795-2014` es solo un decreto de promulgación;
  `DNU-27-2018` conserva capítulos y notas de derogación, pero no su articulado; `LEY-340` es
  principalmente un índice temático. Estos casos están identificados en `source_issues`.
- El Anexo I del Código Civil y Comercial cubre todos los números de 1 a 2.671, incluidos 762 y
  1536. Sin embargo, la fuente fijada coloca texto del artículo 1.673 bajo el encabezado del
  artículo 1. La sección `LEY-26994#anexoi/art-1` se conserva y se marca como corrupta; no se usará
  como evidencia gold.
- La sección estructural más grande es el preámbulo sin articulado de `DNU-27-2018`, estimado en
  27.374 tokens. El artículo más grande se estima en 19.629 tokens. La Etapa 3 deberá subdividir
  estas secciones en chunks compatibles con la ventana, sin cambiar sus ids estructurales.
- El campo de vigencia de la fuente no es confiable. La regla basada en `observaciones` contempla
  fechas numéricas y fechas escritas en castellano, pero no reemplaza una interpretación jurídica
  completa ni resuelve toda derogación parcial.
- Ocho pares casi duplicados fueron detectados, pero ninguno se marcó automáticamente como
  `duplicate_of`: textos parecidos pueden representar versiones o normas jurídicamente distintas.
- Un clon superficial no ofrece una historia completa y uniforme para responder qué decía una
  norma en una fecha pasada.

Aceptamos estas limitaciones como propiedades documentadas de la fuente. El `documents.jsonl`
final valida contra `schema.Document`, sus identificadores quedan fijados y puede utilizarse para
construir y congelar la evaluación de la Etapa 2.

## 9. Lectura humana de diez documentos crudos

La auditoría seleccionó con semilla fija los siguientes documentos. El grupo completó la lectura
integral y la comprobación manual de cada archivo. Los hallazgos y sus implicancias técnicas están
documentados en [`revision_10_documentos.md`](revision_10_documentos.md).

| documento | título | longitud cruda | estado de lectura | observaciones humanas |
|---|---|---:|---|---|
| `LEY-27587` | Código Civil y Comercial de la Nación | 2.446 caracteres | Verificado | Ley modificatoria; reproduce artículos de otra norma y puede inducir secciones espurias. |
| `LEY-24692` | Régimen de Contrato de Trabajo | 1.050 caracteres | Verificado | Dos artículos propios; los incisos y el artículo citado no deben separarse como artículos de esta ley. |
| `DL-28208-1947` | Vialidad | 3.606 caracteres | Verificado | Ver revisión detallada. |
| `LEY-24076` | Gas Natural | 59.442 caracteres | Verificado | Ver revisión detallada. |
| `LEY-24937` | Consejo de la Magistratura | 56.156 caracteres | Verificado | Ver revisión detallada. |
| `LEY-24576` | Ley de Contrato de Trabajo | 2.835 caracteres | Verificado | Ver revisión detallada. |
| `LEY-23472` | Créditos Laborales — Creación de Fondo de Garantía | 11.594 caracteres | Verificado | Ver revisión detallada. |
| `LEY-25148` | Delegación de Facultades | 4.057 caracteres | Verificado | Ver revisión detallada. |
| `DNU-332-2020` | Programa de Asistencia de Emergencia al Trabajo y la Producción | 28.574 caracteres | Verificado | Ver revisión detallada. |
| `LEY-24658` | Convenciones | 25.618 caracteres | Verificado | Ver revisión detallada. |

La revisión registró si el texto estaba completo, si el título y la norma coincidían, si los
artículos se reconocían correctamente, si había anexos o reinicios de numeración, si aparecían
restos de HTML/Markdown, si las notas de reforma afectaban la vigencia y qué defectos no habían
quedado expuestos por las métricas automáticas.

## 10. Usos previstos y límites

El corpus es adecuado para experimentar con:

- búsqueda por número de norma y artículo;
- preguntas sustantivas cuya respuesta se encuentra en un artículo;
- distinción entre una norma central y sus modificatorias;
- consultas en las que la vigencia o la fecha cambian la respuesta;
- comparación de recuperación léxica, densa, híbrida y con reranking;
- conversación con una fecha de referencia recordada.

No debe presentarse como una base jurídica exhaustiva, actualizada en tiempo real ni apta para dar
asesoramiento legal. Una respuesta del sistema debe citar la norma y el artículo recuperados, y
los casos sensibles a vigencia requieren verificación contra la fuente oficial.

## 11. Reproducibilidad y artefactos

- Notebook de auditoría: `00_auditoria_r3.ipynb`.
- Notebook de construcción: `01_documents.ipynb`.
- Modelo generador previsto: `qwen3:8b`.
- Ventana configurada: `num_ctx=8192`.
- Artefactos pesados: Google Drive, `projecto_rag/artifacts`.
- Documentos finales: 282.
- Secciones finales: 12.716.
- Hash del `documents.jsonl` final:
  `d7b5354303d2f1c19bc3fa039e71630fe5f7a84f9b4d3c75f6e387b944d0c3b1`.
- Manifiesto: `documents.jsonl.manifest.json`, generado junto al corpus en Google Drive.

El hash identifica la versión del corpus contra la cual se deberá congelar la evaluación. Si se
modifica la limpieza, la segmentación o el subconjunto, tendremos que generar un nuevo hash y
registrar la decisión antes de continuar los experimentos.

## 12. Cierre de las Etapas 0 y 1

- [x] Completar y registrar la lectura humana integral de los diez documentos (ver
  `revision_10_documentos.md`).
- [x] Corregir el parser de artículos y convertir los errores observados en pruebas de regresión.
- [x] Regenerar `documents.jsonl`, validar sus 282 documentos y fijar el hash final.
- [x] Actualizar esta tarjeta con las cifras finales, las limitaciones y los defectos de fuente.
- [x] Estabilizar los `doc_id` y `section_id` que usará la evaluación.

Con estas condiciones cumplidas damos por cerradas las Etapas 0 y 1. El siguiente paso es crear,
revisar humanamente y congelar el conjunto de evaluación de la Etapa 2 contra el hash final.
