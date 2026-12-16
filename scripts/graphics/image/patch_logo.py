"""Reproduce the installed EN-slot startup warning with local Windows Arial.
Consumes one naked stock logo.psb.m extracted from original Steam motion pair.
No other PSB bytes or language atlases change.
"""
import argparse, hashlib
from pathlib import Path
import tempfile
from PIL import Image,ImageDraw,ImageFont,ImageChops
from pack import chunks
from patch_image import invoke

STOCK='4703c95a731d5e94b99a7a5a75e67b68f7520270b67610e1c5e34175e029b7fa'
INSTALLED='6749e9a90ce6e63721bd7b1a3649665d66b985addc80818edb7a88a06d9a7339'

def render(im):
    x=y=1
    draw=ImageDraw.Draw(im)
    box=(240+x,230+y,1680+x,745+y)
    draw.rectangle(box,fill=(0,0,0,255))
    bold=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',84)
    body=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',53)
    title='ВНИМАНИЕ'
    left,_,right,bottom=draw.textbbox((960+x,278+y),title,font=bold,anchor='mm')
    draw.text((960+x,278+y),title,font=bold,anchor='mm',fill=(255,0,0,255))
    draw.line((left,bottom+7,right,bottom+7),width=4,fill='red')
    lines=[
        'Закон строго запрещает распространять эту игру',
        'в интернете без разрешения правообладателя,',
        'а также скачивать её, зная, что она',
        'распространяется незаконно.',
        'Спасибо за понимание и сотрудничество.',
    ]
    for i,line in enumerate(lines):
        draw.text((270+x,376+y+i*64),line,font=body,anchor='lt',fill='white')
    credit=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',40)
    draw.text((960+x,925+y),'Русский перевод: Lavoris-Sec',font=credit,anchor='mm',fill=(168,168,168,255))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for x in ('original','output','tools'):parser.add_argument(x,type=Path)
    a=parser.parse_args()
    source,out,tools=(p.resolve() for p in (a.original,a.output,a.tools))
    if out.exists():raise ValueError('Output exists')
    raw=bytearray(source.read_bytes())
    if hashlib.sha256(raw).hexdigest()!=STOCK:raise ValueError('Unexpected original logo PSB')
    with tempfile.TemporaryDirectory(prefix='goto02-logo-') as name:
        w=Path(name)
        invoke(tools,'PsbDecompile.exe',[source,'-o',w],w)
        png=w/source.name/'logo_trim#002-texture.png'
        image=Image.open(png).convert('RGBA')
        if image.size!=(2048,2048):raise ValueError('Unexpected warning atlas')
        keep=image.copy()
        render(image)
        if ImageChops.difference(keep.getchannel('A'),image.getchannel('A')).getbbox():
            raise ValueError('Warning atlas alpha changed')
        image.save(png)
        encoded=w/'logo-rebuilt-raw.psb'
        invoke(tools,'PsBuild.exe',['-ns','-o',encoded,w/(source.name+'.json')],w)
        target=chunks(raw)[5]
        rebuilt=chunks(encoded.read_bytes())[5]
        if len(target)!=len(rebuilt) or len(target)!=2048**2:raise ValueError('Unexpected DXT5 chunk')
        for row in range(62,237):
            left=16*(row*512+68)
            right=16*(row*512+412)
            target[left:right]=rebuilt[left:right]
    got=hashlib.sha256(raw).hexdigest()
    if got!=INSTALLED:raise ValueError(f'Warning does not match verified build: {got}')
    with out.open('xb') as f:f.write(raw)
    print(got)

if __name__=='__main__':main()
