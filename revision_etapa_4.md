# Revisión humana de la Etapa 4

**Qué es.** Las 13 preguntas `test` que la puntuación automática marcó como incorrectas en la fila
`retrieval` de la segunda corrida (D-020). Para cada una: la pregunta, lo que se esperaba, lo que
respondió el modelo, el texto del artículo y la lectura propuesta por el asistente de IA.

**Qué hay que hacer.** Leer la respuesta contra el artículo y marcar si están de acuerdo con la
lectura propuesta. Si no, escribir la lectura del grupo. Con eso se actualiza el conteo de D-020
(propuesta: 22 de 30 bien).

**Fuentes.** Las respuestas salen del notebook ejecutado `Copia de 04_grounded_answers_V2.ipynb`.
Los artículos salen del corpus fijado (commit `3d2450b5` de `legalize-ar`), procesado con el mismo
código de `01_documents`. Ante cualquier duda, comparar con `documents.jsonl` o con InfoLEG.

| # | pregunta | lectura propuesta | ¿de acuerdo? |
|---|---|---|---|
| 1 | `st-010` | Bien en sustancia (la contención no lo ve) | ☐ sí ☐ no |
| 2 | `st-015` | Bien en sustancia (la contención no lo ve) | ☐ sí ☐ no |
| 3 | `st-017` | Bien en sustancia (la contención no lo ve) | ☐ sí ☐ no |
| 4 | `st-039` | Bien en sustancia (la contención no lo ve) | ☐ sí ☐ no |
| 5 | `st-006` | Bien, con otra fuente | ☐ sí ☐ no |
| 6 | `st-003` | Abstención justificada | ☐ sí ☐ no |
| 7 | `st-038` | Abstención justificada | ☐ sí ☐ no |
| 8 | `st-029` | Mal: versión equivocada por recuperación | ☐ sí ☐ no |
| 9 | `st-041` | Mal: versión equivocada por recuperación | ☐ sí ☐ no |
| 10 | `st-023` | Mal: error de generación con el pasaje correcto | ☐ sí ☐ no |
| 11 | `st-027` | Mal: error de generación con el pasaje correcto | ☐ sí ☐ no |
| 12 | `st-030` | Mal: error de razonamiento temporal | ☐ sí ☐ no |
| 13 | `st-037` | Mal: error de generación con el pasaje correcto | ☐ sí ☐ no |

**Revisó:** ______________ · **Fecha:** ______

---

## 1. `st-010` · topical

**Pregunta:** ¿La opinión de una persona menor de edad debe considerarse de la misma manera sin importar su madurez?

**Se esperaba:** clave 'conforme a su madurez y desarrollo' · veredicto **no**

**Respondió el modelo:** No, la opinión de una persona menor de edad debe ser tenida en cuenta según su edad y grado de madurez, según lo establece el artículo 113 de la Ley 26994.

**Citó:** `['LEY-26994#anexoi/art-113']`

**Artículo `LEY-26061#art-24`** (gold):

> ARTICULO 24.— DERECHO A OPINAR Y A SER OIDO. Las niñas, niños y adolescentes tienen derecho a:
>
> a) Participar y expresar libremente su opinión en los asuntos que les conciernan y en aquellos que tengan interés;
>
> b) Que sus opiniones sean tenidas en cuenta conforme a su madurez y desarrollo.
>
> Este derecho se extiende a todos los ámbitos en que se desenvuelven las niñas, niños y adolescentes; entre ellos, al ámbito estatal, familiar, comunitario, social, escolar, científico, cultural, deportivo y recreativo.

**Lectura propuesta:** Bien en sustancia (la contención no lo ve). Dice que la opinión se tiene en cuenta según edad y madurez: es lo que pide la clave. Citó el art. 113 del CCyC y no el art. 24 de la ley 26.061, pero el art. 24 también estaba entre los pasajes.

**¿De acuerdo?** ☐ sí ☐ no · **Lectura del grupo (si no):** 

