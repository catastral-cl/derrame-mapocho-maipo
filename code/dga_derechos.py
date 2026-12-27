#!/usr/bin/env python3
"""Aterriza las planillas DGA «Derechos de aprovechamiento registrados» (RM y Valparaíso, corte 12-11-2026) como tabla con punto de
captación, y las cruza con la red afectada por el derrame de Los Bronces y con los predios agrícolas expuestos. Corre en la VPS de datos.
Salida: $DATOS_DIR/dga_derechos/dga_derechos.duckdb (tabla derechos) + parquet; resumen en la carpeta de la consulta."""
import os
D=os.environ.get("DATOS_DIR", "data")  # carpeta con las bases (catastro, hidrografía, predios, DGA, IDE MINAGRI)
import pandas as pd, numpy as np, duckdb, json, re, sys, time
from pyproj import Transformer
t0=time.time(); RAW=f"{D}/dga_derechos/raw"; OUTDB=f"{D}/dga_derechos"; OUT=sys.argv[1] if len(sys.argv)>1 else "."
frames=[]
for reg,f in (("RM","Derechos_Concedidos_XIII_Region.xls"),("V","Derechos_Concedidos_V_Region.xls")):
    d=pd.read_excel(f"{RAW}/{f}", header=6, dtype=str); d.columns=[re.sub(r"\s+"," ",str(c)).strip() for c in d.columns]
    d["archivo_region"]=reg; frames.append(d)
df=pd.concat(frames, ignore_index=True)
ren={"N°":"n","Código de Expediente":"expediente","N° Solicitud":"n_solicitud","Región":"region","Provincia":"provincia","Comuna":"comuna",
 "Nombre Solicitante":"titular","Fecha de Resolución/ Envío al Juez/ Inscripción C.B.R.":"fecha_resolucion","Tipo Derecho":"tipo_derecho",
 "Naturaleza del Agua":"naturaleza","Clasificación Fuente":"clasif_fuente","Uso del Agua":"uso","Cuenca":"cuenca","SubCuenca":"subcuenca",
 "SubSubCuenca":"subsubcuenca","Fuente":"fuente","Ejercicio del Derecho":"ejercicio","Caudal Anual Prom":"caudal_anual","Unidad de Caudal":"unidad_caudal",
 "UTM Norte Captación (m)":"utm_n","UTM Este Captación (m)":"utm_e","Huso":"huso","Datum":"datum","Latitud Captación":"lat_dga","Longitud Captación":"lon_dga",
 "¿Posee más de un punto de captación?":"multi_captacion","Artículo Transitorio":"art_transitorio","Radio (m)":"radio_m","Profundidad (m)":"profundidad_m"}
df=df.rename(columns=ren)
meses=["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"]
def num(s): return pd.to_numeric(s.astype(str).str.strip().str.replace(".","",regex=False).str.replace(",",".",regex=False), errors="coerce")
for c in ["caudal_anual","utm_n","utm_e"]+meses: df[c]=num(df[c])
df["caudal_mes_prom"]=df[meses].mean(axis=1)
for c in ["region","provincia","comuna","titular","tipo_derecho","naturaleza","clasif_fuente","uso","cuenca","subcuenca","subsubcuenca","fuente","ejercicio","unidad_caudal","huso","datum","multi_captacion"]:
    df[c]=df[c].astype(str).str.strip().replace({"nan":None,"":None})
