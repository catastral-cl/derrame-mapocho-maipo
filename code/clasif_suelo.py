import os
D=os.environ.get("DATOS_DIR", "data")  # carpeta con las bases (catastro, hidrografía, predios, DGA, IDE MINAGRI)
import duckdb, json
k=duckdb.connect(f"{D}/catastro.duckdb",read_only=True); k.execute("load spatial")
C=os.environ.get("CONSULTA_DIR", ".")
k.execute(f"create temp table e as select comuna, rol, nombre_comuna, area_m2, dist_m, clase, cauce, banda from read_parquet('{C}/predios_expuestos.parquet')")
k.execute("""create temp table l as select comuna, lpad(manzana::varchar,5,'0')||'-'||lpad(predio::varchar,5,'0') rol, cod_suelo, sup_suelo/100.0 ha
  from lineas where periodo='2026S2' and cod_suelo is not null and comuna in (select distinct comuna from e)""")
k.execute("""create temp table s as select e.*, 
  case when l.cod_suelo in ('1R','2R','3R','4R') then 'riego' when l.cod_suelo in ('1','2','3','4') then 'secano_arable' when l.cod_suelo in ('5','6','7','8') then 'secano_no_arable' else 'otro_codigo' end tipo, l.cod_suelo, l.ha
  from e join l using(comuna,rol)""")
CORD=('LO BARNECHEA','LAS CONDES','PEÑALOLÉN','LA REINA','VITACURA')
R={}
R["calibracion"]="sup_suelo en centésimas de hectárea (área polígono / suma ≈ 98,7)"
R["total_valle"]=k.execute(f"select tipo, count(distinct (comuna, rol)) predios, round(sum(ha)) ha from s where nombre_comuna not in {CORD} group by 1 order by 3 desc").fetchall()
R["total_precordillera"]=k.execute(f"select tipo, count(distinct (comuna, rol)), round(sum(ha)) from s where nombre_comuna in {CORD} group by 1 order by 3 desc").fetchall()
R["valle_250"]=k.execute(f"select tipo, count(distinct (comuna, rol)), round(sum(ha)) from s where nombre_comuna not in {CORD} and dist_m<=250 group by 1 order by 3 desc").fetchall()
R["por_comuna"]=k.execute("""select nombre_comuna, round(sum(case when tipo='riego' then ha end)) riego, round(sum(case when tipo='secano_arable' then ha end)) sec_arable, round(sum(case when tipo='secano_no_arable' then ha end)) sec_no_arable, round(sum(case when tipo='otro_codigo' then ha end)) otro, round(sum(ha)) total, count(distinct (comuna, rol)) predios, count(distinct case when tipo='riego' then rol end) predios_riego from s group by 1 order by 2 desc nulls last""").fetchall()
R["clases_riego"]=k.execute(f"select cod_suelo, count(distinct (comuna, rol)), round(sum(ha)) from s where tipo='riego' and nombre_comuna not in {CORD} group by 1 order by 1").fetchall()
R["otros_codigos"]=k.execute("select cod_suelo, count(*), round(sum(ha)) from s where tipo='otro_codigo' group by 1 order by 2 desc limit 10").fetchall()
R["sin_lineas"]=k.execute("select count(*) from e where rol not in (select rol from l where l.comuna=e.comuna)").fetchone()
R["cobertura_ha"]=k.execute(f"select round(sum(area_m2)/1e4) ha_poligono, (select round(sum(ha)) from s) ha_suelo from e").fetchone()
json.dump(R, open(f"{C}/suelo_resumen.json","w"), ensure_ascii=False, indent=1, default=str)
k.execute(f"copy (select comuna, rol, nombre_comuna, banda, tipo, cod_suelo, round(ha,2) ha from s order by nombre_comuna, rol) to '{C}/predios_expuestos_suelo.csv' (header)")
for a,b in R.items(): print(a, b if a!='por_comuna' else b[:30])