---

## 2. `st-015` · topical

**Pregunta:** Trabajo desde casa: si apago el celular cuando termina mi horario, ¿me pueden castigar por eso?

**Se esperaba:** clave 'no podrá ser sancionada' · veredicto **no**

**Respondió el modelo:** No, el empleador no podrá castigarte por apagar tu celular cuando termina tu horario de trabajo, ya que la Ley 27555 establece que la persona que trabaja bajo la modalidad de teletrabajo tiene derecho a no ser contactada fuera de su jornada laboral. [LEY-27555 · LEY-27555#art-5]

**Citó:** `['LEY-27555#art-5']`

**Artículo `LEY-27555#art-5`** (gold):

> Artículo 5º- Derecho a la desconexión digital. La persona que trabaja bajo la modalidad de teletrabajo tendrá derecho a no ser contactada y a desconectarse de los dispositivos digitales y/o tecnologías de la información y comunicación, fuera de su jornada laboral y durante los períodos de licencias. No podrá ser sancionada por hacer uso de este derecho.
>
> El empleador no podrá exigir a la persona que trabaja la realización de tareas, ni remitirle comunicaciones, por ningún medio, fuera de la jornada laboral.

**Lectura propuesta:** Bien en sustancia (la contención no lo ve). "No podrá castigarte" equivale a "no podrá ser sancionada". Cita el artículo correcto.

**¿De acuerdo?** ☐ sí ☐ no · **Lectura del grupo (si no):** 

---

## 3. `st-017` · topical

**Pregunta:** ¿Puede presentarse una iniciativa popular para crear o modificar delitos y penas?

**Se esperaba:** clave 'materia penal' · veredicto **no**

**Respondió el modelo:** No, no puede presentarse una iniciativa popular para crear o modificar delitos y penas.

**Citó:** `['LEY-24747#art-3', 'LEY-24430#b1/art-39']`

**Artículo `LEY-24747#art-3`** (gold):

> ARTICULO 3 º-No podrán ser objeto de iniciativa popular los proyectos referidos a reforma constitucional, tratados internacionales, tributos, presupuesto y materia penal.

**Lectura propuesta:** Bien en sustancia (la contención no lo ve). Responde que no se puede proponer delitos y penas: el artículo excluye la "materia penal".

**¿De acuerdo?** ☐ sí ☐ no · **Lectura del grupo (si no):** 

---

## 4. `st-039` · metadata

**Pregunta:** Si un trabajador reclama en un juicio mucho más de lo que le corresponde, ¿qué agregó la reforma laboral de 2026 sobre quién paga las costas?

**Se esperaba:** clave 'sobreestimación de los créditos', 'sobreestimación', 'manera objetiva'

**Respondió el modelo:** Si un trabajador reclama en un juicio mucho más de lo que le corresponde, la reforma laboral de 2026 establece que las costas deberán ser soportadas solidariamente entre la parte y el profesional actuante, en caso de pluspetición inexcusable.

**Citó:** `['LEY-27802#art-10']`

**Artículo `LEY-27802#art-10`** (gold):

> Artículo 10.- Sustitúyese el artículo 20 de la Ley de Contrato de Trabajo N° 20.744 (t.o. 1976) y sus modificaciones, por el siguiente:
>
> Artículo 20: Gratuidad. El trabajador o sus derecho-habientes gozarán del beneficio de la gratuidad en los procedimientos judiciales o administrativos derivados de la aplicación de esta ley, estatutos profesionales o convenciones colectivas de trabajo. Su vivienda no podrá ser afectada al pago de costas en caso alguno.
>
> En cuanto si de los antecedentes del proceso resultase pluspetición inexcusable, configurándose ésta de manera objetiva en caso de sobreestimación de los créditos reclamados, las costas deberán ser soportadas solidariamente entre la parte y el profesional actuante.
>
> Capítulo II
>
> Del Contrato de Trabajo en General
>
> Sección I
>
> Del contrato y la relación de trabajo

**Lectura propuesta:** Bien en sustancia (la contención no lo ve). Describe la regla de costas solidarias por pluspetición inexcusable. No usa la palabra "sobreestimación". Revisar si la omisión cambia el sentido.

**¿De acuerdo?** ☐ sí ☐ no · **Lectura del grupo (si no):** 

---

## 5. `st-006` · topical

**Pregunta:** ¿Me pueden exigir que cuente mi religión o qué partido voto?

**Se esperaba:** clave 'ninguna persona puede ser obligada' · veredicto **no**

**Respondió el modelo:** No, el empleador no puede exigir que cuente su religión o qué partido vota, según el artículo 73 del Decreto 390/1976 y el artículo 73 de la Ley 26911.

**Citó:** `['DEC-390-1976#anexo1/art-73', 'LEY-26911#art-73']`

**Artículo `LEY-25326#art-7`** (gold):

> ARTICULO 7º — (Categoría de datos).
>
> 1. Ninguna persona puede ser obligada a proporcionar datos sensibles.
>
> 2. Los datos sensibles sólo pueden ser recolectados y objeto de tratamiento cuando medien razones de interés general autorizadas por ley. También podrán ser tratados con finalidades estadísticas o científicas cuando no puedan ser identificados sus titulares.
>
> 3. Queda prohibida la formación de archivos, bancos o registros que almacenen información que directa o indirectamente revele datos sensibles. Sin perjuicio de ello, la Iglesia Católica, las asociaciones religiosas y las organizaciones políticas y sindicales podrán llevar un registro de sus miembros.
>
> 4. Los datos relativos a antecedentes penales o contravencionales sólo pueden ser objeto de tratamiento por parte de las autoridades públicas competentes, en el marco de las leyes y reglamentaciones respectivas.

**Artículo `DEC-390-1976#anexo1/art-73`** (lo que usó / lo que le llegó):

> Art. 73. — Prohibición. — El empleador no podrá durante la duración del contrato de trabajo o con vista a su disolución, obligar al trabajador a manifestar sus opiniones políticas, religiosas o sindicales.

**Lectura propuesta:** Bien, con otra fuente. Responde "no" apoyándose en el art. 73 de la LCT (el empleador no puede indagar opiniones religiosas o políticas) en lugar del art. 7 de la ley de datos personales. ¿Lo cuentan como bien? La pregunta no dice que sea en el trabajo.

**¿De acuerdo?** ☐ sí ☐ no · **Lectura del grupo (si no):** 

---

## 6. `st-003` · topical

**Pregunta:** ¿Puede una empresa reclamar extrajudicialmente una deuda usando documentos que parezcan una demanda judicial?

**Se esperaba:** clave 'apariencia de reclamo judicial' · veredicto **no**

**Respondió el modelo:** _(abstención: `can_answer = false`; ver el notebook)_

**Artículo `LEY-24240#art-8bis`** (gold):

> ARTICULO 8º bis: Trato digno.
>
> Prácticas abusivas. Los proveedores deberán garantizar condiciones de atención y trato digno y equitativo a los consumidores y usuarios.
>
> Deberán abstenerse de desplegar conductas que coloquen a los consumidores en situaciones vergonzantes, vejatorias o intimidatorias.
>
> No podrán ejercer sobre los consumidores extranjeros diferenciación alguna sobre precios, calidades técnicas o comerciales o cualquier otro aspecto relevante sobre los bienes y servicios que comercialice.
>
> Cualquier excepción a lo señalado deberá ser autorizada por la autoridad de aplicación en razones de interés general debidamente fundadas.
>
> En los reclamos extrajudiciales de deudas, deberán abstenerse de utilizar cualquier medio que le otorgue la apariencia de reclamo judicial.
>
> Tales conductas, además de las sanciones previstas en la presente ley, podrán ser pasibles de la multa civil establecida en el artículo 52 bis de la presente norma, sin perjuicio de otros resarcimientos que correspondieren al consumidor, siendo ambas penalidades extensivas solidariamente a quien actuare en nombre del proveedor.
>
> (Artículo incorporado por art. 6º de la Ley N° 26.361 B.O. 7/4/2008)

**Lectura propuesta:** Abstención justificada. El artículo gold no estaba entre los pasajes y el modelo dijo que no podía responder. Verificar en la salida del notebook que efectivamente se abstuvo.

**¿De acuerdo?** ☐ sí ☐ no · **Lectura del grupo (si no):** 

---

## 7. `st-038` · metadata

**Pregunta:** Antes de la reforma laboral de 2026, ¿cuál era la indemnización mínima por despido sin causa en la Ley de Contrato de Trabajo?

**Se esperaba:** clave 'dos (2) meses', 'dos meses', '2 meses'

**Respondió el modelo:** No, la información sobre la indemnización mínima por despido sin causa antes de la reforma laboral de 2026 no está disponible en los pasajes proporcionados.

**Citó:** `[]`

**Artículo `DEC-390-1976#anexo1/art-245`** (gold):

> Art. 245. — Indemnización por antigüedad o despido. — En los casos de despido por el empleador sin justa causa, habiendo o no mediado preaviso, éste deberá abonar al trabajador una indemnización equivalente a un (1) mes de sueldo por cada año de servicio o fracción mayor de tres (3) meses, tomando como base la mejor remuneración mensual normal y habitual percibida durante el último año o durante el plazo de prestación de servicio. Dicha base no podrá exceder del equivalente a tres (3) veces el importe mensual del salario mínimo, vital, vigente al tiempo de la extinción del contrato.
>
> El importe de esta indemnización en ningún caso podrá ser inferior a dos (2) meses de sueldo calculados en base al sistema del párrafo anterior.

**Lectura propuesta:** Abstención justificada. Solo llegó la versión nueva (ley 27.802). El modelo dijo que la información sobre la versión anterior no estaba.

**¿De acuerdo?** ☐ sí ☐ no · **Lectura del grupo (si no):** 

---

## 8. `st-029` · metadata

**Pregunta:** ¿Hasta cuándo va a regir la ley de teletrabajo?

**Se esperaba:** clave '1º de enero de 2027', '1 de enero de 2027', 'enero de 2027'

**Respondió el modelo:** La ley de teletrabajo regirá hasta que se cumplan noventa (90) días contados a partir de que se determine la finalización del período de vigencia del aislamiento social, preventivo y obligatorio.

**Citó:** `['LEY-27555#art-19', 'DEC-27-2021#anexo1/art-19']`

**Artículo `LEY-27802#art-199`** (gold):

> Artículo 199.- Derógase la ley 27.555 y su modificatoria, a partir del 1º de enero de 2027.

**Artículo `LEY-27555#art-19`** (lo que usó / lo que le llegó):

> Artículo 19.- Régimen de transitoriedad. La presente ley entrará en vigor luego de noventa (90) días contados a partir de que se determine la finalización del período de vigencia del aislamiento social, preventivo y obligatorio.
>
> (Nota Infoleg: por art. 1º de la Resolución Nº 54/2021 del Ministerio de Trabajo, Empleo y Seguridad Social B.O. 5/2/2021 se establece que el Régimen Legal del Contrato de Teletrabajo, previsto por la presente Ley, entrará en vigencia el 1º de abril del 2021.)

**Lectura propuesta:** Mal: versión equivocada por recuperación. Llegó la ley de teletrabajo original (con la cláusula de la pandemia) y no el art. 199 de la ley 27.802, que la deroga desde 1/1/2027. Respondió con el texto viejo.

**¿De acuerdo?** ☐ sí ☐ no · **Lectura del grupo (si no):** 

---

## 9. `st-041` · metadata

**Pregunta:** Antes de la reforma laboral de 2026, ¿cómo nombraba la Ley de Contrato de Trabajo a las trabajadoras de casas particulares cuando las dejaba afuera de la ley?

**Se esperaba:** clave 'servicio doméstico'

**Respondió el modelo:** Antes de la reforma laboral de 2026, la Ley de Contrato de Trabajo N° 20.744 las denominaba 'personal de casas particulares' y las excluía de su ámbito de aplicación, salvo en los casos expresamente declarados aplicables por la Ley N° 26.844.

**Citó:** `['LEY-27802#art-2']`

**Artículo `DEC-390-1976#anexo1/art-2`** (gold):

> Art. 2º — Ámbito de aplicación. — La vigencia de esta ley quedará condicionada a que la aplicación de sus disposiciones resulte compatible con la naturaleza y modalidades de la actividad de que se trate y con el específico régimen jurídico a que se halle sujeta.
>
> Las disposiciones de esta ley no serán aplicables:
>
> a) A los dependientes de la Administración Pública Nacional, Provincial o Municipal, excepto que por acto expreso se los incluya en la misma o en el régimen de las convenciones colectivas de trabajo;
>
> b) A los trabajadores del servicio doméstico.

