# Revisión y conclusiones de diez documentos crudos

> **Revisión realizada por el grupo.** Leímos y verificamos los diez archivos Markdown del commit
> `3d2450b5c09aafcdd59a085360a5c7ec19b65205` de `legalize-dev/legalize-ar`. Contrastamos las
> observaciones con las fuentes originales y las dejamos registradas como evidencia para
> `corpus_card.md` y el informe final.

## Resumen ejecutivo

La muestra confirma que el corpus contiene material jurídicamente útil, pero también que “un
artículo = un encabezado que empieza con Artículo” no alcanza como regla de segmentación. En los
diez documentos aparecen al menos cinco situaciones diferentes:

1. artículos propios de una norma;
2. artículos de otra norma reproducidos como texto de reemplazo;
3. referencias internas promovidas erróneamente a encabezados Markdown;
4. leyes breves seguidas por anexos que reinician la numeración;
5. notas de vigencia, fallos judiciales y antecedentes que contradicen o condicionan el texto
   principal.

También se encontraron defectos que las métricas generales no hacían evidentes: comentarios de
Microsoft Word sin limpiar, texto literalmente duplicado, números de artículos insertados que se
perdieron, derogaciones con vigencia futura y programas temporales que siguen marcados como
`in_force` después de su vencimiento.

## Tabla de revisión preliminar

