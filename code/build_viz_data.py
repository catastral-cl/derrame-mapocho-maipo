#!/usr/bin/env python3
"""Genera los datos públicos de la visualización: predios expuestos (simplificados) con clase de suelo SII,
uso de la tierra CIREN si existe, red de cauces afectada y bocatomas. Salida: GeoJSON en la consulta (carpeta viz_data/)."""
import duckdb, json, os
D=os.environ.get("DATOS_DIR", "data")  # carpeta con las bases (catastro, hidrografía, predios, DGA, IDE MINAGRI)
C=os.environ.get("CONSULTA_DIR", "."); O=f"{C}/viz_data"; os.makedirs(O,exist_ok=True)
c=duckdb.connect(); c.execute("install spatial; load spatial")
k=duckdb.connect(f"{D}/catastro.duckdb",read_only=True)
sii=k.execute("""select comuna, lpad(manzana::varchar,5,'0')||'-'||lpad(predio::varchar,5,'0') rol,
  round(sum(case when cod_suelo in ('1R','2R','3R','4R') then sup_suelo/100.0 end),2) ha_riego,
  round(sum(case when cod_suelo in ('1','2','3','4') then sup_suelo/100.0 end),2) ha_sec_arable,
  round(sum(case when cod_suelo in ('5','6','7','8') then sup_suelo/100.0 end),2) ha_sec_no_arable
  from lineas where periodo='2026S2' and cod_suelo is not null and (comuna between 13000 and 16999 or comuna between 5000 and 5999) group by 1,2""").fetchdf()
c.execute("create table sii as select * from sii")
c.execute(f"""create table e as select comuna, rol, nombre_comuna, destino, round(avaluo_total/1e6,1) avaluo_mm, round(area_m2/1e4,2) area_ha, round(dist_m) dist_m, clase cauce_clase, cauce, banda,
  nombre_comuna in ('LO BARNECHEA','LAS CONDES','PEÑALOLÉN','LA REINA','VITACURA') precordillera, geometry g from read_parquet('{C}/predios_expuestos.parquet')""")
# uso de la tierra CIREN (si está cargado): uso dominante por predio
uso=None
try:
    c.execute("attach f'{D}/ideminagri/ideminagri.duckdb' as m (read_only)")
    n=c.execute("select (select count(*) from m.uso_tierra_rm)+(select count(*) from m.uso_tierra_v)").fetchone()[0]
    if n>1000:
        c.create_function('fixenc', lambda x: (x.encode('latin-1').decode('utf-8') if x and 'Ã' in x else x) if x else x, ['VARCHAR'], 'VARCHAR', null_handling='special')
        c.execute("""create table u as select case when clase='TERRENOS AGRICOLAS' then 'TERRENO AGRICOLA' else clase end clase, fixenc(usoactual) uso, fixenc(especie1) esp, ST_Transform(geom,'EPSG:4326','EPSG:32719',true) g from m.uso_tierra_rm
          union all select case when clase='TERRENOS AGRICOLAS' then 'TERRENO AGRICOLA' else clase end, fixenc(uso_actual), fixenc(especie1), ST_Transform(geom,'EPSG:4326','EPSG:32719',true) from m.uso_tierra_v""")
        c.execute("""create table eu as select e.rol, e.comuna, u.clase, u.uso, u.esp, ST_Area(ST_Intersection(ST_Transform(e.g,'EPSG:4326','EPSG:32719',true),u.g)) a from e join u on ST_Intersects(ST_Transform(e.g,'EPSG:4326','EPSG:32719',true),u.g)""")
        c.execute("""create table udom as select rol, comuna, arg_max(clase,a) uso_clase, arg_max(uso,a) uso_dominante, arg_max(esp,a) especie, round(sum(a)/1e4,2) ha_uso,
          round(sum(case when clase='TERRENO AGRICOLA' then a end)/1e4,2) ha_agri,
          round(sum(case when uso in ('FRUTAL','VIÑAS Y PARRONALES','VINA Y PARRONAL') then a end)/1e4,2) ha_frutal,
          round(sum(case when uso in ('HORTALIZAS','CULTIVO ANUAL','ROTACION CULTIVO PRADERA','TERRENO DE USO AGRICOLA') then a end)/1e4,2) ha_cultivo,
          round(sum(case when uso in ('PRADERA ARTIFICIAL','PRADERA ANUAL','MATORRAL PRADERA','PRADERA') then a end)/1e4,2) ha_pradera
          from eu group by 1,2""")
        uso=True
except Exception as ex: print("sin uso de la tierra:", str(ex)[:100])
cols="e.*, s.ha_riego, s.ha_sec_arable, s.ha_sec_no_arable" + (", d.uso_clase, d.uso_dominante, d.especie, d.ha_agri, d.ha_frutal, d.ha_cultivo, d.ha_pradera" if uso else "")
join="left join sii s using(comuna,rol)" + (" left join udom d using(comuna,rol)" if uso else "")
c.execute(f"""create table out as select {cols},
  case when coalesce(s.ha_riego,0)>0 then 'directo' when coalesce(s.ha_sec_arable,0)>0 then 'potencial' when s.rol is null then 'sin_dato' else 'sin_potencial' end categoria
  from e {join}""")
