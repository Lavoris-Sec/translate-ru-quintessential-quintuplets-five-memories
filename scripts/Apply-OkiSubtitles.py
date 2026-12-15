from pathlib import Path
import argparse, json, hashlib, os
def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))
def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def main():
    parser=argparse.ArgumentParser(description="Apply Russian oki captions to staged JSON only.")
    parser.add_argument("clean", type=Path)
    parser.add_argument("edited", type=Path)
    args=parser.parse_args()
    base=args.clean.resolve(strict=True)
    target=args.edited.resolve(strict=True)
    root=Path(__file__).resolve().parents[1]
    if base==target or not target.is_relative_to((root/"work").resolve()) or not base.is_relative_to((root/"work").resolve()):
        raise ValueError("Use distinct directories under project work/")
    catalog=read(root/"translation/subtitles/oki-ru.json")
    updates=[]
    count=0
    for i in range(1,15):
        name=f"oki{i:02}_subtitle.psb.m.json"
        entry=catalog[name]
        rows=read(base/name)
        if fingerprint(rows)!=entry["sourceSha256"] or len(rows)!=len(entry["ru"])+1:
            raise ValueError(f"{name}: unknown source")
        for idx,(r,ru) in enumerate(zip(rows[1:],entry["ru"]),1):
            if len(r)!=8 or not isinstance(ru,str) or bool(r[6])!=bool(ru.strip()):
                raise ValueError(f"{name}: row {idx}")
            r[6]=ru
            count+=bool(ru)
        out=target/name
        if out.resolve().parent!=target or out.is_symlink():
            raise ValueError("unsafe target")
        if out.exists():
            old=read(out)
            if old==rows: continue
            if fingerprint(old)!=entry["sourceSha256"]: raise ValueError(f"unrelated edit: {out}")
        updates.append((out,rows))
    for out,rows in updates:
        tmp=out.with_suffix(".oki-new")
        with tmp.open("x", encoding="utf-8") as f: json.dump(rows,f,ensure_ascii=False,indent=2)
        os.replace(tmp,out)
        if read(out)!=rows: raise ValueError(out)
    print(f"oki: {count} captions, {len(updates)} updated files")
if __name__=="__main__": main()
