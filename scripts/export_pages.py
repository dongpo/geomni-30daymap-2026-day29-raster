from pathlib import Path
import concurrent.futures,json,math,time,urllib.request,hashlib,shutil
import rasterio
import argparse
P=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--output',default=str(P/'pages-export'));ap.add_argument('--server',default='http://127.0.0.1:8798');args=ap.parse_args()
Q=Path(args.output).resolve();(Q/'data').mkdir(parents=True,exist_ok=True);(Q/'evidence').mkdir(exist_ok=True);start=time.perf_counter()
cells=json.loads((P/'data/cells.json').read_text());tiles=set()
# Tile cover from all land-intersecting grid extents, including missing cells and edge corners.
from pyproj import Transformer
with rasterio.open(P/'data/classes.cog.tif') as s:
 import numpy as np
 yy,xx=np.where(s.read(1)>0);t=s.transform;tr=Transformer.from_crs(s.crs,4326,always_xy=True)
 for dx,dy in [(0,0),(1,0),(0,1),(1,1)]:
  lon,lat=tr.transform(t.c+(xx+dx)*1000,t.f-(yy+dy)*1000)
  for z in range(6,12):
   n=2**z
   for lo,la in zip(lon,lat):tiles.add((z,int((lo+180)/360*n),int((1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*n)))
# Add neighbors so any footprint-edge tile is represented; transparent tiles are tiny.
base=list(tiles)
for z,x,y in base:
 for dx in [-1,0,1]:
  for dy in [-1,0,1]:tiles.add((z,x+dx,y+dy))
for z in range(6,12):
 current=[t for t in tiles if t[0]==z]
 for x in range(min(t[1] for t in current),max(t[1] for t in current)+1):
  for y in range(min(t[2] for t in current),max(t[2] for t in current)+1):tiles.add((z,x,y))
def get(t):
 z,x,y=t;f=Q/f'tiles/{z}/{x}/{y}.png';f.parent.mkdir(parents=True,exist_ok=True)
 if not f.exists():
  url=f'{args.server}/cog/tiles/WebMercatorQuad/{z}/{x}/{y}.png?resampling=nearest'
  for attempt in range(3):
   try:
    with urllib.request.urlopen(url,timeout=30) as r:b=r.read()
    assert b[:8]==b'\x89PNG\r\n\x1a\n';f.write_bytes(b);break
   except Exception:
    if attempt==2:raise
    time.sleep(.3)
 return {'tile':list(t),'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(get,sorted(tiles)))
# Full-precision point queries preserve the source COG's double values.
with rasterio.open(P/'data/values.cog.tif') as s:
 a=s.read()
 for c in cells:c[2]=float(a[0,c[5],c[6]]);c[3]=float(a[1,c[5],c[6]])
(Q/'data/cells.json').write_text(json.dumps(cells,separators=(',',':')))
report={'tile_count':len(rows),'zooms':[6,11],'source':'Actual local TiTiler HTTP PNG responses from Mapnik portrayal COG; no alternative renderer','bytes':sum(r['bytes'] for r in rows),'seconds':time.perf_counter()-start,'tiles':rows}
(Q/'evidence/pages-export.json').write_text(json.dumps(report,indent=2));(P/'evidence/pages-export.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='tiles'})
