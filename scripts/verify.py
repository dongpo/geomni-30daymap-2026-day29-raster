from pathlib import Path
import json,urllib.request,time
import numpy as np,rasterio
P=Path(__file__).resolve().parents[1];out={}
with rasterio.open(P/'source/population-2020.tif') as s:original=s.read(1)
with rasterio.open(P/'data/values.cog.tif') as s:
 pop,light=s.read();valid=pop!=s.nodata
 assert np.array_equal(original[valid],pop[valid]);out['population_original_values_unchanged']=int(valid.sum())
 assert np.all(light[valid]>=0)
with rasterio.open(P/'data/classes.cog.tif') as s:
 a=s.read(1);computed=1+np.digitize(pop,[100,1000])*3+np.digitize(light,[1,10]);assert np.all(a[valid]==computed[valid]);out['all_classifications_checked']=int(valid.sum())
for kind in ['values','classes','portrayal']:
 with rasterio.open(P/f'data/{kind}.cog.tif') as s:assert s.tags(ns='IMAGE_STRUCTURE')['LAYOUT']=='COG';out[kind]={'layout':'COG','overviews':s.overviews(1)}
for path in ['/cog/info','/cog/tiles/WebMercatorQuad/7/107/55.png?resampling=nearest','/api/point?lon=121.565&lat=25.033','/api/point?lon=121.23&lat=25.08']:
 st=time.perf_counter()
 with urllib.request.urlopen('http://127.0.0.1:8798'+path) as r:
  b=r.read();assert r.status==200;out[path]={'status':r.status,'bytes':len(b),'seconds':time.perf_counter()-st}
  if '/point?' in path:out[path]['result']=json.loads(b)
(P/'evidence/qa.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
