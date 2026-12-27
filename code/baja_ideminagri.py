#!/usr/bin/env python3
"""Baja capas de IDE MINAGRI (ArcGIS REST de esri.ciren.cl) recortadas a la caja Lo Barnechea–San Antonio, por páginas, a GeoJSON + duckdb."""
import json, os, sys, time, urllib.request, urllib.parse, duckdb
D=os.environ.get("DATOS_DIR", "data")  # carpeta con las bases (catastro, hidrografía, predios, DGA, IDE MINAGRI)
B="https://esri.ciren.cl/server/rest/services"; BB="-71.75,-34.05,-70.35,-33.15"
OUT=f"{D}/ideminagri"; os.makedirs(f"{OUT}/raw",exist_ok=True)
CAPAS={"suelos_rm":"IDEMINAGRI/SUELOS_AGROLOGICOS/MapServer/3","suelos_v":"IDEMINAGRI/SUELOS_AGROLOGICOS/MapServer/2",
 "uso_tierra_rm":"IDEMINAGRI/USO_DE_LA_TIERRA_CIREN/MapServer/3","uso_tierra_v":"IDEMINAGRI/USO_DE_LA_TIERRA_CIREN/MapServer/2",
 "bocatomas":"IDEMINAGRI/INFRAESTRUCTURA_RIEGO/FeatureServer/0","canales_2020":"IDEMINAGRI/INFRAESTRUCTURA_RIEGO/FeatureServer/1"}
def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=120) as r: return json.load(r)
        except Exception as e:
            print("  reintento",i,str(e)[:80]); time.sleep(5*(i+1))
    raise SystemExit("sin respuesta: "+url)
meta={}
for nom,ruta in CAPAS.items():
    info=get(f"{B}/{ruta}?f=pjson"); step=min(info.get("maxRecordCount",2000),2000)
    feats=[]; off=0
    while True:
        p=urllib.parse.urlencode({"where":"1=1","geometry":BB,"geometryType":"esriGeometryEnvelope","inSR":4326,"spatialRel":"esriSpatialRelIntersects","outFields":"*","outSR":4326,"f":"geojson","resultOffset":off,"resultRecordCount":step})
        j=get(f"{B}/{ruta}/query?{p}")
        f=j.get("features",[]); feats+=f; off+=len(f)
        if not f or not j.get("properties",{}).get("exceededTransferLimit", j.get("exceededTransferLimit",False)) and len(f)<step: break
    gj={"type":"FeatureCollection","features":feats}
    with open(f"{OUT}/raw/{nom}.geojson","w") as fh: json.dump(gj,fh)
    meta[nom]={"ruta":ruta,"capa":info.get("name"),"n":len(feats),"campos":[x["name"] for x in info.get("fields",[])],"descargado":time.strftime("%Y-%m-%d %H:%M")}
    print(nom, info.get("name"), "→", len(feats), "features", round(os.path.getsize(f"{OUT}/raw/{nom}.geojson")/1e6,1), "MB")
json.dump(meta,open(f"{OUT}/raw/meta.json","w"),ensure_ascii=False,indent=1)
c=duckdb.connect(f"{OUT}/ideminagri.duckdb"); c.execute("install spatial; load spatial")
for nom in CAPAS:
    c.execute(f"create or replace table {nom} as select * from ST_Read('{OUT}/raw/{nom}.geojson')")
    print(nom, c.execute(f"select count(*) from {nom}").fetchone()[0], [r[0] for r in c.execute(f"describe {nom}").fetchall()][:12])
c.execute("create or replace table _procedencia as select * from (values ('IDE MINAGRI / CIREN / CNR', 'https://esri.ciren.cl/server/rest/services/IDEMINAGRI', 'ArcGIS REST, recorte caja -71.75,-34.05,-70.35,-33.15', current_date)) t(fuente, url, metodo, fecha)")
print("ok")
