from pathlib import Path
import os,json,hashlib,time
import numpy as np
import rasterio
from rasterio.warp import reproject,Resampling,transform_geom
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from rasterio.shutil import copy as cogcopy
from pyproj import Transformer
os.environ['PROJ_DATA']=str(Path(rasterio.__file__).parent/'proj_data')
import mapnik
P=Path(__file__).resolve().parents[1];D=P/'data';start=time.perf_counter()
f=P/'source/lights-global-2020.tif'
assert hashlib.md5(f.read_bytes()).hexdigest()=='2e2756b276a293dc4c2932c9ccb1f7e4','Incomplete or changed source'
with rasterio.open(f) as s:
 w=from_bounds(117.9,21.6,122.3,26.6,s.transform).round_offsets().round_lengths();raw=s.read(1,window=w);lt=s.window_transform(w);lc=s.crs;ln=s.nodata
 meta={'resolution_degrees':s.res,'crs':str(s.crs),'nodata':ln,'dtype':str(raw.dtype),'scales':s.scales,'offsets':s.offsets,'tags':s.tags(),'minmax':[float(raw.min()),float(raw.max())]}
 p=s.profile;p.update(width=raw.shape[1],height=raw.shape[0],transform=lt,driver='GTiff',compress='deflate')
 with rasterio.open(P/'source/lights-2020.tif','w',**p) as d:d.write(raw,1)
with rasterio.open(P/'source/population-2020.tif') as s:
 pop=s.read(1);tf=s.transform;crs=s.crs;bounds=s.bounds;pn=s.nodata;H,W=pop.shape
county_file=P/'source/counties.geojson'
counties=json.loads(county_file.read_text())
(P/'source/counties.geojson').write_text(json.dumps(counties,ensure_ascii=False))
geoms=[transform_geom(4326,crs,f['geometry']) for f in counties['features']]
land=geometry_mask(geoms,pop.shape,tf,invert=True,all_touched=True)
# Author specifies integer 0..2000 encoding of radiance 0..200.
light=np.full(pop.shape,-9999,dtype='float32');v=raw.astype('float32')/10;v[raw==ln]=-9999
reproject(v,light,src_transform=lt,src_crs=lc,src_nodata=-9999,dst_transform=tf,dst_crs=crs,dst_nodata=-9999,resampling=Resampling.average)
valid=land&(pop!=pn)&(light!=-9999)&np.isfinite(pop)&np.isfinite(light)
# Fixed, interpretable bins; no claim these are official urban thresholds.
pc=np.digitize(pop,[100,1000]);lc=np.digitize(light,[1,10]);code=np.where(valid,1+pc*3+lc,0).astype('uint8')
# Rows population low->high; columns radiance low->high.
code[land&~valid]=10
colors=['#dce2e5','#94c7e1','#187fc0','#ebc5a2','#a9a6bc','#448caf','#ee792d','#d4865b','#713e91']
def write(a,f,nodata):
 if a.ndim==2:a=a[None,:,:]
 with rasterio.open(f,'w',driver='GTiff',width=W,height=H,count=a.shape[0],dtype=a.dtype,crs=crs,transform=tf,nodata=nodata,compress='deflate',tiled=True) as d:d.write(a)
def cog(src,dst):cogcopy(src,dst,driver='COG',compress='DEFLATE',blocksize=256,overview_resampling='NEAREST')
write(code,D/'classes.tif',0);cog(D/'classes.tif',D/'classes.cog.tif')
vals=np.stack([np.where(valid,pop,-9999),np.where(valid,light,-9999)]).astype('float64');write(vals,D/'values.tif',-9999);cog(D/'values.tif',D/'values.cog.tif')
srs='+proj=moll +lon_0=0 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs'
stops=''.join(f'<stop value="{i+1}" color="{c}"/>' for i,c in enumerate(colors))+'<stop value="10" color="#858b91"/>'
xml=f'''<Map srs="{srs}"><Style name="bivariate"><Rule><RasterSymbolizer scaling="near"><RasterColorizer default-mode="exact" default-color="transparent">{stops}</RasterColorizer></RasterSymbolizer></Rule></Style><Layer name="2020 population and radiance" srs="{srs}"><StyleName>bivariate</StyleName><Datasource><Parameter name="type">gdal</Parameter><Parameter name="file">{D/'classes.cog.tif'}</Parameter><Parameter name="band">1</Parameter></Datasource></Layer></Map>'''
(P/'scripts/style.xml').write_text(xml)
m=mapnik.Map(W,H);mapnik.load_map_from_string(m,xml);m.zoom_to_box(mapnik.Box2d(*bounds));im=mapnik.Image(W,H);mapnik.render(m,im)
rgba=np.frombuffer(im.to_string(),dtype='uint8').reshape(H,W,4);write(rgba.transpose(2,0,1),D/'portrayal.tif',None)
with rasterio.open(D/'portrayal.tif','r+') as d:d.colorinterp=(rasterio.enums.ColorInterp.red,rasterio.enums.ColorInterp.green,rasterio.enums.ColorInterp.blue,rasterio.enums.ColorInterp.alpha)
cog(D/'portrayal.tif',D/'portrayal.cog.tif')
assert np.all(rgba[code==0,3]==0)
for i,c in enumerate(colors):
 expected=np.array([int(c[j:j+2],16) for j in [1,3,5]])
 assert np.all(rgba[code==i+1,:3]==expected),(i,np.unique(rgba[code==i+1,:3],axis=0))
y,x=np.where(valid);tr=Transformer.from_crs(crs,4326,always_xy=True);lon,lat=tr.transform(tf.c+(x+.5)*1000,tf.f-(y+.5)*1000)
cells=[[round(float(lo),5),round(float(la),5),round(float(p),2),round(float(l),3),int(c),int(r),int(col)] for lo,la,p,l,c,r,col in zip(lon,lat,pop[valid],light[valid],code[valid],y,x)]
summary={'year':2020,'grid_m':1000,'shape':[H,W],'crs':str(crs),'colors':colors,'thresholds':{'population':[100,1000],'radiance':[1,10]},'valid_cells':int(valid.sum()),'land_touched_cells':int(land.sum()),'missing_population_cells':int((land&(pop==pn)).sum()),'missing_light_cells':int((land&(light==-9999)).sum()),'classes':[int((code==i).sum()) for i in range(1,10)],'population_sum_in_selected_cells':float(pop[valid].sum(dtype='float64')),'population_quantiles':np.percentile(pop[valid],[0,25,50,75,90,99,100]).tolist(),'radiance_quantiles':np.percentile(light[valid],[0,25,50,75,90,99,100]).tolist(),'source_light':meta,'seconds':time.perf_counter()-start,'mapnik':mapnik.version_string(),'rasterio':rasterio.__version__,'transform':list(tf)[:6]}
(D/'cells.json').write_text(json.dumps(cells,separators=(',',':')))
(D/'summary.json').write_text(json.dumps(summary,indent=2));(D/'counties.geojson').write_text(json.dumps(counties,ensure_ascii=False,separators=(',',':')))
(P/'evidence/build.json').write_text(json.dumps(summary,indent=2))
manifest=[]
for f in (P/'source').glob('*'):
 if f.is_file():manifest.append({'file':f.name,'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
(P/'source/checksums.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(summary,indent=2))
