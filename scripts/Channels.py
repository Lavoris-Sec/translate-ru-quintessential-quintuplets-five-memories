"""Data-only catalog format shared by the maintainer, Actions and installer."""
import hashlib
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PARTS=('scenario','config','motion','image','font')
VERSION='1.0.0'

def require(ok,reason):
    if not ok: raise ValueError(reason)

def read(p):
    return p.read_text('utf-8-sig').replace('\r\n','\n')

def encode(d):
    return json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf8')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def files(root=ROOT):
    return {
        'scenario':sorted(p.relative_to(root).as_posix() for p in (root/'translation').glob('goto02-*.json')),
        'config':['scripts/graphics/motion/config.json','translation/subtitles/oki-ru.json'],
        'motion':['scripts/graphics/motion/motion.json'],
        'image':['scripts/graphics/image/recipe/manual.txt'],
        'font':['scripts/rebuild/opening.json']
    }

def pack(root=ROOT):
    result={}
    for part,paths in files(root).items():
        data={name:read(root/name) for name in paths}
        result[part]=encode(data)
    return result

def validate(data):
    require(data['game']==2507620 and data['build']==13840887 and data['schema']==1,'Unsupported release')
    for v in ('version','minimum'):
        require(re.fullmatch(r'(0|[1-9]\d{0,4})\.(0|[1-9]\d{0,4})\.(0|[1-9]\d{0,4})',data[v]),'Bad version')
    require(0<len(data['notes'])<=1500 and isinstance(data['notes'],str),'Bad notes')
    require(set(data['components'])==set(PARTS),'Missing component')
    require(set(data['after'])=={n+s for n in PARTS for s in ('_body.bin','_info.psb.m')},'Unexpected target files')
    for h in [*data['components'].values(),*data['after'].values()]:
        require(re.fullmatch('[a-f0-9]{64}',h),'Invalid digest')

def apply(folder,root=ROOT):
    data=json.loads((folder/'manifest.json').read_bytes())
    validate(data)
    current=pack(root)
    names=files(root)
    for part in PARTS:
        digest=data['components'][part]
        if sha(current[part])==digest:continue
        raw=(folder/(digest+'.json')).read_bytes()
        require(sha(raw)==digest,'Incorrect file digest')
        incoming=json.loads(raw)
        require(set(incoming)==set(names[part]),'Состав файлов изменился. Нужен новый установщик.')
        for name in names[part]:
            require(isinstance(incoming[name],str),'Expected text')
            if name.endswith('.json'):json.loads(incoming[name])
            (root/name).write_bytes(incoming[name].encode('utf8'))
    return data
