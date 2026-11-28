from pathlib import Path
import json,subprocess,bisect,hashlib
from PIL import Image,ImageDraw,ImageFont
p=Path(__file__).resolve().parent;rows=json.loads((p/'capture.json').read_text());im=Image.open(p/'frames'/rows[0]['file']);w,h=im.size;outheight=h+64+(h%2)
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Unicode.ttf',22)
ff=Path('work/day07-env/lib/python3.11/site-packages/imageio_ffmpeg/binaries/ffmpeg-macos-aarch64-v9.0').resolve();out=p/'Day29-population-lights-operation-35s.mp4'
pr=subprocess.Popen([str(ff),'-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{outheight}','-r','30','-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
times=[r['t'] for r in rows]
def caption(t):
 if t<4:return '2020，同年同格｜顏色同時表達居住人口與夜間燈光'
 if t<9:return '放大高雄｜紫色重合，暖色與藍色保留兩種分布的差異'
 if t<14:return '點選格子｜原始人數與年度輻亮度，不是即時人流'
 if t<18:return '點選暖色圖例｜人口高、燈光中等的528格'
 if t<23:return '同一地圖查證不同格子｜分類門檻公開，不推論土地使用'
 if t<28:return '點分布圖中的樣本｜回到該格的真實地理位置'
 return '回看臺灣｜人口模型與夜光觀測，兩者不能互相取代'
for i in range(35*30):
 t=i/30;r=rows[max(0,bisect.bisect_right(times,t)-1)];im=Image.open(p/'frames'/r['file']).convert('RGB');can=Image.new('RGB',(w,outheight),'#17394b');can.paste(im,(0,0));ImageDraw.Draw(can).text((24,h+18),caption(t),fill='white',font=font);pr.stdin.write(can.tobytes())
 if i in [30,120,210,300,390,480,630,735,840,1005]:can.save(p/f'preview-{i//30}.png')
pr.stdin.close();assert pr.wait()==0
subprocess.run([str(ff),'-v','error','-i',str(out),'-f','null','-'],check=True)
gaps=[b-a for a,b in zip(times,times[1:])];q={'seconds':35,'resolution':[w,outheight],'original_frame_resolution':[w,h],'encoded_fps':30,'capture_frames':len(rows),'capture_method':'Timestamped actual browser screenshots during CUA UI operations; resampled to 30fps, no map frame synthesis','capture_average_fps':len(rows)/35,'max_capture_gap_s':max(gaps),'audio':'none; map has no audio','aspect_ratio':'original frame retained pixel-for-pixel; added 64px subtitle band','decode':'PASS','sha256':hashlib.sha256(out.read_bytes()).hexdigest()};(p/'qa.json').write_text(json.dumps(q,ensure_ascii=False,indent=2));print(q)
