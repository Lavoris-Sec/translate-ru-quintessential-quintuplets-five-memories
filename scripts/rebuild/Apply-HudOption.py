# Source recipe. Requires a local Steam-extracted bare main PSB and Pillow.
import argparse,hashlib,json,os,re,struct
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
def sha(data): return hashlib.sha256(data).hexdigest()
def active_hud(b,font):
 if b[:8] != b'PSB\0\x03\0\0\0': raise ValueError('Extract a bare PSB v3 main resource first')
 offs,lens,base=struct.unpack_from('<III',b,24)
 def array(p):
  w=b[p]-12
  if not 1<=w<=4: raise ValueError('Unexpected PSB array')
  n=int.from_bytes(b[p+1:p+1+w],'little');p+=w+1
  unit=b[p]-12
  if not 1<=unit<=4 or n>10000 or p+1+n*unit>len(b): raise ValueError('Unexpected PSB table')
  return [int.from_bytes(b[p+1+i*unit:p+1+(i+1)*unit],'little') for i in range(n)]
 a,l=array(offs),array(lens)
 if len(a)!=len(l) or len(a)!=5: raise ValueError('Unexpected PSB texture inventory')
 def tex(k):
  q=base+a[k];sz=l[k]
  if sz!=512*512*4 or q+sz>len(b): raise ValueError('Unexpected main pixel data')
  return q,Image.frombytes('RGBA',(512,512),b[q:q+sz],'raw','BGRA')
 q,i=tex(1)
 _,tw=tex(3)
 if sha(i.tobytes('raw','BGRA'))!='05e1e67edf9e4fed9b8c6d4a3bb5c73fbcfabd3fa16c5b047a4282363ca53f8d' or sha(tw.tobytes('raw','BGRA'))!='52d4cba4c4f8484869bc7479681c036cd1faad08c99f675b04a762324c0b279d':
  raise ValueError('Unsupported original atlas or patch already applied')
 def put(a,s,c,w,h,col,glow=False):
  f=ImageFont.truetype(str(font),160)
  x,y,X,Y=f.getbbox(s)
  m=Image.new('L',(X-x,Y-y));ImageDraw.Draw(m).text((-x,-y),s,font=f,fill=255)
  m=m.resize((w*3,h*3),Image.Resampling.LANCZOS)
  mask=Image.new('L',(w*3+54,h*3+54));mask.paste(m,(27,27))
  l=Image.new('RGBA',mask.size)
  def paint(mask,color):
   n=Image.new('RGBA',mask.size,color);n.putalpha(mask);l.alpha_composite(n)
  if glow:
   paint(mask.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(8)).point(lambda p:min(255,p*1.6)),col)
   paint(mask,'white')
  else:
   paint(mask.filter(ImageFilter.MaxFilter(29)).filter(ImageFilter.GaussianBlur(2)).point(lambda p:p*.86),'#271d1b')
   paint(mask.filter(ImageFilter.MaxFilter(19)),'white');paint(mask,col)
  a.alpha_composite(l.resize((w+18,h+18),Image.Resampling.LANCZOS),(c[0]-w//2-9,c[1]-h//2-9))
 for y,s,col in [(0,'Автосохранение','#6966b2'),(80,'Быстрое сохранение','#61964e')]:
  for x in range(54,335):
   for t in range(6,60):
    if x>min(334,[322,325,327,328,329,330,331,332,332,333][t-6] if t<16 else int(325+t*.51)):continue
    color=(round(155+x*.086),round(233+x*.018),255,191) if not y else (round(154+x*.10),255,round(197+x*.06),191)
    i.putpixel((x,t+y),color)
  for xx in (56,67):
   for yy in range(11 if xx==56 else 17,57,13):
    tmp=Image.new('RGBA',(32,32));ImageDraw.Draw(tmp).ellipse((3,3,28,28),fill='white')
    i.alpha_composite(tmp.resize((7,7),Image.Resampling.LANCZOS),(xx-3,yy+y-3))
  put(i,s,(189,y+33),247,32,col,True)
 for x,y,w,h,t,s,c in [(359,161,147,72,186,'Пропуск','#ff4105'),(1,334,155,70,1,'Авто','#05b8ff')]:
  a=Image.new('RGBA',(w,h))
  flower=tw.crop((440,162,506,230))
  for xx in range(flower.width):
   for yy in range(flower.height):
    R,G,B,A=flower.getpixel((xx,yy))
    if t==1 and R>B+15:flower.putpixel((xx,yy),(max(0,128+B//2),B,R,A))
  a.alpha_composite(flower.resize((54,56),Image.Resampling.LANCZOS),(w-56,7))
  put(a,s,((w-55)//2,h//2),w-69,24 if t==186 else 29,c)
  i.paste(a,(x,y))
 return b[:q]+i.tobytes('raw','BGRA')+b[q+512*512*4:]
def option_sample(text):
 pattern=r'("text"\s*:\s*\[\[\s*"(?:[^"\\]|\\.)*"\s*,\s*)"TEXT SAMPLE HERE"'
 text,n=re.subn(pattern,lambda m:m.group(1)+json.dumps('Пример\nтекста',ensure_ascii=False),text)
 if n!=1: raise ValueError('Expected exactly one stock EN option sample')
 return text
def main():
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument('mode',choices=('shared-hud','option-sample'))
 a.add_argument('src',type=Path);a.add_argument('dest',type=Path)
 a.add_argument('--font',type=Path,default=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/arialbd.ttf')
 x=a.parse_args()
 if x.mode=='shared-hud': data=active_hud(x.src.read_bytes(),x.font)
 else: data=option_sample(x.src.read_text(encoding='utf-8-sig')).encode('utf-8')
 with x.dest.open('xb') as f: f.write(data)
 print(sha(data))
if __name__=='__main__': main()
