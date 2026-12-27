#!/usr/bin/env python3
"""Suelo agrícola regado aguas abajo del derrame de Los Bronces (Mapocho y Maipo). Solo lectura. Corre en la VPS de datos.

Red afectada = Río San Francisco + Río Mapocho completo + Río Maipo aguas abajo de la junta con el Mapocho + canales CNR cuya fuente
hídrica declarada (NOMFUENHID) es RIO MAPOCHO, RIO SAN FRANCISCO o RIO MAIPO 3ª SECCION (El Monte→San Antonio); los de 1ª y 2ª sección
del Maipo son aguas arriba (limpios). Canales OSM sin atributo: solo si nacen (primer vértice) en la red afectada.
Predios: destino A/B (agrícola) con polígono, por banda de distancia a la red afectada. Área = polígono (UTM 19S);
`dc_sup_terreno` es nulo en agrícolas.
"""
import os
D=os.environ.get("DATOS_DIR", "data")  # carpeta con las bases (catastro, hidrografía, predios, DGA, IDE MINAGRI)
import duckdb, json, sys, time
t0=time.time()
OUT=sys.argv[1] if len(sys.argv)>1 else "."
H=f"{D}/hidrografia.duckdb"; P=f"{D}/predios_2026s2/chile_predios_2026s2_completa.parquet"
c=duckdb.connect(); c.execute("install spatial; load spatial"); c.execute(f"attach '{H}' as h (read_only)")
c.execute("set threads=8")
BBOX="ST_MakeEnvelope(-71.75,-34.05,-70.35,-33.15)"
U="ST_Transform(geom,'EPSG:4326','EPSG:32719',true)"
# 1. ríos afectados
c.execute(f"""create table rios as
 select 'mapocho' tramo, nombre, {U} g from h.cauces where fuente='Overture (OSM)' and tipo in ('rio','estero_quebrada')
   and nombre in ('Río Mapocho','Río San Francisco') and ST_Intersects(geom,{BBOX})
""")
# junta Mapocho–Maipo: punto del Maipo más cercano al extremo aguas abajo (oeste) del Mapocho
conf=c.execute(f"""with m as (select ST_Union_Agg(g) g from rios where nombre='Río Mapocho'),
 mp as (select ST_Union_Agg({U}) g from h.cauces where fuente='Overture (OSM)' and tipo='rio' and nombre='Río Maipo' and ST_Intersects(geom,{BBOX}))
 select ST_XMin(m.g), ST_YMin(m.g), ST_Distance(m.g,mp.g) from m, mp""").fetchone()   # extremo oeste del Mapocho = junta con el Maipo
cx,cy,dconf=conf; print("junta Mapocho–Maipo UTM:",round(cx),round(cy),"dist líneas m:",round(dconf))
c.execute(f"""insert into rios
 select 'maipo_abajo', nombre, ST_Intersection({U}, ST_MakeEnvelope(100000,6200000,{cx},6400000)) g
 from h.cauces where fuente='Overture (OSM)' and tipo='rio' and nombre='Río Maipo' and ST_Intersects(geom,{BBOX})""")
c.execute("delete from rios where ST_IsEmpty(g)")
print("ríos:", c.execute("select tramo, count(*), round(sum(ST_Length(g))/1000,1) from rios group by 1").fetchall())
# 2. canales: la CNR declara la fuente hídrica (NOMFUENHID). Afectados = RIO MAPOCHO, RIO SAN FRANCISCO y RIO MAIPO 3ª SECCION
#    (El Monte→San Antonio, aguas abajo de la junta). 1ª y 2ª sección del Maipo = aguas arriba = limpias. OSM (sin atributo):
#    solo si su primer vértice está a ≤ 150 m de los ríos afectados o a ≤ 30 m de un canal CNR afectado (2 niveles).
c.execute(f"""create table canales as select row_number() over () id, nombre, fuente, tipo, {U} g, 0 nivel,
  json_extract_string(atributos,'$.NOMFUENHID') fuente_hid, json_extract_string(atributos,'$.NOMCOM') comuna_cnr
 from h.cauces where tipo in ('canal','acequia_dren') and ST_Intersects(geom,{BBOX})""")
c.execute("create table rios_u as select ST_Union_Agg(g) g from rios")
c.execute("""update canales set nivel=1 where fuente='DOH-CNR' and fuente_hid in ('RIO MAPOCHO','RIO SAN FRANCISCO','RIO MAIPO 3ª SECCION')""")
c.execute("""update canales set nivel=1 where fuente<>'DOH-CNR' and id in (
  select c.id from canales c, rios_u r where ST_Distance(ST_StartPoint(c.g), r.g) <= 150)""")
for i in range(2,4):
    c.execute(f"""update canales set nivel={i} where nivel=0 and fuente<>'DOH-CNR' and id in (
      select c.id from canales c join canales a on a.nivel>0 and a.nivel<{i} and ST_DWithin(ST_StartPoint(c.g),a.g,30))""")
