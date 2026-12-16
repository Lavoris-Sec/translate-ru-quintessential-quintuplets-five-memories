"""Redraw three localized ending badges from the user's clean Steam resources.
Both inputs are raw PSB resources extracted without -a by FreeMote (not MDF).
The typography base is generated first with the adjacent ui.py + standard pack.py.
No textures or fonts accompany this recipe. Writes only the separate output path.
"""
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw, ImageFilter
import argparse, hashlib, math, os, struct
CLEAN="7ba0fc9f707782cf6b3df6b09d722ebf1b8c0ae0662ed310c7a893ef8415c62a"
BASE="3861e8a8169dd6ae12e9a6c9c767aad6d7c8c6805d6ffeb22359df2e9ab0b21b"
REFERENCE="0c5e23957557ad8e645424252d425dd9913dbf2c02bc6e97344a582467de75eb"
RECTS={"guide_clr":(533,741,957,831),"clr_start0":(916,441,979,498),"clr_start1":(660,335,758,437)}
PIXELS=1024**2*4

def sha(data):
 return hashlib.sha256(data).hexdigest()

def extract_atlas(raw):
 if raw[:4]!=bytes((80,83,66,0)): raise ValueError("Expected unwrapped PSB")
 chunk=struct.unpack_from('<8I',raw,8)
 if raw[chunk[4]:chunk[4]+3]!=bytes((13,7,15)): raise ValueError("Unexpected PSB layout")
 off=chunk[6]+int.from_bytes(raw[chunk[4]+18:chunk[4]+21],'little')
 if off!=12174688 or off+PIXELS>len(raw): raise ValueError("Unexpected EN atlas offset")
 return Image.frombytes('RGBA',(1024,1024),raw[off:off+PIXELS],'raw','BGRA'),off

