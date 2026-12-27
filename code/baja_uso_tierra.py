#!/usr/bin/env python3
import json, os, sys, time, urllib.request, urllib.parse, duckdb
D=os.environ.get("DATOS_DIR", "data")  # carpeta con las bases (catastro, hidrografía, predios, DGA, IDE MINAGRI)
B="https://esri.ciren.cl/server/rest/services"; BB="-71.75,-34.05,-70.35,-33.15"; OUT=f"{D}/ideminagri"
CAPAS={"uso_tierra_rm":"IDEMINAGRI/USO_DE_LA_TIERRA_CIREN_2/MapServer/3","uso_tierra_v":"IDEMINAGRI/USO_DE_LA_TIERRA_CIREN_2/MapServer/2"}
def get(url):
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=180) as r: return json.load(r)
        except Exception as e: print("  reintento",i,str(e)[:80],flush=True); time.sleep(8*(i+1))
    raise SystemExit("sin respuesta: "+url)
meta=json.load(open(f"{OUT}/raw/meta.json"))
for nom,ruta in CAPAS.items():
    info=get(f"{B}/{ruta}?f=pjson"); feats=[]; off=0
    while True:
        p=urllib.parse.urlencode({"where":"1=1","geometry":BB,"geometryType":"esriGeometryEnvelope","inSR":4326,"spatialRel":"esriSpatialRelIntersects","outFields":"*","outSR":4326,"f":"geojson","resultOffset":off,"resultRecordCount":2000})
        j=get(f"{B}/{ruta}/query?{p}"); f=j.get("features",[]); feats+=f; off+=len(f)
        print(nom, off, flush=True)
        if len(f)<2000: break
    json.dump({"type":"FeatureCollection","features":feats},open(f"{OUT}/raw/{nom}.geojson","w"))
    meta[nom]={"ruta":ruta,"capa":info.get("name"),"n":len(feats),"campos":[x["name"] for x in info.get("fields",[])],"descargado":time.strftime("%Y-%m-%d %H:%M")}
json.dump(meta,open(f"{OUT}/raw/meta.json","w"),ensure_ascii=False,indent=1)
c=duckdb.connect(f"{OUT}/ideminagri.duckdb"); c.execute("load spatial")
for nom in CAPAS:
    c.execute(f"create or replace table {nom} as select * from ST_Read('{OUT}/raw/{nom}.geojson')"); print(nom, c.execute(f"select count(*) from {nom}").fetchone()[0], flush=True)
print("FIN", flush=True)
