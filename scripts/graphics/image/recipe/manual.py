from pack import *
def panel(im,box,color='#fff9f9'):
    ImageDraw.Draw(im).rounded_rectangle(box,30,fill=color,outline='#f4abc2',width=3)
def text(im,box,t,size=35,color='#492339',bold=False):
    x,y,w,h=box
    for s in range(size,18,-1):
        f=ImageFont.truetype('C:/Windows/Fonts/'+('arialbd' if bold else 'arial')+'.ttf',s)
        lines=['']
        for word in t.split():
            test=(lines[-1]+' '+word).strip()
            if f.getlength(test)>w:lines.append(word)
            else:lines[-1]=test
        if len(lines)*s*1.22<=h and max(map(f.getlength,lines))<=w:break
    else:raise ValueError(t)
    dr=ImageDraw.Draw(im)
    for i,line in enumerate(lines):dr.text((x,y+h/2+(i-(len(lines)-1)/2)*s*1.22),line,font=f,anchor='lm',fill=color)
def make(i,lines):
    im=Image.new('RGBA',(1920,1080))
    if i>=14:
        for j in range(len(lines)//2):
            x=410+j*865 if i!=17 else 447
            panel(im,(x,165,x+570,815))
            name,actor=lines[j*2+1].split('|')
            text(im,(x+27,185,525,70),name,44,'#a6245b',True)
            text(im,(x+27,258,520,55),actor,30)
            text(im,(x+27,334,515,450),lines[j*2+2],34)
    else:
        x=985 if i==1 else 0
        im.paste('#fffafb',(x,0,1920,1080))
        dr=ImageDraw.Draw(im)
        dr.rectangle((x,0,1920,12),fill='#e96399')
        text(im,(x+75,30,1550,100),lines[0],62,'#9b2856',True)
        text(im,(1760,30,125,100),f'{i-1:02}',58,'#df6491',True)
        weights=[max(1,len(t)/88) if '|' not in t else max(1,len(t.split('|')[1])/75) for t in lines[1:]]
        unit=min(192,820/sum(weights));y=145
        for j,(t,weight) in enumerate(zip(lines[1:],weights)):
            h=round(unit*weight)
            dr.rounded_rectangle((x+65,y,1855,y+h-5),16,fill='#fbe3ed' if j%2==0 else '#fff2f5')
            if '|' in t:
                a,b=t.split('|')
                split=1430 if i==1 else 657
                text(im,(x+91,y,split-x-105,h-6),a,33,'#982251',True)
                text(im,(split+12,y,1820-split,h-6),b,33,bold=i==1)
            else:text(im,(x+95,y,1720,h-6),t,36,'#492339',len(t)<38)
            y+=h
    im.paste('#fffafb',(0,1000,325,1080))
    if i>1:text(im,(10,1000,145,80),'‹ Назад',32,'#ae265e',True)
    if i<17:text(im,(160,1000,155,80),'Далее ›',32,'#ae265e',True)
    return im
def apply(folder):
    pages=(root/'manual.txt').read_text('utf8').strip().split('\n\n')
    assert len(pages)==17
    for i in range(1,19):
        name=f'man{i:03}_en' if i<=17 else 'operation_pc_en'
        patch=make(i if i<18 else 3,pages[i-1 if i<=17 else 2].splitlines())
        if i==18:patch.paste('#fffafb',(0,990,1920,1080))
        patch.save(root/'overlays'/(name+'.png'))
        file=folder/(name+'.psb.m')
        data=bytearray(file.read_bytes());tex=chunks(data)[-1]
        height=1024 if i==18 else 2048
        assert len(tex)==height*2048*4
        orig=Image.frombytes('RGBA',(2048,height),bytes(tex),'raw','BGRA')
        source=Image.open(Path('pages')/(name+'.psb.m')/(name+'.png')).convert('RGBA')
        if i==18:
            orig=orig.crop((0,0,2048,1080))
            orig.paste(source.crop((0,1024,1920,1080)),(0,1024))
            patch.paste((0,0,0,0),(0,1024,1920,1080))
            patch.save(root/'overlays'/(name+'.png'))
        assert source.size==(1920,1080) and digest(orig.crop((0,0,1920,1080)))==digest(source)
        orig.alpha_composite(patch)
        tex[:]=orig.crop((0,0,2048,height)).tobytes('raw','BGRA')
        file.write_bytes(data)
        Path('expected').mkdir(exist_ok=True)
        orig.crop((0,0,1920,1080)).save(Path('expected')/(name+'.png'))
if __name__=='__main__':apply(Path(sys.argv[1]))
