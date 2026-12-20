"""Narrow advances within words on two opening lines. Keep plain search/speech fields."""
from pathlib import Path
import json,re,sys

def forms():
    return json.loads(Path(__file__).with_name('opening.json').read_text('utf8'))

def apply(root):
    table=forms()
    for scene,idx in [('tu_01',1),('op_01_01',3)]:
        path=root/(scene+'.txt.scn.m.json')
        doc=json.loads(path.read_text('utf-8-sig'))
        d=doc['scenes'][idx]
        if scene=='tu_01':
            field,key=d['selectInfo']['language'][1],'text'
        else:
            field,key=d['texts'][0][1][1],1
        raw=field[key]
        if not raw or any(c in table.values() for c in raw):
            raise ValueError(scene)
        field[key]=re.sub(r'[А-Яа-яЁё](?=[а-яё])',lambda m:table.get(m[0],m[0]),raw)
        path.write_text(json.dumps(doc,ensure_ascii=False),'utf8')

if __name__=='__main__':
    apply(Path(sys.argv[1]))