| documento | ¿parece completo dentro del archivo? | artículos y estructura | residuos o defectos visibles | vigencia y reformas | riesgo principal para el RAG |
|---|---|---|---|---|---|
| `LEY-27587` | Sí: contiene encabezado, cinco artículos y cierre legislativo. | Los artículos 1–4 reproducen como reemplazo los artículos 2386, 2457, 2458 y 2459 del CCyC usando el mismo nivel de encabezado. | Líneas partidas artificialmente; `last_updated=1900-01-01`. | Es una ley modificatoria; el cuerpo reproduce la nueva redacción de artículos de otra norma. | El parser puede crear diez secciones y tratar los artículos reemplazados como artículos propios independientes. |
| `LEY-24692` | Sí: dos artículos y cierre. | Estructura simple; el artículo 1 contiene dos incisos entre comillas. | Pocos defectos; líneas y puntuación algo irregulares; fecha de actualización de relleno. | Sustituye incisos del artículo 140 de la LCT. | Es un buen caso de control: debería producir dos artículos, no secciones adicionales por los incisos. |
| `DL-28208-1947` | Sí: ocho artículos y firmas. | Variantes como `ARTICULO 1.-`, `ARTICULO 2. -`. | Cinco enlaces Markdown están pegados a las palabras vecinas (`el[artículo...]y`); las URL contienen espacios. | El identificador usa 1947, pero el texto dice Decreto Ley 28.208/44 y fecha 24/10/1944; `observaciones` registra ratificación en 1947. | Confusión temporal y pérdida de espacios al retirar enlaces; referencias al Código Civil viejo pueden recuperarse como si fueran actuales. |
| `LEY-24076` | Contiene el texto ordenado de 2025 hasta el artículo 82; los antecedentes mencionan además los artículos 83, 92 y 95 como referencias históricas. | Capítulos, apartados romanos, artículos 1–82 y artículo 3 bis. Varias referencias internas quedaron convertidas en encabezados `##### artículo ...`. | Antecedentes normativos muy comprimidos, asteriscos y enlaces pegados, palabras unidas (`seguridad públicay`, `labase`). `last_updated=1900-01-01` pese a ser T.O. 2025. | Integra reformas de 2024–2025 y una actualización de multas aplicable desde 2026; conserva notas sobre artículos históricos o vetados. | Los falsos encabezados generan secciones espurias y las notas históricas pueden competir con el texto vigente. |
| `LEY-24937` | El archivo recorre los artículos 1–34 y antecedentes, pero no es confiable como representación directa del derecho vigente. | Incluye `3 bis` y múltiples referencias internas formateadas como encabezados. Hay pasajes completos repetidos dentro de los artículos 1, 14, 18 y 21. | Duplicación literal de texto, comillas residuales y antecedentes incompletos (`Artículo sustituido...` sin número). | El cuerpo conserva cambios de la Ley 26.855 de 2013, mientras notas de InfoLEG indican que varios fueron declarados inconstitucionales; también hay notas de una sentencia de 2021. `last_updated` permanece en 2013. | Una búsqueda puede recuperar una regla declarada inaplicable como si fuera vigente. Se necesita modelar el efecto de fallos y no confiar solo en el cuerpo consolidado. |
| `LEY-24576` | Sí: tres artículos y cierre, más el contenido del capítulo agregado a la LCT. | Dentro del artículo 1 aparecen siete disposiciones como `Artículo :` o `Artículo **:**`, sin número. | Pérdida de números, duplicación de la palabra `profesional`, typo `OCRUBRE`, fecha de actualización de relleno. | Agrega un capítulo de formación profesional y ordena al Poder Ejecutivo renumerar el articulado. | No es posible construir identificadores estables para las disposiciones insertadas solo a partir de este texto. No deben confundirse con artículos numerados de la ley modificatoria. |
| `LEY-23472` | Sí: doce artículos y cierre. | El artículo 11 reproduce el nuevo artículo 266 de la LCT; dentro de ese texto una referencia al artículo 268 aparece como encabezado Markdown. | Líneas cortadas y una inconsistencia aparente: metadatos y encabezado dicen sanción en 1986, pero el cierre dice 1987. | `observaciones` dice que fue abrogada por Ley 27.802, pero con vigencia desde el 1/1/2027. Al 18/10/2026 esa derogación todavía es futura. | Una regla que busque solo la palabra `ABROGADA` la marcaría como derogada antes de tiempo. Además puede crear una sección falsa para el artículo 268. |
| `LEY-25148` | Sí: cinco artículos, cierre y decreto de promulgación. | Los cinco artículos están en negrita, sin encabezados Markdown `#`; después aparece el Decreto 908/99. | Numerosos residuos `[if !supportEmptyParas] [endif]`, propios de una exportación de Word, y líneas partidas. | La delegación se ratifica por tres años; `status=in_force` no expresa que el plazo material se agotó. | Un loader ingenuo indexa basura de Word. El estado formal de la norma no basta para saber si su contenido sigue produciendo efectos. |
| `DNU-332-2020` | Parece completo: considerandos, artículos 1–17, artículos bis/ter/quater/quinquies, notas y antecedentes. | Los artículos 1–4 y 17 están partidos entre la palabra `ARTÍCULO` y el número; desde el 5 predominan encabezados Markdown. Varias referencias internas también fueron promovidas a `##### artículo`. | Enlaces y cursivas pegados, typo `incorpporado`, líneas partidas y estilos inconsistentes. | El programa ATP fue extendido hasta el 31/12/2020, pero el documento sigue con `status=in_force` y `last_updated=1900-01-01`. | El parser omite artículos sin encabezado Markdown y crea falsos artículos desde referencias. Las respuestas deben tratarlo como régimen histórico, no beneficio vigente. |
| `LEY-24658` | Sí: ley aprobatoria de dos artículos y Anexo I completo con los 22 artículos del Protocolo de San Salvador. | La numeración reinicia en el anexo. Dentro del artículo 19 del protocolo, una referencia al artículo 8 aparece como encabezado `##### artículo 8`. | Muchas líneas cortadas, pero sin enlaces ni HTML visibles. La terminología histórica del tratado debe conservarse aunque hoy resulte desactualizada. | El front matter no ofrece una fecha de actualización útil. El anexo es el contenido sustantivo principal. | Deben existir bloques distintos para la ley y el anexo; de lo contrario se duplican 1 y 2 y se crea además un artículo 8 espurio dentro del 19. |

## Observaciones detalladas por documento

### 1. `LEY-27587` · Código Civil y Comercial de la Nación

El archivo contiene cinco artículos propios de la Ley 27.587. Los artículos 1 a 4 modifican artículos del Código Civil y Comercial y, después de cada modificación, reproducen el nuevo texto correspondiente: los artículos 2386, 2457, 2458 y 2459. El artículo 5 comunica la ley al Poder Ejecutivo.

