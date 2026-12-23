# Metodología

## Pregunta

De los impactos medibles sobre predios por la contaminación del río San Francisco, el Mapocho y el Maipo bajo
(relave de Los Bronces, Anglo American, desde el 25 de noviembre de 2026), este experimento cuantifica uno:
**el suelo agrícola que se riega, o podría regarse, con esa agua**. Cuántas hectáreas, cuántos predios, en qué
comunas, y qué parte está bajo riego hoy (impacto directo) frente a la que solo podría cultivarse (potencial).

No mide la contaminación ni el daño: eso es materia de la Superintendencia del Medio Ambiente y del SAG. Mide el
patrimonio agrícola expuesto, predio por predio, con fuentes públicas.

## Definiciones

**Red afectada.** Río San Francisco (desde Los Bronces), río Mapocho completo (nace de la junta San Francisco–Molina,
así que todo él está aguas abajo del derrame) y río Maipo desde su junta con el Mapocho hasta el mar. Más los canales
cuya **fuente hídrica declarada** en el catastro de canales de la CNR (campo `NOMFUENHID`) es «Río Mapocho», «Río San
Francisco» o «Río Maipo 3.ª sección» (El Monte → San Antonio). Los canales del Maipo 1.ª y 2.ª sección (San Carlos,
Eyzaguirre, El Carmen, Colina, Buin, Paine…) toman agua aguas arriba de la junta con el Mapocho: agua limpia, quedan
fuera. Los canales de OpenStreetMap sin atributo de fuente entran solo si nacen (primer vértice a ≤ 150 m) en la red
afectada.

Las dos primeras versiones inferían la bocatoma por cercanía geométrica y arrastraban canales limpios (San Carlos,
Lo Espejo, El Carmen). Se descartaron: la fuente declarada por la CNR es el criterio.

**Predio agrícola.** Rol del catastro SII 2026S2 con destino `A` (agrícola) o `B` (agrícola por asimilación) y
polígono, dentro de la caja Lo Barnechea – San Antonio (−71,75 / −70,35 lon; −34,05 / −33,15 lat).

**Exposición.** Distancia mínima del polígono a la red afectada, en bandas: ≤ 100 m (ribera), 100–250, 250–500,
500–1.000 m. Más de 1.000 m no se cuenta como expuesto. Esto no significa que el predio no se riegue con esa agua:
significa que no podemos afirmarlo con la red que tenemos.

**Hectáreas.** Área del polígono en UTM 19S. La superficie de terreno de la ficha SII (`dc_sup_terreno`) es nula en
el 100 % de los predios agrícolas, así que no sirve.

**Directo / potencial / sin potencial.** La ficha SII de un predio agrícola trae líneas de **clase de capacidad de
uso del suelo**, el mismo sistema I–VIII de CIREN, con la marca `R` cuando el suelo está bajo riego:

| Clase SII | Lectura | Categoría |
|---|---|---|
| 1R, 2R, 3R, 4R | suelo bajo riego: cultivo o pradera regada hoy | **directo** |
| 1, 2, 3, 4 | secano arable: podría cultivarse con riego | **potencial** |
| 5, 6, 7, 8 | secano no arable: praderas naturales, cerro, cordillera | **sin potencial** |

Un predio es «directo» si tiene cualquier superficie bajo riego; «potencial» si no tiene riego pero sí secano arable;
«sin potencial» si solo tiene secano no arable. La superficie de cada línea viene en centésimas de hectárea
(calibrado contra el polígono: cociente mediano 98,7). La `R` dice que hay riego; no dice qué cultivo ni de qué canal.

**Precordillera.** Lo Barnechea, Las Condes, Peñalolén, La Reina y Vitacura: predios «agrícolas» de cordillera por
donde pasa el río, casi todos clase 6–8. Se reportan aparte del valle, no se descartan.

## Fuentes

| Fuente | Qué aporta | Dónde |
|---|---|---|
| SII, catastro de bienes raíces 2026S2 (vigencia 1-7-2026) | roles, destino, polígono predial, líneas de clase de suelo | Detalle catastral y rol de cobro (SISMUN) y cartografía del SII; en catastral.cl procesado como base nacional |
| CNR, catastro de canales (IDE MINAGRI 2019, 2020) | trazado de canales, fuente hídrica declarada, organización de usuarios | esri.ciren.cl, servicio `INFRAESTRUCTURA_RIEGO` |
| CNR/CIREN, bocatomas | punto de captación, canal, tipo | mismo servicio |
| CIREN, suelos agrológicos (RM 2024, Valparaíso 2025) | clase de capacidad de uso I–VIII por polígono | servicio `SUELOS_AGROLOGICOS` |
| CIREN, uso de la tierra (RM 2021, Valparaíso 2020) | uso actual y especies por polígono | servicio `USO_DE_LA_TIERRA_CIREN_2` |
| DGA, derechos de aprovechamiento (corte 12-11-2026) | caudal, uso, punto de captación, fuente | dga.mop.gob.cl, planillas por región |
| OpenStreetMap / Overture (2026-10) | cauces de ríos y canales sin atributo | — |

## Pasos (scripts en `code/`, en orden)

1. `consulta.py` — red afectada v3, predios agrícolas, distancia y bandas, totales por comuna. Salidas
   `resultado.json`, `predios_expuestos.csv`, `red_afectada`, `canales_afectados`.
