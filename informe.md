# Informe · Retrieval & Memory Lab (R3 · legislación nacional argentina)

> **Borrador en construcción.** Cada sección se completa al cerrar su etapa. Las cifras salen de
> los notebooks ejecutados y del registro de decisiones (`decision_log.md`). La sección de la
> Etapa 3 la redactó un asistente de IA a partir de las salidas del notebook; el grupo la revisa y
> la ajusta antes de la entrega (ver "Uso de IA").

## Etapa 3 · Recuperación sobre nuestro corpus

### Qué medimos

Indexamos las 12.716 secciones de los 282 documentos (12.408 son artículos; el resto, preámbulos y
notas finales). Cada sección se cortó en **hijos** de hasta 300 tokens del reranker (16.414 en total)
y se entrega como **padre**, con tope de 1.200 tokens del generador: las secciones más largas se
parten en varios padres (13.076 en total). Comparamos
siete filas que agregan una pieza por vez, todas con el **mismo presupuesto de entrega**: 3.000
tokens del generador por pregunta (las filas entregaron entre 2.964 y 2.976 en promedio). Antes de
ver resultados fijamos las métricas primarias (`answer_delivered` y `sec@5`) y la cota de ruido:
bootstrap del 95% por fila y test de signos exacto sobre las preguntas discordantes. Con 30
preguntas, hacen falta al menos 6 discordantes en la misma dirección para p < 0,05 (D-015).

| fila | doc@5 | sec@1 | sec@5 [IC 95%] | MRR sec | sección entregada | respuesta entregada [IC 95%] | ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| `bm25` | 0,47 | 0,17 | 0,27 [0,13–0,43] | 0,23 | 0,53 | 0,67 [0,50–0,83] | 1 |
| `dense` | 0,60 | 0,27 | 0,50 [0,33–0,67] | 0,40 | 0,73 | 0,83 [0,70–0,97] | 34 |
| `+prefix` | 0,77 | 0,33 | 0,63 [0,47–0,80] | 0,47 | 0,83 | 0,87 [0,73–0,97] | 35 |
| `+lexical` | 0,70 | 0,33 | 0,57 [0,40–0,73] | 0,45 | 0,73 | 0,80 [0,67–0,93] | 36 |
| `+rerank` | 0,77 | 0,47 | 0,70 [0,53–0,87] | 0,59 | 0,80 | 0,87 [0,73–0,97] | 338 |
| `+parent` | 0,77 | 0,47 | 0,70 [0,53–0,87] | 0,59 | 0,80 | 0,87 [0,73–0,97] | 353 |
| `+meta_filter` | 0,77 | 0,47 | 0,70 [0,53–0,87] | 0,59 | 0,77 | 0,83 [0,70–0,93] | 335 |

*Preguntas de un turno, `test`, n = 30. Segunda muestra: 38 reescrituras oráculo de los diálogos.*

| comparación | sec@5 (ganó/perdió/empate) | p | respuesta entregada | p |
|---|---|---:|---|---:|
| `bm25 → dense` | 8 / 1 / 21 | 0,039 | 6 / 1 / 23 | 0,125 |
| `dense → +prefix` | 5 / 1 / 24 | 0,219 | 1 / 0 / 29 | 1,000 |
| `+prefix → +lexical` | 3 / 5 / 22 | 0,727 | 0 / 2 / 28 | 0,500 |
| `+lexical → +rerank` | 6 / 2 / 22 | 0,289 | 2 / 0 / 28 | 0,500 |
| `+rerank → +parent` | 0 / 0 / 30 | 1,000 | 1 / 1 / 28 | 1,000 |
| `+parent → +meta_filter` | 0 / 0 / 30 | 1,000 | 0 / 1 / 29 | 1,000 |

### ¿Qué piezas se ganaron su costo, por encima de la cota de ruido, y cuáles sacamos?

Con nuestro criterio, **una sola diferencia supera la cota**: el canal denso le gana al léxico en
`sec@5` (8 a 1, p = 0,039). Ninguna pieza acumulativa la supera en la muestra principal. Lo
decimos así y no como "el reranker mejora 13 puntos", porque con 30 preguntas un salto de 0,57 a
0,70 está dentro de lo que el azar puede producir.