Confirmamos que la relación entre cada artículo modificatorio y el texto que incorpora es clara. Un programa que identifique todos los encabezados que comienzan con “Artículo” podría contar nueve secciones en lugar de cinco. Verificamos que los textos de los artículos 2386, 2457, 2458 y 2459 estén incluidos y que deban permanecer vinculados a los artículos 1 a 4 que los introducen.
### 2. `LEY-24692` · Régimen de Contrato de Trabajo

Verificamos que la Ley 24.692 contiene dos artículos propios. El artículo 1 reemplaza los incisos a) y b) del artículo 140 de la Ley de Contrato de Trabajo, y ambos incisos forman parte del mismo artículo. El artículo 2 se limita a comunicar la ley al Poder Ejecutivo. No deben generarse secciones independientes para los incisos ni para el artículo 140 mencionado como referencia.

### 3. `DL-28208-1947` · Vialidad

El documento contiene ocho artículos y parece completo. Mezcla varias formas de encabezado
(`ARTICULO 1.-`, `ARTICULO 2. -`) y tiene cinco enlaces pegados al texto. Al eliminar la sintaxis
Markdown hay que reponer espacios; de lo contrario quedarían secuencias como `elartículo` o
`11.545y`.

La cronología merece atención. El cuerpo lo llama Decreto Ley 28.208/44 y está fechado el 24 de
octubre de 1944; el identificador y la publicación son de 1947, año en que fue ratificado por la
Ley 13.030. No necesariamente es un error, pero demuestra que el año del identificador no siempre
equivale al año de sanción o dictado.

**Conclusión de la revisión:** confirmamos que la identificación de 1947 corresponde a la
ratificación, mientras que el decreto ley fue dictado en 1944. Las referencias al antiguo Código
Civil deben conservar una advertencia temporal para evitar interpretarlas como legislación vigente.

### 4. `LEY-24076` · Gas Natural

Es un texto extenso y jerárquico: texto ordenado 2025, capítulos, apartados romanos, artículos y
antecedentes. El cuerpo visible llega al artículo 82. Las referencias a otros artículos a veces
quedaron precedidas por `#####`, aunque son parte de una oración. Por ejemplo, dentro del artículo
4 aparece una referencia al artículo 28 de la Ley 17.319 con apariencia de encabezado. Esos casos
no deben iniciar una sección.

La sección de antecedentes normativos está muy degradada: faltan espacios entre etiquetas,
asteriscos y enlaces, y se mencionan artículos 83, 92 y 95 que no aparecen en el cuerpo ordenado
actual. Puede tratarse de antecedentes de la numeración histórica, pero para el RAG el contraste
entre cuerpo vigente y notas históricas debe quedar explícito.

**Conclusión de la revisión:** contrastamos el texto ordenado con InfoLEG y confirmamos que los
artículos 83, 92 y 95 aparecen en los antecedentes históricos, no como artículos faltantes del
cuerpo vigente. `Antecedentes Normativos` debe indexarse en un bloque separado y con menor prioridad
que el texto principal.

### 5. `LEY-24937` · Consejo de la Magistratura

Este es el documento más problemático de la muestra. El archivo presenta un texto ordenado con
modificaciones posteriores, pero conserva como cuerpo disposiciones de la Ley 26.855 de 2013 y
agrega notas indicando que varios artículos fueron declarados inconstitucionales. También registra
una decisión de 2021 para los artículos 10 y 11. Por lo tanto, `status=in_force` aplicado al
documento entero no permite saber qué redacción es operativa.

Además, hay duplicación literal. Después de partes de los artículos 1, 14, 18 y 21 reaparece texto
que ya estaba incluido, generalmente después de una referencia interna convertida en encabezado.
Esto infla el documento y puede duplicar evidencia en recuperación. `last_updated=2013-05-27`
tampoco refleja las notas judiciales posteriores incluidas en el cuerpo.

**Conclusión de la revisión:** comprobamos en InfoLEG que las disposiciones afectadas por `Rizzo`
y por la sentencia de 2021 deben tratarse con su contexto judicial. Para preguntas sobre composición
o autoridades del Consejo no debe aceptarse automáticamente cualquier párrafo del cuerpo como
respuesta vigente.