2. `clasif_suelo.py` — cruza los predios expuestos con las líneas de clase de suelo del SII: directo / potencial /
   sin potencial, por comuna y banda. Salidas `suelo_resumen.json`, `predios_expuestos_suelo.csv`.
3. `dga_derechos.py` — planillas DGA RM y Valparaíso → coordenadas (datum y huso por fila), clase de fuente
   (Mapocho, San Francisco, Maipo bajo), cruce con la red y con los predios. Salidas `dga_resumen.json`,
   `dga_derechos_afectados.csv` (sin titulares).
4. `baja_ideminagri.py`, `baja_uso_tierra.py` — descarga por páginas de las capas IDE MINAGRI recortadas a la caja.
5. `cruce_ideminagri.py` — capacidad de uso CIREN sobre los predios, contraste con el SII, bocatomas sobre la red,
   organizaciones de usuarios. Salida `ideminagri_resumen.json`.
6. `cruce_uso_tierra.py` — uso actual de la tierra (CIREN) sobre los predios: cultivo real por predio.
   Salidas `uso_tierra_resumen.json`, `predios_expuestos_uso_tierra.csv`.
7. `build_viz_data.py` — GeoJSON simplificado (5 m) de predios con todas las variables, red, bocatomas y totales
   para la página.

## Resultados

Uso actual de la tierra (CIREN) sobre los predios expuestos del valle: 56.515 ha de terreno agrícola en 7.874 predios
(frutal 21,7 mil ha, hortalizas 10,3 mil, cultivo anual 9,4 mil, pradera artificial 5,5 mil, barbecho 2,6 mil, viñas
1,9 mil); el resto es pradera y matorral (41,8 mil ha), bosque nativo (39,7 mil) y áreas artificiales (4,4 mil).

Ver `README.md` (cifras principales) y los JSON de `data/`. Por comuna, el suelo bajo riego expuesto se concentra en
Melipilla (24 mil ha), María Pinto (5,5 mil), El Monte (5,1 mil), Curacaví (4,6 mil) y Talagante (4,1 mil).

Las bocatomas de la CNR confirman por dónde entra el agua: en el Mapocho bajo, los canales Puangue, Lo Chacón,
Lo Errázuriz, Huidobro y Picano (Melipilla, Curacaví, María Pinto) y los embalses Leyda, Loleo, San Juan y Correa
(San Antonio y Santo Domingo, que se llenan con agua del Mapocho: ese secano costero es impacto directo aunque esté
a 60 km del derrame). En el San Francisco: San Carlos, Las Perdices, San Diego (Lo Barnechea).

## Salvedades

- Exposición no es riego comprobado: un predio a 200 m de un canal puede regarse con pozo o con otro canal.
- La fuente hídrica de la CNR es declarada por canal (catastro 2019); los canales OSM entran solo por geometría.
- La clase `R` del SII la asigna la tasación agrícola; dice que hay riego, no de qué fuente.
- CIREN y SII coinciden en el agregado (63 vs 64,5 mil ha cultivables) pero no predio a predio: el 16 % de los
  predios que el SII marca solo riego cae en suelo que CIREN clasifica no arable (frutales en ladera o unidades
  cartográficas más gruesas que el predio). Para «directo» manda el SII.
- Los derechos de agua de la DGA no acreditan titularidad vigente (advertencia de la propia DGA) y una parte
  importante viene sin coordenadas.
- En algunos predios la suma de las líneas de suelo del SII supera (o no alcanza) el área del polígono: la tasación
  agrícola puede describir una unidad distinta de la que hoy tiene el rol (subdivisiones no actualizadas). Las
  hectáreas por clase se publican tal como las registra el SII; la superficie del predio es la del polígono.
- Las cifras de avalúo son las del SII 2026S2; cambios posteriores al corte no se reflejan.
- Las longitudes de la red (229 km de río, 1.237 km de canales) se miden en UTM 19S. Una versión anterior de la
  página mostraba 201 / 1.086 km por un error de medición esferoidal (orden de ejes en DuckDB); corregido el 22-12-2026.
- El KPI «impacto potencial» cuenta solo los predios de categoría potencial (secano arable sin riego): 753 predios y
  8.102 ha. Los predios directos también tienen secano arable (5.511 ha más), pero ya están contados como directos.
- `data/suelo_resumen.json` (paso 2) cuenta 9.022 predios con riego en el valle; la página y el README cuentan 9.056.
  La diferencia son 34 predios que el paso 2 trata como precordillera por su comuna y la visualización no (el corte de
  comunas de `build_viz_data.py` es el vigente: Lo Barnechea, Las Condes, Peñalolén, La Reina y Vitacura).
- La SMA llama «estero San Francisco» al cauce que OpenStreetMap y este mapa nombran «río San Francisco»; es el mismo.


### Cabecera del San Francisco y trayecto del relave (solo en la visualización)
La red afectada v3 usada para medir la exposición parte en el río San Francisco a la altura de −33,23° S. Para que el mapa
muestre de dónde viene el relave, la visualización agrega dos trazos que **no** entran en los KPI: el tramo de cabecera
del San Francisco según Overture/OSM (5,4 km, `tramo: cabecera` en `red_afectada.geojson`) y una línea roja
`clase: vertido` desde la mina Los Bronces hasta ese cauce, que es un trayecto simulado y no la geometría real de la
descarga. La posición de la mina es la del rajo, aproximada a tres decimales.
