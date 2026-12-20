"""Validate, sign locally, or prepare an approved release in CI."""
import argparse,base64,gzip,json,os,re,subprocess,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from Channels import *

HERE=ROOT/'updates'
CANDIDATE=HERE/'candidate.json'
def check():
    packets=pack()
    docs={}
    for part,body in packets.items():
        require(len(body)<16*1024*1024,part)
        for f,v in json.loads(body).items():
            if f.endswith('.json'):docs[f]=json.loads(v)
            require('—' not in v and '\uFFFD' not in v,f)
    seen=set()
    counts=[0,0,0]
    for f in files()['scenario']:
        for row in docs[f]:
            if 'choices' in row:
                counts[1]+=len(row['choices'])
                counts[2]+=bool(row.get('prompt'))
                texts=row['choices']+([row['prompt']['translation']] if row.get('prompt') else [])
            else:
                k=(Path(f).stem.split('-')[1],row['scene'],row['text'])
                require(k not in seen,str(k))
                seen.add(k)
                counts[0]+=1
                texts=[row['translation']]
            for text in texts:
                require(isinstance(text,str) and text.strip(),f)
                require(not re.search(r'[a-zA-Z][а-яА-ЯёЁ]|[а-яА-ЯёЁ][a-zA-Z]|Йоцуб|Ецуб|Ичика|Футароу|-чан\b',text.replace('\\n',' ')),f+' '+text[:75])
    require(counts==[21556,618,134],str(counts))
    print('Checked lines, regular choices and prompts:',counts)
    return packets

def inspect_manifest(path):
    doc=json.loads(path.read_bytes())
    payload=base64.b64decode(doc['payload'],validate=True)
    subprocess.run(['pwsh','-NoProfile','-File',HERE/'Verify.ps1',path.resolve()],check=True)
    data=json.loads(payload)
    validate(data)
    return data

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['check','sign','beta','stable','rollback'])
    parser.add_argument('--version')
    parser.add_argument('--notes')
    parser.add_argument('--initialize',action='store_true')
    parser.add_argument('--feed',type=Path)
    opt=parser.parse_args()
    packets={} if opt.action in ("stable","rollback") else check()
    hashes={k:sha(v) for k,v in packets.items()}
    if opt.action=='check':return
    if opt.action=='sign':
        doc=dict(game=2507620,build=13840887,schema=1,minimum=VERSION,version=opt.version,notes=opt.notes,
                 components=hashes,after=json.loads(read(ROOT/'docs/archive-hashes.json'))['after'])
        validate(doc)
        if CANDIDATE.exists():
            last=inspect_manifest(CANDIDATE)
            require(tuple(map(int,doc['version'].split('.')))>tuple(map(int,last['version'].split('.'))),'Increase version')
            for k in PARTS:
                if last['components'][k]!=hashes[k]:
                    require(any(last['after'][k+s]!=doc['after'][k+s] for s in ('_body.bin','_info.psb.m')),k+': rebuild and verify archive hashes first')
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'manifest'
            src.write_bytes(encode(doc))
            subprocess.run(['pwsh','-NoProfile','-File',HERE/'Sign-Update.ps1',src,CANDIDATE]+(['-Initialize'] if opt.initialize else []),check=True)
        require(inspect_manifest(CANDIDATE)==doc,'Signing failed')
        return
    feed=opt.feed
    require(feed and feed.is_dir(),'Missing deployment directory')
    for name in ['packages','history']:(feed/name).mkdir(exist_ok=True)
    if opt.action=='beta':
        data=inspect_manifest(CANDIDATE)
        require(hashes==data['components'],'Unapproved data')
        require(data['after']==json.loads(read(ROOT/'docs/archive-hashes.json'))['after'],'Expected outputs differ')
        for k,raw in packets.items():
            dest=feed/'packages'/(hashes[k]+'.json.gz')
            if not dest.exists():dest.write_bytes(gzip.compress(raw,mtime=0))
        source=CANDIDATE
        item=feed/'history'/(data['version']+'.json')
        if item.exists():require(inspect_manifest(item)==data,'Version already used')
        else:item.write_bytes(source.read_bytes())
    elif opt.action=='stable':
        source=feed/'beta.json'
        data=inspect_manifest(source)
        require(data['version']==opt.version,'Beta changed, review before promotion')
    else:
        require(re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',opt.version or ''),'Bad version')
        source=feed/'history'/(opt.version+'.json')
        data=inspect_manifest(source)
        require(data['version']==opt.version,'Wrong version')
    for h in data['components'].values():
        require(sha(gzip.decompress((feed/'packages'/(h+'.json.gz')).read_bytes()))==h,'Bad package')
    target=feed/('beta.json' if opt.action=='beta' else 'stable.json')
    target.write_bytes(source.read_bytes())
    print('Ready',target.name,data['version'])

if __name__=='__main__':main()
