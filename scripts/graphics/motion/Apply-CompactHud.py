"""Reconstruct the compact HUD from user-local stock main assets, no bundled art."""
import argparse, json, os, shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

def build(source, dest, font):
 if source.resolve()==dest.resolve() or dest.exists(): raise ValueError('Use fresh output')
 d=json.loads((source/'main.psb.m.json').read_text(encoding='utf-8-sig'))
 en=d['source']['text_en']; jp=d['source']['text_jp']
 if en['texture']['truncated_height']!=332 or 'status_skip2' in en['icon']: raise ValueError('Requires stock HUD metadata')
 for k,x,y in [('status_auto2',1,336),('status_skip2',186,336),('status_auto2_w',1,412),('status_skip2_w',186,412)]:
  en['icon'][k]={**jp['icon'][k],'left':float(x),'top':float(y)}
 en['texture']['truncated_height']=487
 atl=Image.new('RGBA',(512,512))
 stock=Image.open(source/'main.psb.m/text_jp-texture.png').convert('RGBA')
 def sprite(k):
  v=en['icon'][k];return tuple(int(v[t]) for t in ('left','top','width','height'))
 def label(im,text,c,maxpx,available,fill='white',border='#244c73',stroke=1):
  canvas=ImageDraw.Draw(im)
  for n in range(maxpx,7,-1):
   f=ImageFont.truetype(str(font),n*3)
   box=f.getbbox(text,stroke_width=stroke*3)
   if box[2]-box[0]<=available*3:break
  l,t,r,b=box;x,y=c
  canvas.text((x*3-(r+l)//2,y*3-(b+t)//2),text,font=f,fill=fill,stroke_width=stroke*3,stroke_fill=border)
 def capsule(k,lines,size):
  x,y,w,h=sprite(k)
  im=Image.new('RGBA',(w*3,h*3))
  dr=ImageDraw.Draw(im)
  dr.rounded_rectangle((2,2,w*3-3,h*3-3),radius=min(85,h),fill='#335d89',outline='#eaf4fb',width=4)
  dr.rounded_rectangle((8,8,w*3-9,h*3-9),radius=min(80,h-7),outline='#8ca9c8',width=2)
  for title,cy in lines: label(im,title,(w//2,cy),size,w-15,stroke=2)
  atl.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
 for k,text,size in [('autosave','Автосохранение',46),('quicksave','Быстрое сохранение',43),('win_help','Меню',42),('status_skip','Пропуск',35),('status_auto','Авто',43)]:
  capsule(k,[(text,sprite(k)[3]//2)],size)
 capsule('next',[('Далее',23)],42)
 capsule('next2',[('Прочитано',15),('Далее',38)],25)
 def scaled_crop(k,cut=None):
  v=jp['icon'][k]; x,y,w,h=(int(v[t]) for t in ('left','top','width','height'))
  if cut:return stock.crop(tuple(x+q if n%2==0 else y+q for n,q in enumerate(cut)))
  return stock.crop((x,y,x+w,y+h))
 for k,text,color,bg in [('status_auto2','Авто','#05b8ff','#bff584'),('status_skip2','Пропуск','#ff430c','#f5a8e2')]:
  x,y,w,h=sprite(k)
  src='status_auto' if k=='status_auto2' else 'status_skip'
  j=jp['icon'][src]
  flower=scaled_crop(src,(89,2,j['width'],j['height']-1))
  plate=Image.new('RGBA',(w*3,h*3))
  pd=ImageDraw.Draw(plate)
  pd.rounded_rectangle((9,54,w*3-15,h*3-15),radius=33,fill=bg)
  for xx in range(w*3-165,w*3-20,14):
   for yy in range(84,h*3-22,14):
    pd.ellipse((xx,yy,xx+7,yy+7),fill='#ffffff80')
  plate.alpha_composite(flower.resize((165,177),Image.Resampling.LANCZOS),(w*3-192,9))
  label(plate,text,(57,41),36,103,fill=color,border='white',stroke=3)
  sp=plate.resize((w,h),Image.Resampling.LANCZOS); atl.paste(sp,(x,y))
  gx,gy,gw,gh=sprite(k+'_w')
  white=Image.new('RGBA',(gw,gh),'white');m=Image.new('L',(gw,gh))
  m.paste(sp.getchannel('A'),(0,0));white.putalpha(m.filter(ImageFilter.MaxFilter(3)))
  atl.paste(white,(gx,gy))
 dest.mkdir(parents=False)
 for n in ('main.psb.m.resx.json','main.psb.m'):
  p=source/n
  if p.is_dir(): shutil.copytree(p,dest/n)
  else: shutil.copyfile(p,dest/n)
 atl.save(dest/'main.psb.m/text_en-texture.png')
 (dest/'main.psb.m.json').write_text(json.dumps(d,ensure_ascii=False),encoding='utf-8')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('stock_decompile',type=Path);p.add_argument('staging_out',type=Path)
 p.add_argument('--font',type=Path,default=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/arialbd.ttf')
 a=p.parse_args();build(a.stock_decompile,a.staging_out,a.font)