La ventaja del denso no es un detalle de la técnica: es consecuencia de cómo escribimos la vara.
En la Etapa 2 reescribimos las preguntas temáticas en lenguaje coloquial para que no copiaran el
artículo ("un chico sin plata", "un abogado gratis", frente a "asignarle de oficio un letrado").
BM25 depende justamente de esa coincidencia, y en temáticas entrega la sección correcta entre las
cinco primeras en 4 de 14 preguntas.

Lo que conservamos para la Etapa 4, y por qué, ya que ninguna pieza ganó por sí sola:

- **Prefijo contextual:** va en la misma dirección en las dos muestras (5/1 y 5/0) y es
  significativo con las dos juntas (10/1, p = 0,012). Ese análisis conjunto es secundario. Cuesta
  una pasada de embeddings y nada de latencia. Se queda.
- **Léxico + reranker, juntos:** el léxico solo es ambiguo (baja temáticas y sube metadatos, ver
  abajo), y el reranker repara lo que la fusión desordena. Con los dos, la parte alta del ranking
  es la mejor medida (`sec@1` 0,47, MRR 0,59). Eso nos importa para la Etapa 5, donde el
  presupuesto de pasajes se va a achicar y solo van a entrar los primeros. El costo es real: 10
  veces más latencia (36 → 338 ms por consulta).
- **Sacamos el filtro de metadatos** (ver la última pregunta).
- **No medimos** denso + prefijo + reranker sin el canal léxico. Es la pregunta obvia después de
  ver la tabla, pero elegirla ahora sería ajustar contra la vara después de mirarla. Si la
  probamos, irá como rama exploratoria rotulada.

### Movimiento más grande: ¿qué mostró abrir la caja? ¿Ganó por la razón que da su paper?

El movimiento más grande en respuesta entregada entre filas acumulativas fue
`+prefix → +lexical`. Es chico (2 discordantes), pero es el más instructivo, porque **perdió** y
la caja muestra exactamente por qué:

| pregunta | gold | denso | BM25 | fusionado |
|---|---|---:|---:|---:|
| `st-002` (publicidad que promete algo) | `LEY-24240#art-8` | **1** | no aparece en 100 | 20 |
| `st-011` (abogado gratis para un menor) | `LEY-26061#art-27` | 10 | no aparece en 100 | 19 |

En los dos casos el canal léxico **no tenía ninguna señal** sobre el artículo correcto. Sus
candidatos eran artículos del Código Civil y Comercial que comparten palabras genéricas con la
pregunta. La fusión por rangos recíprocos (RRF) le da a un pasaje que solo un canal pone primero
1/61 ≈ 0,016. Un pasaje que los dos canales ponen en, digamos, el puesto 15 suma 2/75 ≈ 0,027 y
lo supera. Así, el acuerdo entre dos canales mediocres enterró el acierto de uno.

RRF (Cormack et al., 2009) funciona cuando los canales aciertan en preguntas distintas y fallan de
forma más o menos independiente. Acá no se cumple el supuesto: en preguntas coloquiales el canal
léxico no falla "distinto", directamente no ve nada. Por eso el léxico sube en metadatos (`sec@5`
0,36 → 0,55, donde las preguntas nombran leyes, números y fechas) y baja en temáticas (0,79 →
0,50).

El reranker, en cambio, sí ganó por la razón de su paper (Nogueira y Cho, 2019): lee la pregunta y
el pasaje **juntos** y vuelve a subir los artículos que la fusión había bajado. En temáticas
`sec@5` vuelve de 0,50 a 0,71; en identificadores llega a 5 de 5.

En `sec@5`, el movimiento acumulativo con más discordantes fue `+lexical → +rerank` (8, 6 a 2). En
la muestra conjunta fue `dense → +prefix` (11, 10 a 1). El prefijo agrega justo lo que el cuerpo
del artículo no dice: el nombre y el número de la ley, el número de artículo y el año.

### Documento vs sección vs respuesta entregada: ¿qué tan separados están y qué predice para la Etapa 4?

En la configuración elegida (`+parent`): `doc@5` 0,77, `sec@5` 0,70, sección gold entregada 0,80
y respuesta entregada 0,87.

- **Documento → sección** (0,77 → 0,70): la brecha es chica porque casi siempre que llega la norma
  correcta llega también el artículo. En este corpus un acierto de documento solo dice poco: el
  Código Civil y Comercial tiene 2.671 artículos y la LCT vigente está repartida en tres
  documentos.
