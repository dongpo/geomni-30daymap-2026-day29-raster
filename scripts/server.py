from pathlib import Path
import json
import rasterio
from pyproj import Transformer
from fastapi import FastAPI,HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from titiler.core.factory import TilerFactory
P=Path(__file__).resolve().parents[1];app=FastAPI(title='Day29 — People and light, Taiwan 2020')
from rio_tiler.errors import TileOutsideBounds
from fastapi.responses import Response
import struct,zlib

def empty_png():
 def chunk(tag,b):return struct.pack('>I',len(b))+tag+b+struct.pack('>I',zlib.crc32(tag+b)&0xffffffff)
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',256,256,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0'*(256*(1+256*4))))+chunk(b'IEND',b'')
@app.exception_handler(TileOutsideBounds)
async def outside_tile(request,exc):return Response(empty_png(),media_type='image/png')
def source():return str(P/'data/portrayal.cog.tif')
app.include_router(TilerFactory(path_dependency=source).router,prefix='/cog')
@app.get('/api/point')
def point(lon:float,lat:float):
 if not 117<lon<123 or not 21<lat<28:raise HTTPException(400,'Outside data extent')
 with rasterio.open(P/'data/values.cog.tif') as s:
  t=Transformer.from_crs(4326,s.crs,always_xy=True);x,y=t.transform(lon,lat);row,col=s.index(x,y)
  if not 0<=row<s.height or not 0<=col<s.width:return {'valid':False}
  a=s.read(window=rasterio.windows.Window(col,row,1,1))[:,0,0]
  if a[0]==s.nodata:return {'valid':False,'reason':'未落在納入比較的陸域格網'}
  b=rasterio.windows.bounds(rasterio.windows.Window(col,row,1,1),s.transform);inv=Transformer.from_crs(s.crs,4326,always_xy=True)
  corners=[list(inv.transform(xx,yy)) for xx,yy in [(b[0],b[1]),(b[2],b[1]),(b[2],b[3]),(b[0],b[3]),(b[0],b[1])]]
  pc=int(a[0]>=100)+int(a[0]>=1000);lc=int(a[1]>=1)+int(a[1]>=10)
  return {'valid':True,'population':float(a[0]),'radiance':float(a[1]),'class_id':1+pc*3+lc,'row':row,'col':col,'corners':corners,'year':2020}
@app.get('/')
def index():return FileResponse(P/('server-index.html' if (P/'server-index.html').exists() else 'index.html'))
@app.get('/DATA-NOTES.txt')
def notes():return FileResponse(P/'DATA-NOTES.txt',media_type='text/plain; charset=utf-8')
app.mount('/vendor',StaticFiles(directory=P/'vendor'),name='vendor')
app.mount('/data',StaticFiles(directory=P/'data'),name='data')