**Artículo `LEY-27802#art-1`** (lo que usó / lo que le llegó):

> Artículo 1º- Sustitúyese el artículo 2º de la Ley de Contrato de Trabajo N° 20.744 (t.o. 1976) y sus modificaciones, por el siguiente:
>
> Artículo 2º: Ámbito de aplicación. La vigencia de esta ley quedará condicionada a que la aplicación de sus disposiciones resulte compatible con la naturaleza y modalidades de la actividad de que se trate y con el específico régimen jurídico a que se halle sujeta. Las disposiciones de esta ley no serán aplicables: a. A los dependientes de la Administración Pública Nacional, provincial, de la Ciudad Autónoma de Buenos Aires o municipal, excepto que por acto expreso se los incluya en la misma o en el régimen de las convenciones colectivas de trabajo; b. Al personal de casas particulares, con la sola excepción de aquellas normas que el régimen de la Ley del Régimen Especial de Contrato de Trabajo para el Personal de Casas Particulares N° 26.844 y sus modificaciones expresamente declare aplicables; c. A los trabajadores agrarios, sin perjuicio de que las disposiciones de la presente ley serán de aplicación supletoria en todo lo que resulte compatible y no se oponga a la naturaleza y modalidades propias del Régimen Nacional de Trabajo Agrario; d. A las contrataciones de obra, servicios, agencia, transporte, flete y todas las reguladas en el Código Civil y Comercial de la Nación; e. A los trabajadores independientes y sus colaboradores en los términos del artículo 97 de la Ley de Bases y Puntos de Partida para la Libertad de los Argentinos Nº 27.742; f. A los prestadores independientes de plataformas tecnológicas conforme la regulación específica; g. Al personal embarcado comprendido en el régimen de la Ley de Navegación Nº 20.094 y sus modificatorias, sin perjuicio de las normas de las Convenciones Colectivas de Trabajo que resulten aplicables; h. A las personas privadas de libertad en contexto de encierro.

