"""python ui.py render|verify SOURCE OUTPUT. Requires Pillow and Arial Bold."""
import sys,json,re,hashlib,shutil,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text('utf-8-sig'))
def digest(im):return hashlib.sha256(im.convert('RGBA').tobytes()).hexdigest()
def draw(size,text,style='normal',limit=46):
    w,h=size
    colors=dict(blue='#1548a0',orange='#d65315',red='#d33236',pink='#dc2181',green='#368515',navy='#151642',white='white',guide='white',press='white',tab='white',hint='#44171c',note='#44171c',star='#8c351c')
    c=colors.get(style,'#111528')
    edge=dict(press='#dd1946',tab='#27568a',guide='#161523').get(style,'white')
    stroke=0 if style in ('hint','note','white','plate') else min(5,max(1,h//15))
    lines=text.split('\n')
    for s in range(min(limit,h),6,-1):
        font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',s*3)
        boxes=[font.getbbox(t,stroke_width=stroke*3) for t in lines]
        height=sum(b[3]-b[1] for b in boxes)+(len(lines)-1)*s//2
        if height<=(h-2)*3 and max(b[2]-b[0] for b in boxes)<=(w-2)*3:break
    else:raise ValueError(text)
    im=Image.new('RGBA',(3*w,3*h));d=ImageDraw.Draw(im)
    if style=='plate':d.rectangle((0,0,w*3,h*3),fill='#fffdf8')
    if style=='star':
        d.polygon([(w*(1.5+1.48*(1 if i%2==0 else .6)*math.sin(i*math.pi/5)),h*(1.6-1.55*(1 if i%2==0 else .6)*math.cos(i*math.pi/5))) for i in range(10)],fill='#ffb746' if text.startswith('О') else '#ff7094',outline='white',width=4)
    if style=='tab':d.rounded_rectangle((1,1,w*3-2,h*3-2),h,fill='#34649a',outline='white',width=5)
    y=(h*3-height)//2
    for t,(l,a,r,b) in zip(lines,boxes):
        x=3 if style=='hint' else (w*3-r+l)//2
        d.text((x-l,y-a),t,font=font,fill=c,stroke_width=stroke*3,stroke_fill=edge)
        y+=b-a+s//2
    return im.resize(size,Image.Resampling.LANCZOS),s
def standard_label(row, size):
    name=row["icon"]
    group=row["file"]
    source=row["source"]
    is_menu=(group=="gamemode" and source.startswith("text_en#") and re.match(r"bt_0[0-8]",name))
    is_settings=(group=="option" and source=="text_en" and re.fullmatch(r"tx_a0[1-9].*|tx_b10mainlang",name))
    if not (is_menu or is_settings):
        return None
    scale=3
    w,h=size
    s=35
    font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",s*scale)
    edge=3*scale
    x,y,r,b=font.getbbox(row["text"],stroke_width=edge)
    ink=Image.new("RGBA",(r-x,b-y))
    ImageDraw.Draw(ink).text((-x,-y),row["text"],font=font,fill="#111528",stroke_width=edge,stroke_fill="white")
    ratio=min(1.,(w-2)*scale/ink.width)
    assert ratio>=.76 and ink.height<=(h-2)*scale,(name,ratio,ink.size,size)
    if ratio<1:
        ink=ink.resize((round(ink.width*ratio),ink.height),Image.Resampling.LANCZOS)
    patch=Image.new("RGBA",(w*scale,h*scale))
    baseline=(h*scale+round(s*scale*.72))//2
    py=baseline-(font.getmetrics()[0]-y)
    py=max(scale,min(py,(h-1)*scale-ink.height))
    patch.paste(ink,(scale,py))
    print("standard_label",name,"horizontal",round(ratio,3),"size",s)
    return patch.resize(size,Image.Resampling.LANCZOS),s

def render(src,out):
    if out.exists():raise ValueError('Use fresh destination')
    for part in ('motion','config'):shutil.copytree(src/part,out/part)
    catalog=read(root/'motion.json')
    images={};sizes=[]
    for i,r in enumerate(catalog['labels']):
        folder=out/'motion/motion';name=r['file']+'.psb.m'
        icon=read(folder/(name+'.json'))['source'][r['source']]['icon'][r['icon']]
        x,y,w,h=r['rect']
        assert [round(icon[k]) for k in ('left','top','width','height')]==r['rect']
        path=folder/name/(r['source']+'-texture.png')
        if path not in images:images[path]=Image.open(path).convert('RGBA')
        atlas=images[path]
        if 'region' in r:
            dx,dy,rw,rh=r['region']
            assert 0<=dx<=w-rw and 0<=dy<=h-rh
            x+=dx;y+=dy;w=rw;h=rh
        else:ImageDraw.Draw(atlas).rectangle((x-1,y-1,x+w,y+h),fill=(0,0,0,0))
        patch,s=standard_label(r,(w,h)) or draw((w,h),r['text'],r['style'],37 if r['style']=='hint' else 54)
        sizes.append((s,r['text']))
        if r['icon'].startswith('bt_') and r['file'] in ('gamemode','command'):
            patch=patch.transform(patch.size,Image.Transform.AFFINE,(1,0,patch.getbbox()[0],0,1,0))
        if r['style']=='star' and 'region' in r:
            ImageDraw.Draw(atlas).rectangle((x,y,x+w-1,y+h-1),fill='#e8dfdb')
            atlas.alpha_composite(patch,(x,y))
        else:atlas.paste(patch,(x,y))
        overlays=out/'overlays'
        overlays.mkdir(exist_ok=True)
        patch.save(overlays/f"{r['file']}-{r['icon']}-{i}.png")
    for p,im in images.items():im.save(p)
    p=out/'motion/motion/option.psb.m.json';d=read(p)
    sample,=[v for v in d['motioninfo'] if isinstance(v,dict) and v.get('type')=='text' and v.get('name')=='text']
    sample['text'][0][1]=catalog['sample']
    p.write_text(json.dumps(d,ensure_ascii=False),'utf8')
    p=out/'config/config/text.psb.m.json';d=read(p)
    def tags(t):return sorted(re.findall(r'%+C|%s|\$\{\w+\}',t))
    for k,t in read(root/'config.json').items():
        assert t and tags(d[k][1])==tags(t),k
        d[k][1]=t
    p.write_text(json.dumps(d,ensure_ascii=False),'utf8')
    print(len(images),sorted(sizes)[:12])
if __name__=='__main__' and sys.argv[1]=='render':render(Path(sys.argv[2]),Path(sys.argv[3]))
def verify(src,out):
    for part in ('motion','config','image'):
        folder=src/part/part
        if not folder.exists():continue
        dest=out/part/part
        errors=[];hashes={}
        for p in folder.rglob('*'):
            if not p.is_file() or p.name.endswith('.resx.json'):continue
            q=dest/p.relative_to(folder)
            if p.suffix=='.png':
                with Image.open(p) as a,Image.open(q) as b:
                    hashes[str(p.relative_to(folder))]=[a.size,digest(a),digest(b)]
                    if a.size!=b.size or hashes[str(p.relative_to(folder))][1]!=hashes[str(p.relative_to(folder))][2]:errors.append(str(p))
            elif p.suffix=='.json':
                if read(p)!=read(q):errors.append(str(p))
            elif hashlib.sha256(p.read_bytes()).digest()!=hashlib.sha256(q.read_bytes()).digest():errors.append(str(p))
        (out/(part+'-hashes.json')).write_text(json.dumps(hashes,indent=2),'utf8')
        print(part,len(hashes),len(errors),errors[:5])
        if errors:raise ValueError(part)
if __name__=='__main__' and sys.argv[1]=='verify':verify(Path(sys.argv[2]),Path(sys.argv[3]))