df["fuente_u"]=df["fuente"].fillna("").str.upper().str.replace("Í","I").str.replace("¬","ª")
# caudal a l/s (la DGA mezcla l/s, m3/s, m3/año...)
u=df["unidad_caudal"].fillna("").str.lower()
df["caudal_ls"]=np.where(u.str.contains("l/s|lt/s|litro"), df["caudal_anual"], np.where(u.str.contains("m3/s|m³/s"), df["caudal_anual"]*1000, np.nan))
# coordenadas → lat/lon (WGS84)
df.loc[(df.utm_n<1e6)|(df.utm_e<1e5),["utm_n","utm_e"]]=np.nan
df["huso_n"]=pd.to_numeric(df["huso"],errors="coerce"); df["huso_asumido"]=df["huso_n"].isna()&df["utm_n"].notna(); df["huso_n"]=df["huso_n"].fillna(19).astype(int)
df["datum_n"]=pd.to_numeric(df["datum"],errors="coerce"); df["datum_asumido"]=df["datum_n"].isna()&df["utm_n"].notna(); df["datum_n"]=df["datum_n"].fillna(1984).astype(int)
epsg={(1956,19):24879,(1956,18):24878,(1969,19):29189,(1969,18):29188,(1984,19):32719,(1984,18):32718}
df["lat"]=np.nan; df["lon"]=np.nan
for (dat,hu),code in epsg.items():
    m=(df.datum_n==dat)&(df.huso_n==hu)&df.utm_n.notna()
    if m.any():
        tr=Transformer.from_crs(f"EPSG:{code}","EPSG:4326",always_xy=True); lon,lat=tr.transform(df.loc[m,"utm_e"].values, df.loc[m,"utm_n"].values); df.loc[m,"lon"]=lon; df.loc[m,"lat"]=lat
tr19=Transformer.from_crs("EPSG:4326","EPSG:32719",always_xy=True); m=df.lat.notna(); x,y=tr19.transform(df.loc[m,"lon"].values, df.loc[m,"lat"].values); df["x19"]=np.nan; df["y19"]=np.nan; df.loc[m,"x19"]=x; df.loc[m,"y19"]=y
JX=312567  # junta Mapocho–Maipo (UTM 19S), de consulta.py
sup=df["naturaleza"].fillna("").str.startswith("Superficial")
f=df["fuente_u"]
df["fuente_clase"]=np.select(
 [f.str.contains("MAPOCHO"), f.str.contains("SAN FRANCISCO") & ~f.str.contains("ANGOSTURA"), f.str.contains("MAIPO") & (f.str.contains("DESEMBOCADURA|3|TERCERA") | ((df.x19<JX) & ~f.str.contains("1|PRIMERA|2|SEGUNDA"))), f.str.contains("MAIPO")],
 ["mapocho","san_francisco","maipo_bajo","maipo_arriba_o_sin_tramo"], default="otra")
df["superficial"]=sup
df["afectado_por_fuente"]=sup & df["fuente_clase"].isin(["mapocho","san_francisco","maipo_bajo"])
df=df.drop(columns=["fuente_u"])
con=duckdb.connect(f"{OUTDB}/dga_derechos.duckdb"); con.execute("install spatial; load spatial")
con.execute("create or replace table derechos as select * from df")
con.execute(f"copy derechos to '{OUTDB}/dga_derechos_rm_v.parquet'")
# cruce geométrico con la red afectada y con los predios expuestos
C=os.environ.get("CONSULTA_DIR", ".")
con.execute(f"""create or replace table red as select clase, nombre, ST_Transform(geometry,'EPSG:4326','EPSG:32719',true) g from read_parquet('{C}/red_afectada.parquet')""")
con.execute("""create or replace table cap as select expediente, n, archivo_region, ST_Point(x19,y19) p from derechos where x19 is not null""")
con.execute("""create or replace table cap_red as select c.expediente, c.n, c.archivo_region, min(ST_Distance(c.p,r.g)) d_red, arg_min(r.clase, ST_Distance(c.p,r.g)) red_clase, arg_min(r.nombre, ST_Distance(c.p,r.g)) red_nombre
 from cap c join red r on ST_DWithin(c.p,r.g,300) group by 1,2,3""")
con.execute("""create or replace table derechos as select d.*, cr.d_red, cr.red_clase, cr.red_nombre, (cr.d_red is not null and cr.d_red<=200) en_red_afectada
 from derechos d left join cap_red cr using(expediente,n,archivo_region)""")
