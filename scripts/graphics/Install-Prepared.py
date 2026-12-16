"""Install/restore the five locally rebuilt Goto02 archive pairs on one volume."""
from pathlib import Path
import argparse, csv, ctypes, hashlib, json, os, re, subprocess, sys
from ctypes import wintypes
NAMES=tuple(p+s for p in ("scenario","config","font","motion","image") for s in ("_info.psb.m","_body.bin"))
STOCK={"scenario_info.psb.m":"765a1ce6d0852d7a4f3cf46d71e804c88e03114ded9f1a6c9d27797ea22a31a1","scenario_body.bin":"61eb484a22d816bf4c3316696621c5df222e0bc6b0617e8f1c2d850798bba8fb","config_info.psb.m":"8a844d79dc3be26f8c9c0d8b850ae35ab289974ef1b2f362c41880917ae518fd","config_body.bin":"4bda00edbe42120ba5f525d915ab4dadc5f26251c6c62ed978f885928a6b0f83","font_info.psb.m":"12a2daa554b058da952696d37425a953874264508e6b351e8230156d50a7d2ff","font_body.bin":"e8523782af18a73cee8fe2a12b102d17e286660237d57067d92318bc2c808c17","motion_info.psb.m":"19f61f4c01574a9d570acd98ddaadC1e36605f56b1abce6cb16bd247fee849c6".lower(),"motion_body.bin":"a29a77f2ccb419a8e502550761ddcaa26438c70aa89b5c6d8aa567f25d8bfd9b","image_info.psb.m":"ea95c329ad54c633ded0a6b8af7533340b616721973d1a5d72bff3c781c76826","image_body.bin":"efc6757adccd1d8672b7dfab1db1c04a19413f372c34e464ec037b944fc97d9f"}
def safe(p,directory=True):
 p=p.absolute()
 for q in (p,*p.parents):
  if q.exists() and (q.is_symlink() or getattr(q.lstat(),"st_file_attributes",0)&1024):raise ValueError(f"Redirected path: {q}")
 if directory and not p.is_dir():raise ValueError(f"Missing directory: {p}")
 return p.resolve()
def digest(p):
 if not safe(p,False).is_file() or p.stat().st_size==0:raise ValueError(f"Invalid archive file: {p}")
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def match(p,h):
 if digest(p)!=h:raise ValueError(f"Unexpected archive bytes: {p}")
def game(g):
 g=safe(g)
 if not safe(g/"5toubun2_steam.exe",False).is_file() or g.name.casefold()!="goto02" or g.parent.name.casefold()!="common" or g.parent.parent.name.casefold()!="steamapps":raise ValueError("Select the installed Goto02 folder in Steam.")
 m=safe(g.parent.parent/"appmanifest_2507620.acf",False).read_text(encoding="utf-8-sig")
 for k,v in [("appid","2507620"),("installdir",g.name),("buildid","13840887")]:
  if re.findall(r'(?m)^\s*"'+k+r'"\s+"([^"\r\n]+)"\s*$',m)!=[v]:raise ValueError(f"Wrong Steam build or game folder: {k}")
 return safe(g/"windata")
def closed():
 out=subprocess.run(["tasklist.exe","/FI","IMAGENAME eq 5toubun2_steam.exe","/FO","CSV","/NH"],check=True,capture_output=True)
 if b"5toubun2_steam.exe" in out.stdout.lower():raise ValueError("Close Five Memories before installing or restoring.")
def write(p,x):
 with p.open("x",encoding="utf-8") as f:json.dump(x,f,indent=2);f.flush();os.fsync(f.fileno())
def read(p):return json.loads(safe(p,False).read_text(encoding="utf-8-sig"))
def stage_meta(x):
 if x.get("before")!=STOCK or set(x.get("after",{}))!=set(NAMES) or str(x.get("steam_build"))!="13840887":raise ValueError("Release manifest is not for pristine 13840887")
 if any(not isinstance(h,str) or not re.fullmatch(r"[a-f0-9]{64}",h) for h in x["after"].values()):raise ValueError("Invalid candidate SHA-256")
 return x
def replace(live,stage,old):
 f=ctypes.WinDLL("kernel32",use_last_error=True).ReplaceFileW
 f.argtypes=[wintypes.LPCWSTR,wintypes.LPCWSTR,wintypes.LPCWSTR,wintypes.DWORD,wintypes.LPVOID,wintypes.LPVOID]
 f.restype=wintypes.BOOL
 if not f(str(live),str(stage),str(old) if old else None,0,None,None):raise ctypes.WinError(ctypes.get_last_error())
def restore(target,b,plan):
 old,new=plan["before"],plan["after"]
 closed()
 changed=[]
 for n in NAMES:
  h=digest(target/n)
  if h==old[n]:continue
  if h!=new[n]:raise ValueError(f"Unexpected live bytes; keep game closed: {n}")
  match(b/n,old[n]);changed.append(n)
 for n in changed:
  match(target/n,new[n]);match(b/n,old[n]);closed();replace(target/n,b/n,None)
 for n in NAMES:match(target/n,old[n])
 if not (b/"restored.json").exists():write(b/"restored.json",{"verified":True})
def main():
 a=argparse.ArgumentParser();a.add_argument("op",choices=("install","restore"));a.add_argument("game",type=Path);a.add_argument("backup",type=Path);a.add_argument("--stage",type=Path);a.add_argument("--yes",action="store_true")
 x=a.parse_args();target=game(x.game);b=safe(x.backup,False)
 g=target.parent
 if any(p==g or g in p.parents for p in [b]) or b.drive.casefold()!=target.drive.casefold():raise ValueError("Keep the backup on the game volume but outside the game folder.")
 if x.op=="install":
  if not x.stage:raise ValueError("Missing locally built candidate")
  s=safe(x.stage)
  if s==b or s in b.parents or b in s.parents or s==g or g in s.parents or s.drive.casefold()!=g.drive.casefold():raise ValueError("Stage and backup must be separate, on the same volume, outside the installed game.")
  plan=stage_meta(read(s/"release-manifest.json"))
  if b.exists():raise ValueError("Backup folder already exists")
  if not x.yes and input("Type YES to install verified local patches: ")!="YES":raise ValueError("Cancelled")
  closed()
  for n in NAMES:match(target/n,STOCK[n]);match(s/n,plan["after"][n])
  safe(b.parent);b.mkdir()
  write(b/"prepared.json",{"target":str(target),"plan":plan})
  try:
   for n in NAMES:
    match(target/n,STOCK[n]);match(s/n,plan["after"][n]);closed()
    replace(target/n,s/n,b/n);match(b/n,STOCK[n])
   for n in NAMES:match(target/n,plan["after"][n])
   write(b/"installed.json",{"verified":True})
  except Exception:
   print(f"Installation interrupted; attempting verified recovery using {b}",file=sys.stderr)
   restore(target,b,plan);raise
 else:
  j=read(b/"prepared.json");plan=stage_meta(j["plan"])
  if j["target"].casefold()!=str(target).casefold():raise ValueError("This backup was made for a different game path.")
  if not x.yes and input("Type YES to restore original files: ")!="YES":raise ValueError("Cancelled")
  restore(target,b,plan)
 print(f"{x.op}: files verified. The game was not started.")
if __name__=="__main__":
 try:main()
 except (OSError,ValueError,RuntimeError) as e:
  print(f"ERROR: {e}",file=sys.stderr);sys.exit(1)
