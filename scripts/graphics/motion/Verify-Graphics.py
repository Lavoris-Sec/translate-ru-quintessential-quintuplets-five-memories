"""Verify the final packed motion pair, including lossy DXT5 atlas regions."""
from pathlib import Path
import json
import subprocess
import sys
from PIL import Image
from ui import read,digest

def verify(work,tools,pair):
    ref = work/'motion-generation'
    check = work/'motion-textures'
    check.mkdir()
    with (check/'unpack.log').open('wb') as log:
        subprocess.run([tools/'PsbDecompile.exe','info-psb','-k','523aad2de7132','-l','131',
                        '-o',check,pair/'motion_info.psb.m','-a'],cwd=check,
                        stdout=log,stderr=subprocess.STDOUT,check=True)
    labels = read(Path(__file__).with_name('motion.json'))['labels']
    results = {}
    groups = sorted({(r['file'],r['source']) for r in labels})
    for name,k in groups:
        rel = Path(name+'.psb.m')
        before,after = ref/'base/motion/motion',check/'motion'
        def source(p):
            return read(p/(rel.name+'.json'))['source'][k]
        original,packed = source(before),source(after)
        expected = dict(original['icon'])
        if name=='main' and k=='text_en':
            active = source(ref/'compact')['icon']
            for slot in ('status_auto2','status_auto2_w','status_skip2','status_skip2_w'):
                expected[slot] = active[slot]
        if expected!=packed['icon']:
            raise ValueError('Sprite coordinates changed: '+name)
        path = rel/(k+'-texture.png')
        a,b = [Image.open(p/path).convert('RGBA') for p in (before,after)]
        if a.size!=b.size:
            raise ValueError(str(path))
        entries = [r for r in labels if (r['file'],r['source'])==(name,k)]
        for row in entries:
            x,y,w,h=row['rect']
            rect=(x,y,x+w,y+h)
            if not b.crop(rect).getbbox() or digest(a.crop(rect))==digest(b.crop(rect)):
                raise ValueError(f"Unchanged or empty sprite {name}/{row['icon']}")
        results[str(path)]=dict(dimensions=b.size,labels=len(entries),before=digest(a),after=digest(b))
    (check/'textures.json').write_text(json.dumps(results,indent=2),'utf8')
    print('Verified',len(labels),'regions in',len(results),'textures')

if __name__=='__main__':
    verify(*(Path(arg).resolve() for arg in sys.argv[1:]))
