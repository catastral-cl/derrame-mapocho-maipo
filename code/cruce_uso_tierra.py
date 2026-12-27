#!/usr/bin/env python3
"""Uso actual de la tierra (CIREN RM 2021 / V 2020) sobre los predios expuestos: cultivo hoy (directo) vs sin cultivo (potencial)."""
import os
D=os.environ.get("DATOS_DIR", "data")  # carpeta con las bases (catastro, hidrografía, predios, DGA, IDE MINAGRI)
import duckdb, json
C=os.environ.get("CONSULTA_DIR", ".")
c=duckdb.connect(); c.execute("install spatial; load spatial"); c.execute(f"attach '{D}/ideminagri/ideminagri.duckdb' as m (read_only)")
print("campos rm:", [r[0] for r in c.execute("describe m.uso_tierra_rm").fetchall()])
print("clase rm:", c.execute("select clase, count(*) from m.uso_tierra_rm group by 1 order by 2 desc").fetchall())
print("usoactual rm top:", c.execute("select usoactual, count(*) from m.uso_tierra_rm group by 1 order by 2 desc limit 25").fetchall())
print("tipo rm top:", c.execute("select tipo, count(*) from m.uso_tierra_rm group by 1 order by 2 desc limit 15").fetchall())
print("clase v:", c.execute("select clase, count(*) from m.uso_tierra_v group by 1 order by 2 desc").fetchall())
print("uso_actual v top:", c.execute("select uso_actual, count(*) from m.uso_tierra_v group by 1 order by 2 desc limit 15").fetchall())
c.execute(f"create table e as select comuna, rol, nombre_comuna, area_m2, dist_m, banda, ST_Transform(geometry,'EPSG:4326','EPSG:32719',true) g from read_parquet('{C}/predios_expuestos.parquet')")
c.execute("""create table u as select clase, usoactual uso, tipo, especie1, ST_Transform(geom,'EPSG:4326','EPSG:32719',true) g from m.uso_tierra_rm
  union all select clase, uso_actual, tipo, especie1, ST_Transform(geom,'EPSG:4326','EPSG:32719',true) from m.uso_tierra_v""")
c.execute("create table eu as select e.rol, e.comuna, e.nombre_comuna, e.dist_m, u.clase, u.uso, u.tipo, u.especie1, ST_Area(ST_Intersection(e.g,u.g)) a from e join u on ST_Intersects(e.g,u.g)")
CORD="('LO BARNECHEA','LAS CONDES','PEÑALOLÉN','LA REINA','VITACURA')"
R={}
R["clase_valle"]=c.execute(f"select clase, round(sum(a)/1e4) ha, count(distinct rol) from eu where nombre_comuna not in {CORD} group by 1 order by 2 desc").fetchall()
R["uso_valle"]=c.execute(f"select clase, uso, round(sum(a)/1e4) ha, count(distinct rol) from eu where nombre_comuna not in {CORD} group by 1,2 order by 3 desc limit 40").fetchall()
R["especies_valle"]=c.execute(f"select especie1, round(sum(a)/1e4) ha, count(distinct rol) from eu where nombre_comuna not in {CORD} and especie1 is not null and especie1<>'' group by 1 order by 2 desc limit 30").fetchall()
R["clase_precordillera"]=c.execute(f"select clase, round(sum(a)/1e4) ha from eu where nombre_comuna in {CORD} group by 1 order by 2 desc").fetchall()
R["clase_valle_250"]=c.execute(f"select clase, round(sum(a)/1e4) ha, count(distinct rol) from eu where nombre_comuna not in {CORD} and dist_m<=250 group by 1 order by 2 desc").fetchall()
R["cobertura"]=c.execute(f"select round(sum(a)/1e4), (select round(sum(area_m2)/1e4) from e), count(distinct rol), (select count(*) from e) from eu").fetchone()
R["por_comuna_clase"]=c.execute("select nombre_comuna, clase, round(sum(a)/1e4) ha from eu group by 1,2 order by 1, 3 desc").fetchall()
json.dump(R, open(f"{C}/uso_tierra_resumen.json","w"), ensure_ascii=False, indent=1, default=str)
c.execute(f"copy (select rol, comuna, nombre_comuna, clase, uso, tipo, especie1, round(a/1e4,2) ha from eu where a>100 order by nombre_comuna, rol) to '{C}/predios_expuestos_uso_tierra.csv' (header)")
for k,v in R.items(): print(k, v if k!='por_comuna_clase' else v[:40])