- **Sección → respuesta entregada** (0,80 → 0,87): la respuesta "llega" **más** seguido que la
  sección gold. Eso no es una mejora de la recuperación. Algunas claves (fechas como "1 de enero de
  2027", números como "27.077") aparecen también en otros artículos, y la contención las cuenta
  igual. Es la trampa del enunciado: una clave presente no garantiza que el pasaje correcto haya
  llegado.

**Predicción para la Etapa 4.** El techo de la generación con esta recuperación está alrededor de
0,80-0,87. En las preguntas donde la sección no llega (~20%), esperamos dos fallas: abstenciones
correctas o respuestas "fieles al pasaje equivocado". Son el caso que preparamos con los pares
viejo/nuevo de la LCT (`st-037`/`st-038`). Por eso la Etapa 4 tiene que puntuar la **cita**
además de la contención, y comparar contra la fila oráculo para separar fallas de recuperación de
fallas de generación.

### Con tokens igualados, ¿muchos hijos o pocos padres?

**Da igual en este corpus**, y la razón es estructural. Con el mismo presupuesto, entregar padres
(12,1 pasajes en promedio) o hijos (15,2) produjo resultados idénticos: 0 cambios en `sec@5` y un
empate 1 a 1 en respuesta entregada. El padre mediano mide ~143 tokens del generador, y hay
solo 3.698 hijos más que secciones: al menos 7 de cada 10 secciones entran enteras en un solo hijo.
Para esas secciones, el hijo y el padre son el mismo texto.

Igual elegimos **padres**: con el mismo resultado, entregan artículos completos (no un inciso
cortado a la mitad) y un solo marcador `[doc · sección]` por pasaje, lo que simplifica las citas de
la Etapa 4. En un corpus de artículos largos (como los de 19.000 tokens que existen en el nuestro,
pero son raros), la respuesta probablemente sería otra.

### ¿Ayudó el filtro de metadatos, y en qué categoría?

**No.** No cambió ningún ranking por encima de la cota (0 / 0 en `sec@5`) y perdió una respuesta:
`st-030` ("¿todavía existe el Fondo de Garantía… de la ley 23.472?"). Ese fallo lo habíamos
anticipado en D-015: InfoLEG solo nos dio las modificatorias de las seis normas centrales, y la
respuesta está en la ley 27.802, que deroga a la 23.472 pero no figura en su familia.

Tampoco tenía mucho margen para ayudar. Las preguntas que nombran una norma (`identifier`, y
parte de `metadata`) ya llegaban a `sec@5` = 1,00 en identificadores con la fila anterior: el
prefijo ya pone el nombre de la ley dentro del texto indexado. Un filtro duro solo puede sacar
candidatos, y acá los que sacó eran los correctos. Lo dejamos afuera de la configuración de la
Etapa 4.

### Dos lecturas más

- **Las reescrituras oráculo casi no discriminan** (respuesta entregada 0,97 desde la fila
  densa). Al escribirlas para que se entiendan sin historial, nombran la ley explícitamente. Para
  la Etapa 5 esto anticipa que la dificultad no va a estar en el recuperador sino en convertir el
  turno conversacional ("¿y cómo deben explicarme las condiciones?") en una consulta de esa
  calidad.
- **La recuperación sola no sabe decir "no está".** El puntaje máximo de las preguntas sin
  respuesta se superpone con el de las respondibles: con el coseno denso, 49 de 83 respondibles
  puntúan por debajo de la peor sin respuesta; con el reranker, 26 de 83. Con solo 6 preguntas sin
  respuesta no podemos fijar un umbral confiable. La abstención la tiene que decidir el generador
  en la Etapa 4.

### Limitaciones

- n = 30 en la muestra principal: las tablas por categoría (5-14 preguntas) son descriptivas.
- 13 de 13.076 padres superan el tope por hasta 31 tokens (no contamos el marcador al agruparlos).
  No afecta la comparación: la entrega cuenta los tokens reales.
- La corrida se reanudó desde resultados guardados (`resuming, 623 items`) con la misma
  configuración. El tiempo de la primera corrida completa no quedó registrado en `run_report.json`.

## Etapa 4 · Respuestas fundamentadas

> Borrador redactado con IA a partir de las salidas de `04_grounded_answers` (segunda corrida,
> D-019 y D-020). La revisión manual de respuestas la tiene que verificar el grupo.

### Qué medimos

`qwen3:8b` (`think=False`, temperatura 0, `num_ctx` 8.192, `num_predict` 700) responde las 41
preguntas de un turno con un JSON `analysis → answer → can_answer → citations`, en tres filas:
`closed_book` (sin pasajes), `retrieval` (la configuración elegida en la Etapa 3, 3.000 tokens) y
`oracle` (las secciones gold). El ensamblador cuenta cada pasaje con el tokenizer del generador y
`llm.chat` compara el prompt entero con el `prompt_eval_count` del servidor: la diferencia fue de
−4 tokens en las 119 llamadas medidas (la plantilla). La puntuación no usa juez: abstención desde
`can_answer`, contención de la clave, veredicto desde la primera palabra para las de sí/no, y
citas contra lo entregado.

| fila | correct [IC 95%] | veredicto | abstención fuera del corpus | cita válida | cita gold |
|---|---|---:|---:|---:|---:|
| `closed_book` | 0,03 [0,00–0,10] | 0,83 | 0/3 | — | — |
| `retrieval` | 0,57 [0,40–0,73] | 0,83 | 2/3 | 0,93 | 0,63 |
| `oracle` | 0,60 [0,40–0,77] | 0,83 | 2/3 | 0,97 | 0,90 |

*Preguntas `test`: 30 respondibles y 3 fuera del corpus.*

### Una primera tabla que medía otra cosa

La primera corrida dio `correct` 0,33 para `retrieval` y 0,23 para `oracle`, con el veredicto en
0,92. Un oráculo por debajo de la recuperación no es plausible, y al leer las respuestas
encontramos la causa: el prompt decía "empezá con Sí o No" y el modelo respondía solo "Sí" o
"No", incluso a preguntas abiertas. Una respuesta de una palabra nunca puede contener la clave.
Corregimos la instrucción, pusimos un largo mínimo a `answer` y agregamos un control (`solo sí/no`)
que en la segunda corrida dio 0 en las tres filas. Ninguna llamada había fallado: la tabla
simplemente medía el formato y no las respuestas.

### De las preguntas en las que llegó el pasaje con la respuesta, ¿cuántas se respondieron bien, y cómo eran las fallas?

En la fila `retrieval`, la sección gold llegó en 24 de las 30 preguntas. La puntuación automática
cuenta 16 bien y 8 en la celda "lo tenía, respondió otra cosa". Leídas una por una, esas 8 se
parten en dos grupos:

- **4 están bien, con otras palabras** (`st-010`, `st-015`, `st-017`, `st-039`). "El empleador no
  podrá castigarte por apagar tu celular" no contiene la clave "no podrá ser sancionada", pero es la
  respuesta correcta. La contención es estricta a propósito, y por eso subestima.
- **4 son errores reales de generación con el pasaje correcto delante:**
  - `st-023`: lee mal la escala del artículo 150 y responde 21 días de vacaciones en lugar de 14.
  - `st-027`: atribuye a la ley 26.994 una fecha que fijó la 27.077, aunque la 27.077 estaba entre
    los pasajes.
  - `st-030`: el artículo dice que el Fondo de Garantía se deroga "a partir del 1/1/2027" y el
    modelo concluye que "no existe más", con "hoy" en 18/10/2026. También falla en el oráculo: es
    razonamiento temporal, no recuperación.
  - `st-037`: confunde el piso del 67% del nuevo artículo 245 (un piso del tope de la base de cálculo) con la indemnización mínima, que es de un mes.

Con la revisión manual, `retrieval` responde bien 22 de 30 (0,73). La contención automática
subestima unos 17 puntos.

### Brecha entre el oráculo y la mejor fila; entre libro cerrado y la mejor fila

- **Libro cerrado → recuperación:** 16 a 0 en preguntas que cambiaron (p < 0,001). Sin pasajes el
  modelo acierta 1 de 30 e inventa números de ley con total seguridad. Es lo que esperábamos: la
  vara mide recuperación y no preentrenamiento (el chequeo del enunciado: si a libro cerrado se
  respondiera la mitad, la vara mediría memoria). Además, el modelo no conoce la reforma laboral
  de 2026.
- **Recuperación → oráculo:** 8 a 7 (p = 1,0), sin diferencia medible. Con 3.000 tokens, lo que
  limita no es que llegue el pasaje, sino qué hace el modelo con él y cuánto ve la contención. El
  reparto sí cambia: el oráculo gana en metadatos (0,36 → 0,73), donde las preguntas de vigencia
  necesitan el artículo exacto, y pierde en temáticas (0,64 → 0,43). Con muestras de 11 y 14
  preguntas, esas columnas son descriptivas.

### ¿Con qué frecuencia citó un pasaje que no se le dio, o se abstuvo teniendo la respuesta?

- **Citas inválidas:** 2 de 30 en `retrieval` y 1 en `oracle`. La del oráculo es un id inventado
  que se parece al real (`DEC-395-1976` por `DEC-390-1976`). Una cita es una afirmación del modelo
  y hay que verificarla contra lo entregado.
- **Abstenciones con la respuesta en el contexto:** 0 en `retrieval`. Las dos abstenciones
  (`st-003`, `st-038`) fueron preguntas cuya sección gold no llegó: el comportamiento correcto.
- **Fuera del corpus:** se abstuvo en 2 de 3 con pasajes, y en 0 de 3 a libro cerrado, donde
  respondió inventando.

### Un prompt demasiado grande

Con los pasajes del recuperador sin presupuesto, el prompt de `st-002` midió 10.797 tokens según
nuestra cuenta, con `num_ctx` 8.192. Con la guarda puesta, `llm.chat` lanzó `ContextOverflow`
antes de mandarlo. Con la guarda apagada, el servidor **evaluó 4.098 tokens**, no devolvió ningún
error y el modelo respondió un JSON perfectamente formado, que invoca "la Ley 26.994" y no
menciona el artículo 8 de la Ley 24.240, el pasaje que responde la pregunta. Solo la comparación
entre nuestra cuenta y la del servidor (`SILENT_TRUNCATION`) lo delata.

### Las preguntas de versiones

| pregunta | qué pide | `retrieval` | `oracle` | lectura |
|---|---|---|---|---|
| `st-022` | art. 245 (vale cualquier versión) | bien | bien | llegaron las dos versiones |
| `st-040` | qué ley cambió el art. 4 en 2016 | bien | bien | |
| `st-031` | vigencia del CCyC | bien | bien | |
| `st-037` | indemnización mínima **nueva** | mal | bien en sustancia* | confunde el piso del 67% con el mínimo |
| `st-039` | costas, **nueva** | bien en sustancia* | bien | |
| `st-038` | indemnización mínima **vieja** | se abstuvo | bien | solo llegó la reforma |
| `st-041` | término **viejo** | mal | bien | solo llegó la reforma: respondió con el término nuevo |
| `st-029` | hasta cuándo rige el teletrabajo | mal | bien | llegó la ley vieja sin la reforma que la deroga |
| `st-030` | ¿todavía existe el Fondo? | mal | mal | trata una derogación futura como pasada |

\* La contención los marca como incorrectos; la lectura manual, como correctos.

Tres patrones:

1. **El recuperador tira hacia la reforma.** Las preguntas sobre el texto *anterior* dicen
   "antes de la reforma laboral de 2026", y esas palabras, más el año "2026" del prefijo de la
   ley nueva, traen la ley 27.802 en lugar del texto ordenado de 1976. Con el texto viejo delante
   (oráculo), el modelo responde bien.
2. **Si llega una sola versión, el modelo la usa:** se abstiene (`st-038`) o responde con la
   versión que tiene (`st-041`, `st-029`): "fiel al pasaje equivocado". Es el caso que anticipamos
   al armar los pares viejo/nuevo en la Etapa 2.
3. **El razonamiento temporal falla aun con el pasaje correcto** (`st-030`): la fecha de "hoy"
   está en el prompt, y el modelo igual lee "deróguese a partir de 2027" como algo ya ocurrido.

### ¿Importó la posición?

No la medimos. Con ~12 pasajes en ~3.000 tokens no hay una ventana en la que valga la pena
perderse, y un resultado nulo no refutaría *Lost in the Middle* (Apéndice B.2).