def render(clean,raw,fonts):
 if sha(clean)!=CLEAN or sha(raw)!=BASE: raise ValueError("Unknown stock or typography gamemode PSB")
 original,original_off=extract_atlas(clean)
 atlas,off=extract_atlas(raw)
 if original_off!=off: raise ValueError("Source atlas mismatch")
 S=5
 def ink(txt,fontname,sz,edge,col,ang,maxw):
  font=ImageFont.truetype(str(fonts/(fontname+'.ttf')),int(sz*S))
  w=int(edge*S)
  l,t,r,b=font.getbbox(txt,stroke_width=w)
  im=Image.new('RGBA',(r-l+8,b-t+8))
  ImageDraw.Draw(im).text((4-l,4-t),txt,font=font,fill=col,stroke_width=w,stroke_fill='white')
  im=im.crop(im.getbbox())
  if im.width>maxw*S:im=im.resize((maxw*S,im.height),Image.Resampling.LANCZOS)
  if ang:im=im.rotate(ang,resample=Image.Resampling.BICUBIC,expand=True)
  return im
 def place(im,patch,cx,cy,shadow=False):
  layer=Image.new('RGBA',(im.width*S,im.height*S))
  xy=(round(cx*S-patch.width/2),round(cy*S-patch.height/2))
  if shadow:
   sh=Image.new('RGBA',patch.size,(53,15,12,255));sh.putalpha(patch.getchannel('A').point(lambda a:a*.52))
   layer.alpha_composite(sh,(xy[0]+S,xy[1]+int(1.4*S)));layer=layer.filter(ImageFilter.GaussianBlur(.9*S))
  layer.alpha_composite(patch,xy)
  im.alpha_composite(layer.resize(im.size,Image.Resampling.LANCZOS))
 def tile(x,y):return plate.getpixel((round(x+17.6*math.ceil((185-x)/17.6)),y))
 def band(im,good,small):
  # Reconstruct the narrow print band across each star, leaving the original tips, outer frame, sparkles and lower ornament as supplied.
  if small and good:cx,cy,rect,span=254,48,(230,34,281,60),45
  elif small:cx,cy,rect,span=45,46,(20,36,72,56),38
  elif good:cx,cy,rect,span=45,49,(11,34,83,67),59
  else:cx,cy,rect,span=31,30,(0,15,63,45),52
  l,t,r,b=rect
  tmp=Image.new('RGBA',((r-l)*S,(b-t)*S))
  if small and good:pts=[(35,25),(39,25),(49,14.4),(58,17.4)]
  elif small:pts=[(36,20),(39,20),(46,12),(55,14.5)]
  elif good:pts=[(35,34),(40,34),(53,20.2),(66,24.5)]
  else:pts=[(15,26),(21,26),(31,16),(44,20)]
  for yy in range(tmp.height):
   y=t+yy/S
   n=next(((ya,wa,yb,wb) for (ya,wa),(yb,wb) in zip(pts,pts[1:]) if ya<=y<yb),None)
   for xx in range(tmp.width):
    x=l+xx/S
    u=(x-cx)/span; v=(y-cy)/span+.09*u
    if n is None or v<-.205 or v>.267:
     c=im.getpixel((int(x),int(y)))
    else:
     ya,wa,yb,wb=n;dist=wa+(wb-wa)*(y-ya)/(yb-ya)-abs(x-cx)
     if dist<0:
      c=tile(int(x),int(y)) if small else (0,0,0,0)
      if good and not small and x>75:
       glow=math.exp(-((x-79)/3)**2-((y-53)/6)**2)
       c=(255,250,241,int(255*glow))
     elif dist<(2 if small else 2.8):c=(46,29,25,255)
     elif dist<(4 if small else 5.2):c=(255,250,242,255)
     else:
      shade=max(0,min(1,.50+v*1.6+u*.58))
      a,z=((255,253,223),(255,70,39)) if good else ((255,253,132),(255,178,70))
      c=tuple(round(q+(w-q)*shade) for q,w in zip(a,z))+(255,)
    tmp.putpixel((xx,yy),c)
  im.paste(tmp.resize((r-l,b-t),Image.Resampling.LANCZOS),(l,t))
  patch=ink('Хор.' if good else 'Обыч.','arialbd', (17 if good else 14) if small else (25 if good else 18),2.1 if small else 2.8,'#ea4278' if good else '#77421c',6,(51 if good else 46) if small else (72 if good else 59))
  place(im,patch,cx,cy,True)

 for name,box in RECTS.items():
  im=original.crop(box)
  if name=='guide_clr':
   plate=im.copy()
   for a,b in [(81,181),(300,397)]:
    for j in range(19,75):
     for i in range(a,b):im.putpixel((i,j),tile(i,j))
   for i,word in enumerate(('Обычная','Хорошая')):
    for ty,cy in [(word,33),('концовка',58)]:
     place(im,ink(ty,'seguisb',25,2.7,'#431616',0,119 if not i else 111),141 if not i else 349,cy)
   band(im,False,True)
   band(im,True,True)
  else:
   band(im,name=='clr_start1',False)
  atlas.paste(im,box[:2])
 candidate=bytearray(raw)
 b=atlas.tobytes('raw','BGRA')
 for x,y,r,last in RECTS.values():
  for row in range(y,last):
   l=(row*1024+x)*4
   h=l+(r-x)*4
   candidate[off+l:off+h]=b[l:h]
 if sha(candidate)!=REFERENCE: raise ValueError("Ending render differs from tested build: check pinned Pillow and Windows fonts")
 return candidate

def main():
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument("clean",type=Path,help="Raw stock gamemode.psb.m")
 a.add_argument("base",type=Path,help="Raw gamemode.psb.m produced by the typography renderer")
 a.add_argument("output",type=Path)
 a.add_argument("--fonts",type=Path,default=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts")
 p=a.parse_args()
 data=render(p.clean.read_bytes(),p.base.read_bytes(),p.fonts)
 with p.output.open("xb") as f:f.write(data)
 print(sha(data))

if __name__=="__main__":main()