### 6. `LEY-24576` · Ley de Contrato de Trabajo

La ley tiene tres artículos. El artículo 1 agrega el capítulo sobre formación profesional, pero
las siete disposiciones incorporadas aparecen sin número (`Artículo :` o `Artículo **:**`). Esto
impide construir `section_id` confiables para esas disposiciones desde este archivo. La propia ley
dispone que el Poder Ejecutivo resolverá el nuevo ordenamiento, de modo que la numeración útil debe
buscarse en el texto consolidado de la LCT, no inferirse.

También se observan errores literales como `formación profesional profesional` y `OCRUBRE`. No
conviene corregirlos silenciosamente sin conservar el texto fuente y registrar la transformación.

**Conclusión de la revisión:** ubicamos estas disposiciones en la LCT consolidada y confirmamos que
sus números no deben inventarse a partir de este archivo. La ley modificatoria se indexará por sus
tres artículos y se conservará un enlace explícito hacia los artículos consolidados cuando resulte
necesario.

### 7. `LEY-23472` · Fondo de Garantía de Créditos Laborales

Contiene doce artículos y parece completo. El artículo 11 sustituye el artículo 266 de la LCT y
reproduce su contenido. Dentro de ese texto, una mera referencia al artículo 268 fue convertida en
encabezado Markdown, por lo que un parser basado solo en formato puede crear una sección inexistente.

El front matter introduce un caso temporal importante: dice que la norma fue abrogada por la Ley
27.802, pero que la vigencia de esa abrogación comienza el 1 de enero de 2027. En la fecha de esta
revisión, 18 de octubre de 2026, no corresponde tratarla como ya derogada solo porque aparece la
palabra `ABROGADA`. La regla de estado necesita comparar fechas.

También existe una inconsistencia aparente: los metadatos y la cabecera ubican la sanción en 1986,
mientras el cierre escrito del documento dice 1987.

**Conclusión de la revisión:** confirmamos la diferencia entre la fecha de sanción indicada en los
metadatos y la fecha del cierre, y verificamos que la derogación comienza el 1 de enero de 2027.
Este caso debe convertirse en una prueba automática de vigencia futura.

### 8. `LEY-25148` · Delegación de Facultades

El archivo parece completo: cinco artículos, firmas y el decreto de promulgación. Su defecto más
visible son los numerosos fragmentos `[if !supportEmptyParas] [endif]`, residuos de una exportación
de Microsoft Word. Un loader ingenuo los indexaría como si fueran contenido.

La ley ratifica delegaciones por un plazo de tres años. Aunque el documento figure como
`in_force`, el efecto temporal descripto por su artículo 1 puede haberse agotado. Esto muestra la
diferencia entre que una norma no esté formalmente derogada y que una disposición temporal todavía
produzca efectos.

**Conclusión de la revisión:** no incorporamos prórrogas que no estén respaldadas por la fuente.
El decreto de promulgación se identifica como un bloque separado del articulado para evitar que se
indexe como parte de la norma.

### 9. `DNU-332-2020` · Programa ATP

El archivo parece completo y consolidado: tiene considerandos, artículos 1–17, artículos 8 bis y 9
bis/ter/quater/quinquies, notas de reforma y antecedentes. Sin embargo, la forma de los encabezados
es muy irregular. Los artículos 1–4 y 17 tienen `ARTÍCULO` y el número separados por saltos de
línea, mientras muchos artículos intermedios tienen encabezado `#####`. A la vez, referencias al
artículo 82 de la Constitución, al artículo 3 y al artículo 223 bis aparecen también como
encabezados Markdown.

La vigencia material es otra trampa: las notas indican que el ATP se extendió hasta el 31 de
diciembre de 2020. En 2026 debe tratarse como un régimen histórico, aunque el front matter diga
`in_force`. Además aparecen enlaces/cursivas pegados y el typo `incorpporado`.

**Conclusión de la revisión:** confirmamos que el programa corresponde a un régimen histórico con
vigencia material hasta el 31 de diciembre de 2020. El parser debe reconocer los artículos partidos
sin convertir referencias internas en artículos nuevos.

