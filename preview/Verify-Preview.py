import json,sys,math
from pathlib import Path
src,dst=map(Path,sys.argv[1:3])
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def same(x,y):
 if x==y:return True
 if type(x) is float and type(y) is float:return math.isclose(x,y,rel_tol=1e-7,abs_tol=1e-9)
 if isinstance(x,list) and isinstance(y,list):return len(x)==len(y) and all(same(a,b) for a,b in zip(x,y))
 if isinstance(x,dict) and isinstance(y,dict):return x.keys()==y.keys() and all(same(x[k],y[k]) for k in x)
 return False
sc=list((src/"scenario").glob("*.scn.m.json"))
target=list((dst/"scenario").glob("*.scn.m.json"))
assert {x.name for x in sc}=={x.name for x in target}
for p in sc:
 a,b=read(p),read(dst/"scenario"/p.name)
 assert same(a,b),p
for i in range(1,15):
 n=f"oki{i:02}_subtitle.psb.m.json"
 assert read(src/"config"/n)==read(dst/"config"/n),n
print(f"Verified roundtrip: {len(sc)} scenario JSON files and 14 subtitle files.")