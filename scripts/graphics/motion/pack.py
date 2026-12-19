from ui import *
import struct
# FreeMote emits unwrapped PSBs when extracting without -a.
def chunks(data):
    assert data[:4]==b'PSB\0'
    offset,length,start=struct.unpack_from('<III',data,24)
    def array(p):
        width=data[p]-12
        assert 1<=width<=4
        count=int.from_bytes(data[p+1:p+1+width],'little')
        p+=width+1
        size=data[p]-12
        assert 1<=size<=4
        return [int.from_bytes(data[p+1+i*size:p+1+(i+1)*size],'little') for i in range(count)]
    return [memoryview(data)[start+x:start+x+l] for x,l in zip(array(offset),array(length),strict=True)]
def prepare():
    shutil.copytree('packed','final')
    folder=Path('final/motion/motion')
    for f in folder.glob('*.m'):
        n=f.name.split('.')[0]
        rows=[r for r in read(root/'motion.json')['labels'] if r['file']==n]
        if not rows:continue
        old=bytearray(f.read_bytes())
        new=(Path('repacked/motion/motion')/f.name).read_bytes()
        original=chunks(old);updated=chunks(new)
        a,b=[read(Path(p)/(f.name+'.json'))['source'] for p in ['base/motion/motion','output/check/motion/motion']]
        for k in {r['source'] for r in rows}:
            t=a[k]['texture'];assert t==b[k]['texture']
            i=int(t['pixel'].split('#')[-1])
            target=original[i];source=updated[i]
            if t['type']=='DXT5':
                # Only touch compressed 4x4 blocks intersecting changed sprites.
                for r in rows:
                    if r["source"] != k: continue
                    x,y,w,h=r['rect']
                    for line in range((y-1)//4,(y+h)//4+1):
                        l=(line*t['width']//4+(x-1)//4)*16
                        u=(line*t['width']//4+(x+w)//4+1)*16
                        target[l:u]=source[l:u]
            else:target[:]=source
        f.write_bytes(new if n=='option' else old)
    shutil.copy('edited/config/config/text.psb.m.json','final/config/config')
    shutil.copy('edited/config/config/text.psb.m.resx.json','final/config/config')
    Path('final/config/config/text.psb.m').unlink()
if __name__=='__main__':prepare()