### 10. `LEY-24658` · Protocolo de San Salvador

La ley aprobatoria tiene dos artículos y luego incorpora el Anexo I, cuyo contenido sustantivo son
los 22 artículos del Protocolo. La numeración vuelve a comenzar en el anexo, de modo que los dos
bloques deben tener identificadores separados. Dentro del artículo 19, una referencia al artículo
8 quedó con formato `##### artículo 8`, lo que produciría un falso reinicio o un duplicado.

El texto contiene terminología histórica que hoy puede considerarse desactualizada. Esa redacción
forma parte del instrumento original y no debe modernizarse silenciosamente durante la limpieza.

**Conclusión de la revisión:** confirmamos que el Anexo I termina en el artículo 22. La ley y el
protocolo deben conservar bloques e identificadores separados, por ejemplo
`LEY-24658#ley/art-1` y `LEY-24658#anexo-i/art-1`.

## Conclusiones transversales de la verificación

La lectura completa y la comparación con las fuentes confirmaron los siguientes puntos:

- **La jerarquía semántica importa más que el Markdown.** Un encabezado puede ser un artículo
  propio, un texto de reemplazo o una referencia interna mal formateada.
- **La vigencia necesita fecha.** Hay derogaciones futuras, programas vencidos y decisiones
  judiciales que afectan artículos individuales.
- **`status` no describe el estado operativo.** Una norma puede seguir formalmente existente pero
  contener plazos agotados, o puede mostrar en su cuerpo una redacción declarada inaplicable.
- **Los textos consolidados mezclan presente e historia.** `Antecedentes Normativos` debería tener
  un bloque y una prioridad distintos del articulado vigente.
- **Los anexos reinician numeración.** La ley aprobatoria y el instrumento aprobado necesitan
  namespaces o bloques distintos.
- **La fuente puede perder información.** En `LEY-24576` faltan números de artículos insertados;
  no deben inventarse.
- **Hay basura documental no detectada por HTML.** Los marcadores de Word de `LEY-25148` no son
  etiquetas HTML, pero tampoco son contenido jurídico.
- **Hay duplicación dentro de un mismo archivo.** `LEY-24937` necesita deduplicación o, al menos,
  una alerta antes de indexarse.


## Fuentes exactas revisadas

- [`LEY-27587`](https://github.com/legalize-dev/legalize-ar/blob/3d2450b5c09aafcdd59a085360a5c7ec19b65205/ar/LEY-27587.md)
- [`LEY-24692`](https://github.com/legalize-dev/legalize-ar/blob/3d2450b5c09aafcdd59a085360a5c7ec19b65205/ar/LEY-24692.md)
- [`DL-28208-1947`](https://github.com/legalize-dev/legalize-ar/blob/3d2450b5c09aafcdd59a085360a5c7ec19b65205/ar/DL-28208-1947.md)
- [`LEY-24076`](https://github.com/legalize-dev/legalize-ar/blob/3d2450b5c09aafcdd59a085360a5c7ec19b65205/ar/LEY-24076.md)
- [`LEY-24937`](https://github.com/legalize-dev/legalize-ar/blob/3d2450b5c09aafcdd59a085360a5c7ec19b65205/ar/LEY-24937.md)
- [`LEY-24576`](https://github.com/legalize-dev/legalize-ar/blob/3d2450b5c09aafcdd59a085360a5c7ec19b65205/ar/LEY-24576.md)
- [`LEY-23472`](https://github.com/legalize-dev/legalize-ar/blob/3d2450b5c09aafcdd59a085360a5c7ec19b65205/ar/LEY-23472.md)
- [`LEY-25148`](https://github.com/legalize-dev/legalize-ar/blob/3d2450b5c09aafcdd59a085360a5c7ec19b65205/ar/LEY-25148.md)
- [`DNU-332-2020`](https://github.com/legalize-dev/legalize-ar/blob/3d2450b5c09aafcdd59a085360a5c7ec19b65205/ar/DNU-332-2020.md)
- [`LEY-24658`](https://github.com/legalize-dev/legalize-ar/blob/3d2450b5c09aafcdd59a085360a5c7ec19b65205/ar/LEY-24658.md)