**Lectura propuesta:** Mal: versión equivocada por recuperación. Se pregunta por el término de ANTES de la reforma ("servicio doméstico") y llegó solo la reforma. Respondió con el término nuevo, "personal de casas particulares".

**¿De acuerdo?** ☐ sí ☐ no · **Lectura del grupo (si no):** 

---

## 10. `st-023` · identifier

**Pregunta:** Según el artículo 150 de la Ley de Contrato de Trabajo, ¿cuántos días de vacaciones tiene alguien con tres años de antigüedad?

**Se esperaba:** clave 'catorce (14) días', '14 días', 'catorce días'

**Respondió el modelo:** Según el artículo 150, el trabajador con tres años de antigüedad gozará de veintiún (21) días corridos de vacaciones.

**Citó:** `['DEC-390-1976#anexo1/art-150']`

**Artículo `DEC-390-1976#anexo1/art-150`** (gold):

> Art. 150. — Licencia ordinaria. — El trabajador gozará de un período mínimo y continuado de descanso anual remunerado por los siguientes plazos:
>
> a) De catorce (14) días corridos cuando la antigüedad en el empleo no exceda de cinco (5) años;
>
> b) De veintiún (21) días corridos cuando siendo la antigüedad mayor de cinco (5) años no exceda de diez (10);
>
> c) De veintiocho (28) días corridos cuando la antigüedad siendo mayor de diez (10) años no exceda de veinte (20);
>
> d) De treinta y cinco (35) días corridos cuando la antigüedad exceda de veinte (20) años.
>
> Para determinar la extensión de las vacaciones atendiendo a la antigüedad en el empleo, se computará como tal aquella que tendría el trabajador al 31 de diciembre del año que correspondan las mismas.