print("canales afectados:", c.execute("select fuente, count(*), round(sum(ST_Length(g))/1000) km from canales where nivel>0 group by 1").fetchall())
nombres=c.execute("select nombre, nivel, round(ST_Length(g)/1000,1) km, fuente_hid from canales where nivel>0 and nombre is not null order by nivel, km desc").fetchall()
# 3. predios agrícolas
c.execute(f"""create table agr as select comuna, nombre_comuna, rol, dc_cod_destino destino, avaluo_total, pol_area_m2, sup_predio_m2, roles_en_predio,
  ST_Transform(ST_GeomFromWKB(geometry),'EPSG:4326','EPSG:32719',true) g
 from read_parquet('{P}') where dc_cod_destino in ('A','B') and geometry is not null and ST_Intersects(ST_GeomFromWKB(geometry),{BBOX})""")
print("agrícolas en la caja:", c.execute("select count(*), round(sum(pol_area_m2)/1e4) ha from agr").fetchone())
c.execute("create table red as select 'rio' clase, nombre, g from rios union all select 'canal', nombre, g from canales where nivel>0")
c.execute("""create table dist as select a.rol, a.comuna, min(ST_Distance(a.g, r.g)) d,
  arg_min(r.clase, ST_Distance(a.g, r.g)) clase, arg_min(r.nombre, ST_Distance(a.g, r.g)) cauce
 from agr a join red r on ST_DWithin(a.g, r.g, 1000) group by 1,2""")
c.execute("""create table res as select a.*, d.d, d.clase, d.cauce,
  case when d.d<=100 then '≤100 m' when d.d<=250 then '100-250 m' when d.d<=500 then '250-500 m' when d.d<=1000 then '500-1000 m' end banda
 from agr a left join dist d using(rol,comuna)""")
tot=c.execute("""select nombre_comuna, comuna, count(*) n, round(sum(pol_area_m2)/1e4) ha, round(sum(avaluo_total)/1e6) mm,
  count(d) n_exp, round(sum(case when d is not null then pol_area_m2 end)/1e4) ha_exp, round(sum(case when d is not null then avaluo_total end)/1e6) mm_exp,
  round(sum(case when d<=250 then pol_area_m2 end)/1e4) ha_250, round(sum(case when clase='rio' then pol_area_m2 end)/1e4) ha_rio
 from res group by 1,2 having count(d)>0 order by ha_exp desc""").fetchall()
bandas=c.execute("select banda, clase, count(*) n, round(sum(pol_area_m2)/1e4) ha, round(sum(avaluo_total)/1e6) mm from res where d is not null group by 1,2 order by 1,2").fetchall()
canales_top=c.execute("select cauce, count(*) n, round(sum(pol_area_m2)/1e4) ha from res where clase='canal' and d is not null group by 1 order by 3 desc limit 20").fetchall()
glob=c.execute("select count(*), round(sum(pol_area_m2)/1e4), round(sum(avaluo_total)/1e6), count(d), round(sum(case when d is not null then pol_area_m2 end)/1e4), round(sum(case when d is not null then avaluo_total end)/1e6) from res").fetchone()
c.execute(f"copy (select comuna, nombre_comuna, rol, destino, avaluo_total, round(pol_area_m2) area_m2, round(d) dist_m, clase, cauce, banda from res where d is not null order by comuna, d) to '{OUT}/predios_expuestos.csv' (header)")
c.execute(f"copy (select comuna, nombre_comuna, rol, destino, avaluo_total, round(pol_area_m2) area_m2, round(d) dist_m, clase, cauce, banda, ST_AsWKB(ST_Transform(g,'EPSG:32719','EPSG:4326',true)) geometry from res where d is not null) to '{OUT}/predios_expuestos.parquet'")
c.execute(f"copy (select clase, nombre, ST_AsWKB(ST_Transform(g,'EPSG:32719','EPSG:4326',true)) geometry from red) to '{OUT}/red_afectada.parquet'")
c.execute(f"copy (select nombre, fuente, nivel, fuente_hid, ST_AsWKB(ST_Transform(g,'EPSG:32719','EPSG:4326',true)) geometry from canales where nivel>0) to '{OUT}/canales_afectados.parquet'")
json.dump({"junta_utm":[cx,cy],"rios":c.execute("select tramo, count(*), round(sum(ST_Length(g))/1000,1) from rios group by 1").fetchall(),
  "canales_afectados":c.execute("select fuente, nivel, count(*), round(sum(ST_Length(g))/1000) from canales where nivel>0 group by 1,2 order by 2").fetchall(),
  "canales_nombres":nombres,"canales_fuente":c.execute("select fuente_hid, count(*), round(sum(ST_Length(g))/1000) from canales where nivel>0 group by 1 order by 3 desc").fetchall(),"total":glob,"por_comuna":tot,"por_banda":bandas,"canales_top":canales_top,"seg":round(time.time()-t0)},
  open(f"{OUT}/resultado.json","w"),ensure_ascii=False,indent=1,default=str)
print("total (n, ha, MM$, n_exp, ha_exp, MM$_exp):",glob); print("seg",round(time.time()-t0))
