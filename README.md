# El suelo agrícola que riega el Mapocho, predio por predio

Visualización 3D, datos y método del experimento publicado en **https://exp.catastral.cl/derrame**
(proyecto del [espacio abierto de catastral.cl](https://github.com/catastral-cl/espacio-abierto)):
cuánto suelo agrícola de la Región Metropolitana y de San Antonio queda junto a los ríos y canales que llevan
el agua del derrame de Los Bronces (Anglo American, desde el 25 de noviembre de 2026), y cuánto de ese suelo
está hoy bajo riego (impacto directo) o podría cultivarse (impacto potencial).

| Carpeta | Contenido |
|---|---|
| `METODOLOGIA.md` | Definiciones, fuentes, pasos y salvedades. Léelo antes de citar una cifra |
| `viz/` | La página (`derrame.html`, deck.gl + MapLibre, sin backend) y sus datos (`derrame-data/`: GeoJSON de predios, red afectada, bocatomas y totales) |
| `data/` | Tablas de resultado: predios expuestos con su clase de suelo SII y su uso de la tierra, derechos de agua DGA afectados, resúmenes en JSON |
| `docs/` | Video del recorrido con narración y música (`final/`: 16:9 para LinkedIn y reel 9:16 para Instagram, más `guion_narracion.txt`) y el texto del post. Los mp4 no van al repo; se regeneran con `code/video/` (README ahí) |
| `code/` | Los scripts que producen todo lo anterior, en el orden en que se corren (ver `METODOLOGIA.md` § Reproducir) |

## Cifras principales (valle, sin la precordillera)

Por clase de suelo del SII (un predio suma en cada clase que tiene):

| Clase de suelo SII | Predios | Hectáreas |
|---|---|---|
| Bajo riego (1R–4R) | 9.056 | 51.608 |
| Secano arable (1–4) | 1.182 | 12.911 |
| Secano no arable (5–8) | 2.204 | 84.415 |

Por categoría de impacto (excluyentes, las de la página):

| Categoría | Regla | Predios | Hectáreas de la clase que la define |
|---|---|---|---|
| Directo | tiene suelo bajo riego | 9.056 | 51.608 bajo riego |
| Potencial | solo secano arable, sin riego | 740 | 7.818 secano arable |
| Sin potencial | solo secano no arable | 1.084 | 34.736 secano no arable |

Predios agrícolas a ≤ 1 km de la red afectada: 10.887 en el valle, 185 mil ha en total con la precordillera (7 sin líneas de suelo).
Ambas tablas salen de `viz/derrame-data/predios.geojson`, el mismo archivo que lee la página.
Tres fuentes independientes coinciden en el orden de magnitud del suelo cultivado o cultivable expuesto: SII 64,5 mil ha
(riego + secano arable), CIREN capacidad de uso 63,1 mil ha (clases I–IV), CIREN uso de la tierra 56,5 mil ha de terreno
agrícola, de las cuales:

| Uso actual (CIREN 2020/2021) | Hectáreas |
|---|---|
| Frutales (paltos, nogales, cítricos, cerezos, almendros) | 21.699 |
| Hortalizas | 10.296 |
| Cultivos anuales (maíz, papa) | 9.428 |
| Praderas artificiales (alfalfa) | 5.476 |
| Barbecho | 2.634 |
| Viñas y parronales | 1.927 |

## KPI de impacto (como los muestra la página: toda la caja, precordillera incluida)

| Indicador | Valor |
|---|---|
| Predios agrícolas expuestos (≤ 1 km) | 10.964 en 23 comunas (185.222 ha; 39 mil ha son cerro de la precordillera) |
| Superficie bajo riego hoy (impacto directo) | 51.713 ha en 9.069 predios |
| Solo secano arable, sin riego (impacto potencial) | 8.102 ha en 753 predios |
| Avalúo fiscal SII de los predios expuestos | 1,68 billones de pesos |
| Frutales y viñas / hortalizas y cultivos anuales (CIREN) | 23.926 ha / 21.499 ha |
| Río afectado / canales que toman de él | 229 km / 1.237 km (UTM 19S), 33 bocatomas |
| Derechos de agua superficiales afectados (DGA) | 1.019 · 85.448 l/s; 264 de riego, 74 de agua potable (11.191 l/s) |

## Historial SMA de Los Bronces (cinta sobre el mapa)

Hitos de la Superintendencia del Medio Ambiente contra Anglo American Sur S.A., reconstruidos desde las notas de la SMA
y las fichas públicas de SNIFA (consulta 22-12-2026). La única multa firme es la de 2015; 2024 y 2026 son cargos en curso.

| Rol | Inicio | Hechos | Resultado |
|---|---|---|---|
| F-054-2014 · F-059-2014 | 2014 | Drenajes ácidos del Depósito Donoso; planes de manejo forestal | 7.361 UTA + clausura de Donoso, pagada en 2015 |
| D-305-2024 | 20-12-2024 | 4 cargos (drenajes ácidos reiterados, aguas ácidas, infiltraciones en Las Tórtolas, reportes de relaves) | Programa de Cumplimiento en tramitación |
| D-310-2026 | 17-12-2026 | 3 cargos por las descargas al río San Francisco desde el 25-11-2026 | Descargos pendientes; hasta 16.000 UTA o revocación de la RCA |

Fuentes: [SNIFA D-305-2024](https://snifa.sma.gob.cl/Sancionatorio/Ficha/3981), [SNIFA D-310-2026](https://snifa.sma.gob.cl/Sancionatorio/Ficha/4797),
notas de la SMA de [05-05-2015](https://portal.sma.gob.cl/index.php/sma-sanciona-a-anglo-american-sur-por-incumplimientos-ambientales-graves-y-gravisimos/),
[27-07-2015](https://portal.sma.gob.cl/index.php/multa-anglo-american/),
[23-12-2024](https://portal.sma.gob.cl/index.php/sma-formula-cuatro-cargos-en-contra-de-la-empresa-anglo-american-sur-s-a-titular-del-proyecto-minero-los-bronces-por-incumplimientos-a-sus-permisos-ambientales/) y
[17-12-2026](https://portal.sma.gob.cl/index.php/sma-formula-cargos-a-anglo-american-los-bronces-por-descargas-al-estero-san-francisco-que-habrian-causado-dano-ambiental-y-por-el-reporte-tardio-e-incompleto-de-la-contingencia/).

## Reproducir

Los scripts de `code/` corren contra bases que no están en este repo (catastro SII 2026S2 con polígonos, hidrografía,
capas de IDE MINAGRI, planillas DGA). `METODOLOGIA.md` dice de dónde sale cada una; todas son públicas.
La página `viz/derrame.html` se sirve tal cual desde cualquier servidor estático (necesita `viz/derrame-data/` al lado).

## Licencias y atribución

Código: MIT. Datos derivados (`data/`, `viz/derrame-data/`): CC BY 4.0, citando «catastral.cl» y las fuentes
originales: Servicio de Impuestos Internos (catastro de bienes raíces 2026S2), Comisión Nacional de Riego y CIREN
(IDE MINAGRI: canales 2019/2020, bocatomas, suelos agrológicos, uso de la tierra), Dirección General de Aguas
(derechos de aprovechamiento), OpenStreetMap y Overture (cauces).

Los roles SII y los polígonos prediales son información pública del catastro. No se publican nombres de personas
ni de titulares de derechos de agua.

Un experimento de [catastral.cl](https://catastral.cl) · [más experimentos](https://exp.catastral.cl).
