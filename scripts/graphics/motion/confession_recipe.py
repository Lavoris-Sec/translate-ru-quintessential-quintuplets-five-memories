from pathlib import Path
import numpy as np, cv2, json, hashlib, subprocess, shutil, struct
from PIL import Image,ImageFont,ImageDraw
def digest(data):return hashlib.sha256(data).hexdigest().upper()
def read(p):return json.loads(p.read_text('utf-8-sig'))
def rect(a):return tuple(int(a[k]) for k in ('left','top','width','height'))
def chunks(data):
 offset,length,start=struct.unpack_from('<III',data,24)
 def array(p):
  width=data[p]-12
  assert 1<=width<=4
  count=int.from_bytes(data[p+1:p+1+width],'little')
  p+=width+1
  size=data[p]-12
  return [int.from_bytes(data[p+1+i*size:p+1+(i+1)*size],'little') for i in range(count)]
 return [memoryview(data)[start+x:start+x+l] for x,l in zip(array(offset),array(length),strict=True)]


def label(geo,word,c1,c2,mode, font_dir, roses=None):
 x,y,w,h=rect(geo); ox=geo['originX'];oy=geo['originY'];s=3
 top,sz,avail,edge,white,brown,face={
 'scene':(108,105,910,1.3,6,5,'trebuc'),
 'head':(41,59,642,0.7,5,4,'trebuc'),
 'red':(38,32,216,1.3,4,3,'trebuc'),
 'name':(25,35,w-28,1.15,4,3.8,'trebuc')
 }[mode]
 font=ImageFont.truetype(str(font_dir/(face+'.ttf')),sz*s)
 glyph=Image.new('L',(s*w*3,s*h*2))
 ImageDraw.Draw(glyph).text((s*5,s*4),word,font=font,fill=255,anchor='lt')
 glyph=glyph.crop(glyph.getbbox())
 cap={'scene':111,'head':57,'red':34,'name':30}[mode]
 if mode in ('scene','head','red'):
  width=avail; height=cap
 else:
  height=min(cap,round(glyph.height/s)); width=min(round(glyph.width/s*1.08),avail)
 ink=Image.new('L',(s*w,s*h))
 ink.paste(glyph.resize((width*s,height*s),Image.Resampling.LANCZOS),(round((ox-width/2)*s),round((top-height/2)*s)))
 u=np.array(ink); inside=(u>127).astype(np.uint8)
 dist=(cv2.distanceTransform(1-inside,cv2.DIST_L2,5)-cv2.distanceTransform(inside,cv2.DIST_L2,5))/s
 yy,xx=np.ogrid[:h*s,:w*s];xx=xx/s;yy=yy/s
 out=Image.new('RGBA',(s*w,s*h))
 def coat(color,alpha):
  a=np.clip(alpha*255,0,255).astype('uint8')
  rgb=np.broadcast_to(color,(*a.shape,3)).astype(np.uint8)
  out.alpha_composite(Image.fromarray(np.dstack((rgb,a))))
 def layer(color,r):
  coat(color,np.clip(.5+(r-dist)*s,0,1))
 def grad(lo,hi):return np.array(lo)+(np.array(hi)-lo)*np.clip((yy-top+height/2)/height,0,1)[...,None]
 z=edge+white+brown
 if mode=='scene':
  d=np.minimum(np.abs(xx%16-8)+np.abs(yy%16-8),np.abs((xx+8)%16-8)+np.abs((yy+8)%16-8))
  dot=np.clip((4.10-d)*s+.5,0,1)
  outer=cv2.dilate(inside,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(s*72+1,s*72+1)))
  coat((255,255,255),dot*outer)
  coat((32,14,9),cv2.GaussianBlur((dist<z+2).astype('float32'),(0,0),s*2)*.9)
  layer((55,25,9),z+1)
  layer((142,70,23),z)
  layer((217,145,67),z-2)
 else:
  layer(grad((133,76,15),(199,130,35)) if mode=='head' else grad((129,72,5),(199,124,10)) if mode=='name' and word!='Не признаваться' else (86,40,4),z)
 layer((255,255,255),edge+white)
 layer(grad(c1,c2),edge)
 if mode=='scene':
  dot=((xx%18-9)**2+(yy%18-9)**2)**.5
  rad=np.clip((yy-top+55)/15,0,6.6)
  coat((220,114,252),np.clip(.5+(rad-dot)*s,0,1)*np.clip(.5+(edge-dist)*s,0,1))
 result=out.resize((w,h),Image.Resampling.LANCZOS)
 if mode=='red':
  flowers=roses
  art=np.array(flowers)
  r,g,b,a=np.moveaxis(art,-1,0); cy,cx=np.ogrid[:76,:361]
  art[(cx>=74)&(cx<287)|((cx>=64)&(cx<298)&(cy<48))|(cy<17),3]=0
  art[:,:,3]=(art[:,:,3]*np.clip((np.abs(cx-180)-106)/10,0,1)).astype(np.uint8)
  floral=Image.fromarray(art).resize((w,h),Image.Resampling.LANCZOS)
  floral.alpha_composite(result);result=floral
 bbox=result.getchannel('A').point(lambda t:255 if t>110 else 0).getbbox()
 assert bbox and abs((bbox[0]+bbox[2])/2-ox)<=1, (word,bbox)
 return result