con.execute(f"""create or replace table pe as select rol, comuna, nombre_comuna, area_m2, dist_m, ST_Transform(geometry,'EPSG:4326','EPSG:32719',true) g from read_parquet('{C}/predios_expuestos.parquet')""")
con.execute("""create or replace table cap_predio as select c.expediente, c.n, c.archivo_region, p.rol, p.comuna, p.nombre_comuna from cap c join pe p on ST_Within(c.p, p.g)""")
con.execute("""create or replace table derechos as select d.*, cp.rol rol_predio_expuesto, cp.nombre_comuna comuna_predio_expuesto from derechos d left join cap_predio cp using(expediente,n,archivo_region)""")
con.execute(f"copy derechos to '{OUTDB}/dga_derechos_rm_v.parquet'")
q=lambda s: con.execute(s).fetchall()
R={}
R["filas"]=q("select archivo_region, count(*), count(lat), sum(superficial::int), sum(huso_asumido::int), sum(datum_asumido::int) from derechos group by 1")
R["fuente_clase"]=q("select fuente_clase, superficial, count(*), round(sum(caudal_ls)) ls from derechos group by 1,2 order by 1,2")
R["afectados_fuente_uso"]=q("select fuente_clase, coalesce(uso,'(sin uso)') uso, count(*), round(sum(caudal_ls)) ls, count(distinct titular) titulares from derechos where afectado_por_fuente group by 1,2 order by 1,3 desc")
R["afectados_fuente_comuna"]=q("select fuente_clase, comuna, count(*), round(sum(caudal_ls)) ls from derechos where afectado_por_fuente group by 1,2 order by 1,3 desc")
R["afectados_tipo"]=q("select tipo_derecho, ejercicio, count(*), round(sum(caudal_ls)) from derechos where afectado_por_fuente group by 1,2 order by 3 desc")
R["en_red_geo"]=q("select red_clase, superficial, afectado_por_fuente, count(*), round(sum(caudal_ls)) from derechos where en_red_afectada group by 1,2,3 order by 4 desc")
R["geo_sin_fuente_afectada"]=q("select fuente, naturaleza, count(*) from derechos where en_red_afectada and not afectado_por_fuente group by 1,2 order by 3 desc limit 20")
R["captaciones_en_predios_expuestos"]=q("select count(*) derechos, count(distinct rol_predio_expuesto) predios, sum(afectado_por_fuente::int) con_fuente_afectada, sum((naturaleza like 'Subterranea%')::int) pozos from derechos where rol_predio_expuesto is not null")
R["predios_expuestos_con_captacion_por_comuna"]=q("select comuna_predio_expuesto, count(distinct rol_predio_expuesto) predios, count(*) derechos, sum(afectado_por_fuente::int) sup_afectados, sum((naturaleza like 'Subterranea%')::int) pozos from derechos where rol_predio_expuesto is not null group by 1 order by 2 desc")
R["seg"]=round(time.time()-t0)
json.dump(R,open(f"{OUT}/dga_resumen.json","w"),ensure_ascii=False,indent=1,default=str)
con.execute(f"""copy (select expediente, archivo_region, comuna, tipo_derecho, naturaleza, clasif_fuente, uso, fuente, fuente_clase, caudal_anual, unidad_caudal, caudal_ls, round(lat,5) lat, round(lon,5) lon, datum_asumido, huso_asumido, round(d_red) d_red_m, red_clase, red_nombre, rol_predio_expuesto, comuna_predio_expuesto
 from derechos where afectado_por_fuente or en_red_afectada order by fuente_clase, comuna) to '{OUT}/dga_derechos_afectados.csv' (header)""")   # sin titular
for k,v in R.items(): print(k, v if k!="afectados_fuente_comuna" else v[:12])