print("categorías:", c.execute("select categoria, count(*), round(sum(area_ha)) from out group by 1 order by 2 desc").fetchall())
# GeoJSON de predios: simplificar 5 m (en metros) y redondear a 5 decimales
c.execute(f"""copy (select * exclude(g), ST_CollectionExtract(ST_Transform(ST_SimplifyPreserveTopology(ST_Transform(g,'EPSG:4326','EPSG:32719',true),5),'EPSG:32719','EPSG:4326',true), 3) geom from out)
  to '{O}/predios.geojson' with (format gdal, driver 'GeoJSON', layer_creation_options 'COORDINATE_PRECISION=5,RFC7946=YES')""")
c.execute(f"""copy (select clase, nombre, ST_CollectionExtract(ST_SimplifyPreserveTopology(geometry, 0.0001), 2) geom from read_parquet('{C}/red_afectada.parquet'))
  to '{O}/red_afectada.geojson' with (format gdal, driver 'GeoJSON', layer_creation_options 'COORDINATE_PRECISION=5,RFC7946=YES')""")
try:
    c.execute(f"""copy (select b.cod_boc, b.nom_can canal, b.tip_boc tipo, r.nombre rio, b.geom from m.bocatomas b join read_parquet('{C}/red_afectada.parquet') r
      on r.clase='rio' and ST_DWithin(ST_Transform(b.geom,'EPSG:4326','EPSG:32719',true), ST_Transform(r.geometry,'EPSG:4326','EPSG:32719',true), 300))
      to '{O}/bocatomas.geojson' with (format gdal, driver 'GeoJSON', layer_creation_options 'COORDINATE_PRECISION=5,RFC7946=YES')""")
except Exception as ex: print("bocatomas:", str(ex)[:100])
# totales para el panel
T={}
T["valle"]=c.execute("select categoria, count(*) n, round(sum(area_ha)) ha, round(sum(ha_riego)) ha_riego, round(sum(ha_sec_arable)) ha_sec_arable from out where not precordillera group by 1").fetchall()
T["precordillera"]=c.execute("select categoria, count(*) n, round(sum(area_ha)) ha from out where precordillera group by 1").fetchall()
T["comunas"]=c.execute("select o.nombre_comuna, count(*) n, round(sum(o.area_ha)) ha, round(sum(o.ha_riego)) ha_riego, round(sum(o.ha_sec_arable)) ha_sec_arable, bool_or(o.precordillera) pre, round(avg(ST_X(ST_Centroid(e.g))),4) lon, round(avg(ST_Y(ST_Centroid(e.g))),4) lat from e join out o using(comuna,rol) group by 1 order by 4 desc nulls last").fetchall()
if uso: T["uso"]=c.execute("select uso_clase, count(*), round(sum(area_ha)) from out where not precordillera group by 1 order by 2 desc").fetchall()
T["red"]=dict(c.execute(f"select clase, round(sum(ST_Length(ST_Transform(geometry,'EPSG:4326','EPSG:32719',true)))/1000) km from read_parquet('{C}/red_afectada.parquet') group by 1").fetchall())  # en UTM 19S, como la consulta (ST_Length_Spheroid subestimaba 12 %)
try: T["bocatomas"]=c.execute(f"select count(*) from ST_Read('{O}/bocatomas.geojson')").fetchone()[0]
except Exception: T["bocatomas"]=None
try:
    c.execute("attach f'{D}/dga_derechos/dga_derechos.duckdb' as g (read_only)")
    T["dga"]=dict(zip(["n","ls","riego_n","riego_ls","potable_n","potable_ls","comunas"], c.execute("""select count(*), round(sum(caudal_ls)), count(*) filter (where uso='Riego'), round(sum(caudal_ls) filter (where uso='Riego')),
      count(*) filter (where uso like 'Bebida%'), round(sum(caudal_ls) filter (where uso like 'Bebida%')), count(distinct comuna) from g.derechos where afectado_por_fuente""").fetchone()))
except Exception as ex: print("dga:", str(ex)[:80])
json.dump(T,open(f"{O}/totales.json","w"),ensure_ascii=False,default=str)

# Limpieza final: DuckDB deja GeometryCollection (polígono + línea degenerada) en algunos predios; deck.gl no las acepta.
def _limpia(path, tipos):
    gj=json.load(open(path)); out=[]
    def partes(g):
        if g is None: return []
        if g["type"]=="GeometryCollection": return [q for h in g["geometries"] for q in partes(h)]
        return [g] if g["type"] in tipos else []
    for f in gj["features"]:
        ps=partes(f["geometry"])
        if not ps: continue
        if len(ps)==1: f["geometry"]=ps[0]
        else:
            multi="MultiPolygon" if "Polygon" in tipos else "MultiLineString"
            coords=[]
            for q in ps: coords += q["coordinates"] if q["type"].startswith("Multi") else [q["coordinates"]]
            f["geometry"]={"type":multi,"coordinates":coords}
        out.append(f)
    gj["features"]=out; json.dump(gj,open(path,"w"),separators=(",",":"),ensure_ascii=False); return len(out)
print("predios limpios:", _limpia(f"{O}/predios.geojson", ("Polygon","MultiPolygon")))
print("red limpia:", _limpia(f"{O}/red_afectada.geojson", ("LineString","MultiLineString")))
for f in os.listdir(O): print(f, round(os.path.getsize(f"{O}/{f}")/1e6,2),"MB")
