"""Assemble original-free, locally generated motion donors on pinned Steam input."""
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path
KEY="523aad2de7132"
OLD={"motion_info.psb.m":"19f61f4c01574a9d570acd98ddaadC1e36605f56b1abce6cb16bd247fee849c6".lower(),"motion_body.bin":"a29a77f2ccb419a8e502550761ddcaa26438c70aa89b5c6d8aa567f25d8bfd9b"}
ALL={"command","dialog","gamemode","guide","kokuhaku","logo","main","manual","option","saveload","scenemove","loading","title","cgselect","musicmode","map","move","main_telop2","emotion","scenetitle"}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def write(p,x):
 with p.open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False)
def run(t,exe,args,w):subprocess.run([t/exe,*args],cwd=w,check=True)
def extract(t,p,d):
 d.mkdir()
 run(t,'PsbDecompile.exe',['info-psb','-k',KEY,'-l','131','-o',d,p/'motion_info.psb.m'],d)
 j=read(d/'motion_info.psb.m.json')
 keys={x.name.removesuffix('.psb.m') for x in (d/'motion').glob('*.psb.m')}
 if keys!=set(j['file_info']):raise ValueError('Extractor omitted resources')
 return j
def compile_idx(t,index,resx,d):
 j=d/'motion_info.psb.m.json'
 write(j,index);write(d/'motion_info.psb.m.resx.json',resx)
 run(t,'PsBuild.exe',['-nr',j],d)
 (d/'motion_info.psb.m.psb').rename(d/'motion_info.psb.m')
def main():
 a=argparse.ArgumentParser()
 a.add_argument('stock',type=Path);a.add_argument('tools',type=Path);a.add_argument('donors',type=Path);a.add_argument('work',type=Path);a.add_argument('output',type=Path)
 a.add_argument('--partial',action='store_true',help='Only for development, explicitly not a shipped full scope')
 x=a.parse_args()
 stock,t,donors,w,out=map(lambda p:p.resolve(),(x.stock,x.tools,x.donors,x.work,x.output))
 if len({stock,donors,w,out})!=4 or stock in w.parents or stock in out.parents:raise ValueError('Use fresh work/output outside stock')
 for n,h in OLD.items():
  if sha(stock/n)!=h:raise ValueError(f'Unsupported original {n}')
 w.mkdir();out.mkdir()
 raw=w/'stock'; base=extract(t,stock,raw)
 if len(base['file_info'])!=38:raise ValueError('Unexpected original inventory')
 src={p.name.removesuffix('.psb.m'):p for p in donors.glob('*.psb.m')}
 if not src or not src.keys()<=ALL or not x.partial and src.keys()!=ALL:raise ValueError('Donor scope missing or unexpected')
 for n,p in src.items():
  if p.is_symlink() or p.open('rb').read(4)!=b'PSB\0': raise ValueError(f'Expected raw PSB {n}')
  if sha(p)==sha(raw/'motion'/p.name):raise ValueError(f'Unchanged donor {n}')
 mini=w/'mini';mini.mkdir();(mini/'motion').mkdir();part=w/'part';part.mkdir()
 mini_idx={**base,'file_info':{k:[0,0] for k in sorted(src)}}
 resx=read(raw/'motion_info.psb.m.resx.json')
 write(mini/'motion_info.psb.m.json',mini_idx);write(mini/'motion_info.psb.m.resx.json',resx)
 for k,p in src.items():shutil.copyfile(p,mini/'motion'/p.name)
 run(t,'PsBuild.exe',['info-psb',mini/'motion_info.psb.m.json'],part)
 pt=extract(t,part,w/'mini-check')
 if set(pt['file_info'])!=set(src):raise ValueError('Mini inventory changed')
 offset=(stock/'motion_body.bin').stat().st_size
 combined={**base,'file_info':dict(base['file_info'])}
 for k,(b,n) in pt['file_info'].items():combined['file_info'][k]=[offset+b,n]
 for k,p in src.items():
  if sha(w/'mini-check'/'motion'/p.name)!=sha(p):raise ValueError(f'Mini does not reproduce {k}')
 with (out/'motion_body.bin').open('xb') as f:
  for p in (stock/'motion_body.bin',part/'motion_body.bin'):
   with p.open('rb') as g:shutil.copyfileobj(g,f,length=1024**2)
 compile_idx(t,combined,resx,out)
 checked=extract(t,out,w/'verify')
 if checked!=combined:raise ValueError('Index roundtrip mismatch')
 actual={}
 for k in base['file_info']:
  name=k+'.psb.m'; got=sha(w/'verify'/'motion'/name); expected=sha(src[k] if k in src else raw/'motion'/name)
  if got!=expected:raise ValueError(f'Changed resource outside its scope or invalid donor: {k}')
  actual[k]=got
 receipt={'changed':sorted(src),'untouched':38-len(src),'resources':actual,'base':OLD,'sha256':{k:sha(out/k) for k in OLD}}
 write(out/'motion-receipt.json',receipt);print(json.dumps({k:v for k,v in receipt.items() if k!='resources'}))
if __name__=='__main__':main()