import os, tempfile

# Microsoft Windows Trebuchet MS is used from the machine. Game art and
# original atlas coordinates are read only from the caller's own clean PSBs.
KEYS = ('kokuhaku','scenemove')
SUPPORTED = {
 'kokuhaku': '3106218E1882721F62AA9905FFAF4CDC1FBCA9E1CDC8B7B5404DBDB96C924B18',
 'scenemove': '4BC2DEC7EB49663156EA28A2BE67D5092E5099B1ACCFDBBB99AC4268D82AB2E2',
}
NAMES = ['Итика Накано','Нино Накано','Мику Накано','Ёцуба Накано','Ицуки Накано','Не признаваться']
COLORS = [((255,191,0),(255,145,1)),((177,76,177),(108,39,120)),((0,160,250),(0,86,199)),((143,199,0),(78,157,0)),((248,34,32),(198,0,0)),((50,48,44),(125,125,124))]

def _run(*a,cwd):
    r=subprocess.run([str(x) for x in a],cwd=cwd,check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    return r.stdout

def apply(raw_bytes, key, workdir, freemote_path, font_dir=None):
    """Return one patched stock unwrapped PSB. Uses temporary files only."""
    if key not in KEYS or raw_bytes[:4]!=b'PSB\0':
        raise ValueError(f'Unsupported raw motion resource: {key}')
    if digest(raw_bytes)!=SUPPORTED[key]:
        raise ValueError(f'{key}: clean input resource SHA-256 does not match verified build')
    tools=Path(freemote_path).resolve(strict=True)
    font_dir=Path(font_dir or Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts')
    labelkeys={'title_kokuhaku00'} if key=='scenemove' else {'title_tx_kokuhaku','tx_aite',*(f'tx_name{i}' for i in range(1,7))}
    d=Path(workdir).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix=f'goto02-{key}-',dir=d) as p:
        p=Path(p); f=p/(key+'.psb'); f.write_bytes(raw_bytes)
        _run(tools/'PsbDecompile.exe',f,cwd=p)
        doc=f.with_suffix('.json')
        source=read(doc)['source']
        def atlas(lang):
            # FreeMote chooses the resource folder from the exact archive member name.
            return f.parent/f.stem/f'text_{lang}-texture.png'
        en=source['text_en']; tex=en['texture']; icons=en['icon']
        edited=bytearray(raw_bytes); idx=int(tex['pixel'].split('#')[-1])
        buf=chunks(edited)[idx]
        image=Image.open(atlas('en')).convert('RGBA')
        if key=='kokuhaku':
            x,y,w,h=rect(source['text_jp']['icon']['tx_aite'])
            roses=Image.open(atlas('jp')).convert('RGBA').crop((x,y,x+w,y+h))
            assert roses.size==(361,76)
        else:
            roses=None
        assert labelkeys.issubset(icons)
        for tag in sorted(labelkeys):
            geo=icons[tag]
            x,y,w,h=rect(geo)
            if tag=='title_kokuhaku00': im=label(geo,'Кому признаться?',(0,138,255),(150,187,255),'scene',font_dir)
            elif tag=='title_tx_kokuhaku': im=label(geo,'Кому признаться?',(215,67,0),(239,134,85),'head',font_dir)
            elif tag=='tx_aite': im=label(geo,'Твой выбор',(253,0,0),(239,23,26),'red',font_dir,roses)
            else:
                i=int(tag[-1])-1
                im=label(geo,NAMES[i],*COLORS[i],'name',font_dir)
            image.paste(im,(x,y))
        if key=='kokuhaku':
            assert tex['type']=='DXT5' and tex['width']==1024 and len(buf)==262144
            image.save(atlas('en'))
            _run(tools/'PsBuild.exe','-nr','-ns','-o',p/'reencoded.psb',doc,cwd=p)
            packed=p/'reencoded.psb'
            if not packed.is_file() or packed.stat().st_size==0:
                raise RuntimeError(f'FreeMote did not emit {packed.name}')
            repl=chunks(packed.read_bytes())[idx]
            assert len(repl)==len(buf)
            for tag in labelkeys:
                x,y,w,h=rect(icons[tag])
                for line in range(y//4,(y+h+3)//4):
                    a=(line*256+x//4)*16; b=(line*256+(x+w+3)//4)*16
                    buf[a:b]=repl[a:b]
        else:
            assert tex['type']=='RGBA8' and tex['width']==2048 and image.size==(2048,2048)
            assert Image.open(atlas('en')).convert('RGBA').tobytes('raw','BGRA')==buf
            patch=image.tobytes('raw','BGRA')
            x,y,w,h=rect(icons['title_kokuhaku00'])
            for row in range(y,y+h):
                a=(row*2048+x)*4; b=a+w*4
                buf[a:b]=patch[a:b]
        assert edited!=raw_bytes
        return bytes(edited)