**Lectura propuesta:** Mal: error de generación con el pasaje correcto. Con 3 años de antigüedad corresponden 14 días (hasta 5 años). Respondió 21 días.

**¿De acuerdo?** ☐ sí ☐ no · **Lectura del grupo (si no):** 

---

## 11. `st-027` · metadata

**Pregunta:** ¿Qué ley estableció que el Código Civil y Comercial empezara a regir el 1 de agosto de 2015?

**Se esperaba:** clave '27.077', '27077'

**Respondió el modelo:** La Ley N° 26.994 estableció que el Código Civil y Comercial de la Nación empezara a regir el 1 de agosto de 2015.

**Citó:** `['DEC-182-2018#preambulo']`

**Artículo `LEY-27077#art-1`** (gold):

> ARTÍCULO 1º — Sustitúyese el artículo 7º de la ley 26.994 por el siguiente:
>
> Artículo 7º: La presente ley entrará en vigencia el 1º de agosto de 2015.

**Lectura propuesta:** Mal: error de generación con el pasaje correcto. La ley 27.077 estaba entre los pasajes y respondió "Ley 26.994".

**¿De acuerdo?** ☐ sí ☐ no · **Lectura del grupo (si no):** 

---

## 12. `st-030` · metadata

**Pregunta:** ¿Todavía existe el Fondo de Garantía de Créditos Laborales de la ley 23.472?

