import hashlib,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from pack import chunks
src,dst=map(Path,sys.argv[1:])
raw=src.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='8fb39a1e4fc88393dc2975938fd2d310af06e66b8f46507a0ba4baf9cbc84bd7'
assert not dst.exists()
data=bytearray(raw)
a,c=chunks(data)
assert len(a)==2048*64*2 and len(c)==2048*1024*4
im=Image.frombytes('RGBA',(2048,1024),bytes(c),'raw','BGRA')
draw=ImageDraw.Draw(im)
box=(240,230,1680,745)
draw.rectangle(box,fill=(0,0,0,255))
bold=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',84)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',53)
title='ВНИМАНИЕ'
body=[
'Закон строго запрещает распространять эту игру',
'в интернете без разрешения правообладателя,',
'а также скачивать её, зная, что она',
'распространяется незаконно.',
'Спасибо за понимание и сотрудничество.']
x,_,r,b=draw.textbbox((960,278),title,font=bold,anchor='mm')
draw.text((960,278),title,font=bold,anchor='mm',fill=(255,0,0,255))
draw.line((x,b+7,r,b+7),width=4,fill='red')
for i,line in enumerate(body):
    y=376+i*64
    l,t,r,b=draw.textbbox((270,y),line,font=font,anchor='lt')
    assert l>=box[0] and t>=box[1] and r<=box[2] and b<=box[3]
    draw.text((270,y),line,font=font,anchor='lt',fill='white')
font2=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',40)
credit='Русский перевод: Lavoris-Sec'
left,top,right,bottom=draw.textbbox((960,925),credit,font=font2,anchor='mm')
assert 300<=left<right<=1620 and 850<=top<bottom<=980
draw.text((960,925),credit,font=font2,anchor='mm',fill=(168,168,168,255))
c[:]=im.tobytes('raw','BGRA')
assert bytes(a)==bytes(chunks(raw)[0])
with dst.open('xb') as f:f.write(data)
