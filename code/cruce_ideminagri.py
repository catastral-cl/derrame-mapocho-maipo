#!/usr/bin/env python3
"""Cruce de los predios expuestos con las capas IDE MINAGRI (suelos CIREN, uso de la tierra, bocatomas CNR 2020). Solo lectura de bases; escribe en la consulta."""
import os
D=os.environ.get("DATOS_DIR", "data")  # carpeta con las bases (catastro, hidrografía, predios, DGA, IDE MINAGRI)
import duckdb, json, sys
C=os.environ.get("CONSULTA_DIR", "."); OUT=sys.argv[1] if len(sys.argv)>1 else C
c=duckdb.connect(); c.execute("install spatial; load spatial"); c.execute(f"attach '{D}/ideminagri/ideminagri.duckdb' as m (read_only)")
c.execute(f"create table e as select comuna, rol, nombre_comuna, area_m2, dist_m, clase, cauce, banda, ST_Transform(geometry,'EPSG:4326','EPSG:32719',true) g from read_parquet('{C}/predios_expuestos.parquet')")
CORD="('LO BARNECHEA','LAS CONDES','PEÑALOLÉN','LA REINA','VITACURA')"
R={}
# 1. suelos agrológicos CIREN: clase I-VIII por intersección (área ponderada) con cada predio expuesto
c.execute("""create table su as select textcaus clase_ciren, ST_Transform(geom,'EPSG:4326','EPSG:32719',true) g from m.suelos_rm
  union all select textcaus, ST_Transform(geom,'EPSG:4326','EPSG:32719',true) from m.suelos_v""")
c.execute("""create table es as select e.rol, e.comuna, e.nombre_comuna, e.dist_m, su.clase_ciren, ST_Area(ST_Intersection(e.g, su.g)) a from e join su on ST_Intersects(e.g, su.g)""")
R["ciren_valle_por_clase"]=c.execute(f"select clase_ciren, round(sum(a)/1e4) ha, count(distinct rol) predios from es where nombre_comuna not in {CORD} group by 1 order by 1").fetchall()
R["ciren_precordillera"]=c.execute(f"select clase_ciren, round(sum(a)/1e4) ha from es where nombre_comuna in {CORD} group by 1 order by 1").fetchall()
R["ciren_cobertura"]=c.execute(f"select round(sum(a)/1e4) ha_cubierta, (select round(sum(area_m2)/1e4) from e) ha_predios, count(distinct rol) predios_con_ciren, (select count(*) from e) predios from es").fetchone()
# arable I-IV (potencial o directo) vs no arable
R["ciren_arable_valle"]=c.execute(f"""select case when clase_ciren in ('I','II','III','IV') then 'arable I-IV' when clase_ciren in ('V','VI','VII','VIII') then 'no arable V-VIII' else 'sin clasificar (N.C.)' end k, round(sum(a)/1e4) ha, count(distinct rol) from es where nombre_comuna not in {CORD} group by 1 order by 2 desc""").fetchall()
R["ciren_por_comuna"]=c.execute("""select nombre_comuna, round(sum(case when clase_ciren in ('I','II','III','IV') then a end)/1e4) arable, round(sum(case when clase_ciren in ('V','VI','VII','VIII') then a end)/1e4) no_arable, round(sum(case when clase_ciren='N.C.' then a end)/1e4) nc from es group by 1 order by 2 desc nulls last limit 20""").fetchall()
# 2. contraste SII (R) vs CIREN: predios con suelo de riego SII, ¿qué clase CIREN?
k=duckdb.connect(f"{D}/catastro.duckdb",read_only=True)
sii=k.execute("""select comuna, lpad(manzana::varchar,5,'0')||'-'||lpad(predio::varchar,5,'0') rol, sum(case when cod_suelo in ('1R','2R','3R','4R') then sup_suelo/100.0 end) ha_riego, sum(case when cod_suelo in ('1','2','3','4') then sup_suelo/100.0 end) ha_sec_arable, sum(case when cod_suelo in ('5','6','7','8') then sup_suelo/100.0 end) ha_sec_no_arable
  from lineas where periodo='2026S2' and cod_suelo is not null and (comuna between 13000 and 16999 or comuna between 5000 and 5999) group by 1,2""").fetchdf()
c.execute("create table sii as select * from sii")
R["sii_vs_ciren"]=c.execute(f"""with p as (select rol, comuna, sum(case when clase_ciren in ('I','II','III','IV') then a end)/nullif(sum(a),0) frac_arable from es where nombre_comuna not in {CORD} group by 1,2)
 select case when s.ha_riego>0 and coalesce(s.ha_sec_arable,0)+coalesce(s.ha_sec_no_arable,0)=0 then 'SII solo riego' when s.ha_riego>0 then 'SII riego + secano' else 'SII solo secano' end sii_k,
   case when p.frac_arable>=0.5 then 'CIREN arable ≥50%' when p.frac_arable is null then 'CIREN sin dato' else 'CIREN no arable' end ciren_k, count(*) predios
 from p join sii s using(rol,comuna) group by 1,2 order by 1,2""").fetchall()
# 3. bocatomas CNR 2020 sobre la red afectada
c.execute(f"create table red as select clase, nombre, ST_Transform(geometry,'EPSG:4326','EPSG:32719',true) g from read_parquet('{C}/red_afectada.parquet')")
c.execute("create table bo as select cod_boc, nom_can, tip_cap, tip_boc, codcom, ST_Transform(geom,'EPSG:4326','EPSG:32719',true) g from m.bocatomas")
R["bocatomas_en_red"]=c.execute("""select r.nombre rio, count(*) n, list(b.nom_can order by b.nom_can) canales from bo b join red r on r.clase='rio' and ST_DWithin(b.g, r.g, 300) group by 1""").fetchall()
R["bocatomas_total_caja"]=c.execute("select count(*) from bo").fetchone()[0]
# 4. canales 2020 con organización de usuarios, fuente Mapocho / Maipo 3a
R["canales2020_oua"]=c.execute("""select fuentehid, oua, jv, count(*) tramos, round(sum(ST_Length_Spheroid(geom))/1000) km from m.canales_2020 where lower(fuentehid) like '%mapocho%' or lower(fuentehid) like '%maipo 3a%' group by 1,2,3 order by 5 desc limit 25""").fetchall()
json.dump(R, open(f"{OUT}/ideminagri_resumen.json","w"), ensure_ascii=False, indent=1, default=str)
for a,b in R.items(): print(a, b if a not in ("ciren_por_comuna","canales2020_oua") else b[:12])