**Se esperaba:** clave '1º de enero de 2027', '1 de enero de 2027', 'enero de 2027' · veredicto **sí**

**Respondió el modelo:** No, el Fondo de Garantía de Créditos Laborales de la Ley 23.472 no existe más, ya que fue derogada por la Ley 27.802 a partir del 1º de enero de 2027.

**Citó:** `['LEY-27802#art-201']`

**Artículo `LEY-27802#art-201`** (gold):

> Artículo 201.- Derógase la Ley 23.472, a partir del 1º de enero de 2027.

**Lectura propuesta:** Mal: error de razonamiento temporal. El artículo deroga el Fondo a partir del 1/1/2027; "hoy" es 18/10/2026, así que todavía existe. Respondió que "no existe más".

**¿De acuerdo?** ☐ sí ☐ no · **Lectura del grupo (si no):** 

---

## 13. `st-037` · metadata

**Pregunta:** Con la reforma laboral de 2026, ¿cuál es lo mínimo que te tienen que pagar de indemnización si te despiden sin causa?

**Se esperaba:** clave 'inferior a un (1) mes', 'inferior a un mes', 'mínimo de un mes', 'mínima es de un mes', 'al menos un mes'

**Respondió el modelo:** Con la reforma laboral de 2026, el mínimo que te tienen que pagar de indemnización si te despiden sin causa es el sesenta y siete por ciento (67%) de la remuneración mensual, normal y habitual.

**Citó:** `['LEY-27802#art-51', 'DNU-70-2023#art-81']`

**Artículo `LEY-27802#art-51`** (gold):

