from pathlib import Path
import urllib.request,json,hashlib,xml.etree.ElementTree as E
import rasterio
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds,Window
P=Path(__file__).resolve().parents[1]
keys=[x.text for x in E.parse(P/'source/ghsl-list.xml').getroot().iter() if x.tag.endswith('Key')]
k=next(k for k in keys if '/54009/1000m/2020/' in k);url='https://jrc-ghsl.s3.eu-central-1.amazonaws.com/'+k
manifest=[]
f=P/'source/population-2020.tif'
with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif'):
 with rasterio.open(url) as s:
  box=transform_bounds('EPSG:4326',s.crs,118.05,21.8,122.1,26.45,densify_pts=41); w=from_bounds(*box,s.transform);w=Window(int(w.col_off)-2,int(w.row_off)-2,int(w.width)+5,int(w.height)+5)
  a=s.read(1,window=w);p=s.profile;p.update(width=a.shape[1],height=a.shape[0],transform=s.window_transform(w),driver='GTiff',compress='deflate')
  with rasterio.open(f,'w',**p) as dst:dst.write(a,1)
  manifest.append({'name':'GHSL population','year':2020,'url':url,'file':f.name,'source_crs':str(s.crs),'source_resolution':s.res,'source_nodata':s.nodata,'window':list(w.flatten()),'source_bounds':list(s.bounds),'subset_bounds':list(rasterio.windows.bounds(w,s.transform)),'tags':s.tags()})
print('Population subset',a.shape,flush=True)
u='https://zenodo.org/records/17057876/files/nightlights.average_viirs.v21_m_500m_s_20200101_20201231_go_epsg4326_v20250904.tif?download=1';f=P/'source/lights-global-2020.tif'
expected='2e2756b276a293dc4c2932c9ccb1f7e4'
if not f.exists() or hashlib.md5(f.read_bytes()).hexdigest()!=expected:
 tmp=f.with_suffix('.part')
 with urllib.request.urlopen(u,timeout=180) as r, tmp.open('wb') as o:
  while b:=r.read(1024*1024):o.write(b)
 assert hashlib.md5(tmp.read_bytes()).hexdigest()==expected
 tmp.replace(f)
assert hashlib.md5(f.read_bytes()).hexdigest()==expected
with rasterio.open(f) as s:
 print('Light metadata',s.res,s.nodata,s.scales,s.offsets,s.tags(),flush=True)
 w=from_bounds(117.9,21.6,122.3,26.6,s.transform).round_offsets().round_lengths();a=s.read(1,window=w);p=s.profile;p.update(width=a.shape[1],height=a.shape[0],transform=s.window_transform(w),driver='GTiff',compress='deflate')
 with rasterio.open(P/'source/lights-2020.tif','w',**p) as d:d.write(a,1)
 manifest.append({'name':'EOG VIIRS via OpenGeoHub','year':2020,'url':u,'file':f.name,'source_resolution':s.res,'source_crs':str(s.crs),'source_nodata':s.nodata,'scales':s.scales,'offsets':s.offsets,'tags':s.tags(),'subset_shape':a.shape,'subset_range':[float(a.min()),float(a.max())],'md5_verified':True})
for x in manifest:x['sha256']=hashlib.sha256((P/'source'/x['file']).read_bytes()).hexdigest()
(P/'source/manifest.json').write_text(json.dumps(manifest,indent=2));print('DONE',flush=True)
