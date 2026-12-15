"""Apply a locally built release to Goto02; no download or launch."""
import argparse, hashlib, json, os, re, shutil, tempfile, subprocess
from pathlib import Path
KEYS={'motion','image','config','scenario','font'}
def sha(p):
 if not p.is_file() or p.is_symlink() or getattr(p.lstat(),'st_file_attributes',0)&1024: raise ValueError(f'Bad file: {p}')
 with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def match(p,h):
 if sha(p)!=h: raise ValueError(f'Unexpected SHA-256: {p}')
def closed():
 q=subprocess.run(['tasklist.exe','/FI','IMAGENAME eq 5toubun2_steam.exe','/FO','CSV','/NH'],check=True,capture_output=True)
 if b'5toubun2_steam.exe' in q.stdout.lower(): raise ValueError('Close the game first.')
def write(p,data):
 with p.open('x',encoding='utf-8') as f: json.dump(data,f,indent=2);f.flush();os.fsync(f.fileno())
def validate(man):
 keys=set(man["before"])
 if keys!=set(man["after"]) or not keys: raise ValueError('Incomplete pair manifest')
 valid={p+s for p in KEYS for s in ('_info.psb.m','_body.bin')}
 if not keys<=valid: raise ValueError('Unknown filename')
 for pair in KEYS:
  if sum(pair+s in keys for s in ('_info.psb.m','_body.bin'))==1: raise ValueError('Incomplete archive pair')
 if any(not re.fullmatch('[a-f0-9]{64}', h) for group in ('before','after') for h in man[group].values()): raise ValueError('Invalid hash')
 return sorted(keys)
def apply(target,source,backup,man,now=closed,fail_after=0):
 keys=validate(man); old,new=man['before'],man['after']
 now()
 for n in keys: match(target/n,old[n]);match(source/n,new[n])
 need_dest=sum((target/n).stat().st_size+(source/n).stat().st_size for n in keys)
 need_backup=sum((target/n).stat().st_size for n in keys)
 same=target.drive.casefold()==backup.drive.casefold()
 if shutil.disk_usage(target).free<need_dest+(need_backup if same else 0)+32*1024**2 or shutil.disk_usage(backup.parent).free<need_backup+32*1024**2: raise ValueError('Insufficient free space')
 backup.mkdir()
 paths={}
 try:
  for n in keys:
   now()
   pair={}
   for label, src, hashed in [('candidate',source/n,new[n]),('undo',target/n,old[n])]:
    with tempfile.NamedTemporaryFile(prefix='.goto02-',dir=target,delete=False) as f: p=Path(f.name)
    pair[label]=p;shutil.copyfile(src,p);match(p,hashed)
   with (backup/n).open('xb') as f, pair['undo'].open('rb') as undo: shutil.copyfileobj(undo,f);f.flush();os.fsync(f.fileno())
   match(backup/n,old[n]);paths[n]=pair
  write(backup/'prepared.json',{'target':str(target),'manifest':man,'stages':{k:{l:str(p) for l,p in v.items()} for k,v in paths.items()}})
  changed=[]
  try:
   for n in keys:
    match(target/n,old[n]);now();os.replace(paths[n]['candidate'],target/n);changed.append(n)
    if fail_after==len(changed): raise RuntimeError('fixture failure')
   for n in keys:match(target/n,new[n])
   write(backup/'verified.json',man)
  except Exception:
   now()
   for n in keys:
    if sha(target/n) not in (old[n],new[n]): raise ValueError(f'DO NOT LAUNCH; unexpected live file, recovery data in {backup}')
   for n in changed:
    match(paths[n]['undo'],old[n]);now();os.replace(paths[n]['undo'],target/n)
   for n in keys:match(target/n,old[n])
   write(backup/'restored.json',man)
   raise
 finally:
  if (backup/'verified.json').exists() or (backup/'restored.json').exists():
   for pair in paths.values():
    for path in pair.values(): path.unlink(missing_ok=True)
def main():
 a=argparse.ArgumentParser()
 a.add_argument('mode',choices=('install','restore'),nargs='?'); a.add_argument('game',type=Path,nargs='?');a.add_argument('source',type=Path,nargs='?');a.add_argument('new_backup',type=Path,nargs='?')
 x=a.parse_args()
 if x.mode is None:
  x.mode=input("Mode (install/restore): ").strip()
  x.game=Path(input("Steam game directory: ").strip().strip('"'))
  x.source=Path(input("Local build or verified backup directory: ").strip().strip('"'))
  x.new_backup=Path(input("New backup directory (parent must exist): ").strip().strip('"'))
 if x.mode not in ("install","restore") or not all((x.game,x.source,x.new_backup)):raise ValueError("Invalid mode or paths")
 g=x.game.resolve(strict=True);source=x.source.resolve(strict=True);dest=x.new_backup.resolve()
 if g==source or g in source.parents or g==dest or g in dest.parents or source==dest or source in dest.parents: raise ValueError('Sources/backups must be separate from game and each other')
 if not (g/'5toubun2_steam.exe').is_file():raise ValueError('Not Goto02')
 manifest=source/('release-manifest.json' if x.mode=='install' else 'verified.json')
 m=json.loads(manifest.read_text(encoding='utf-8-sig'))
 acf=(g.parent.parent/'appmanifest_2507620.acf').read_text(encoding='utf-8-sig')
 for k,v in [('appid','2507620'),('installdir',g.name),('buildid',m['steam_build'])]:
  if re.findall(r'(?m)^\s*"'+k+r'"\s+"([^"\r\n]+)"\s*$', acf)!=[v]: raise ValueError(f'Steam manifest mismatch: {k}')
 target=g/'windata'
 if target.resolve()!=target:raise ValueError('Invalid windata location')
 if x.mode=='restore':m={**m,'before':m['after'],'after':m['before']}
 print(f'{x.mode}: {g}\nBackup: {dest}')
 if input('Confirm (YES): ')!='YES':raise ValueError('Cancelled')
 apply(target,source,dest,m)
 print('SHA-256 verified. Game was not launched.')
if __name__=='__main__':main()