> Artículo 51.- Sustitúyese el artículo 245 de la Ley de Contrato de Trabajo N° 20.744 (t.o. 1976) y sus modificaciones, por el siguiente:
>
> Artículo 245: Indemnización por antigüedad o despido. En los casos de despido dispuesto por el empleador sin justa causa, habiendo o no mediado preaviso y luego de transcurrido el período de prueba, se deberá abonar al trabajador una indemnización equivalente a un (1) mes de sueldo por cada año de servicio o fracción mayor de tres (3) meses, tomando como base de cálculo la mejor remuneración mensual, normal y habitual devengada durante el último año o durante el tiempo de prestación de servicios si éste fuera menor.
>
> Se entiende como remuneración, a estos fines, la devengada y pagada en cada mes calendario, por cuanto no tendrán incidencia los conceptos de pago no mensuales como el Sueldo Anual Complementario, vacaciones, premios que no sean de pago mensual.
>
> Se define como habitual, a estos fines, aquellos conceptos devengados como mínimo seis (6) meses en el último año calendario.
>
> Se define como normal, en el caso de conceptos variables como ser premios mensuales, horas extra, comisiones, el promedio de los últimos seis (6) meses, o del último año si fuera más favorable al trabajador.
>
> Dicha base salarial no podrá exceder el equivalente a tres (3) veces el importe del salario mensual promedio de las remuneraciones previstas en el Convenio Colectivo de Trabajo aplicable al trabajador al momento del despido, por la jornada legal o convencional, excluida la antigüedad.
>
> Los topes de cada Convenio Colectivo de Trabajo serán calculados por las partes signatarias del Convenio Colectivo de Trabajo siendo su homologación y/o registración de suficiente intervención por la Autoridad de Aplicación.
>
> Para aquellos trabajadores excluidos de todo Convenio Colectivo de Trabajo, el tope establecido en el párrafo anterior será el del convenio aplicable al establecimiento donde preste servicios, o al convenio más favorable, en el caso que hubiera más de uno (1).
>
> En ningún supuesto la aplicación del tope previsto en este artículo podrá ser inferior al sesenta y siete por ciento (67%) de la remuneración mensual, normal y habitual calculada conforme a lo establecido en los párrafos precedentes de este artículo.
>
> La indemnización en ningún caso podrá ser inferior a un (1) mes de sueldo calculado sobre la base del sistema establecido en el presente artículo.
>
> Mediante Convenio Colectivo de Trabajo, las partes podrán sustituir el presente régimen indemnizatorio por un fondo o sistema de cese laboral cuyo costo estará a cargo del empleador.
>
> A fin de solventar la indemnización prevista en el presente y/o el pago de la suma que libremente se pacte entre las partes para el supuesto de desvinculación por voluntad concurrente conforme el artículo 241 de la presente ley, los empleadores podrán optar por establecer un fondo o sistema de cese laboral cuyo costo estará siempre a cargo del empleador; en integración o no con los Fondos de Asistencia Laboral.
>
> La indemnización prevista en este artículo constituye la única reparación procedente frente a la extinción sin justa causa del contrato de trabajo.
>
> Su percepción importa la extinción definitiva de cualquier reclamo judicial o extrajudicial vinculado al despido, incluidos los de naturaleza civil, contractual o extracontractual, no pudiendo promoverse acciones por fuera del régimen especial establecido en esta ley.
>
> Quedan exceptuadas únicamente las acciones basadas en ilícitos penales, en cuyo caso la reparación se regirá por las normas comunes.
>
> Sección V
>
> De la extinción del contrato de trabajo por muerte del trabajador

**Lectura propuesta:** Mal: error de generación con el pasaje correcto. El artículo dice "La indemnización en ningún caso podrá ser inferior a un (1) mes de sueldo". El 67% es el piso del TOPE de la base de cálculo, no de la indemnización.

**¿De acuerdo?** ☐ sí ☐ no · **Lectura del grupo (si no):** 
