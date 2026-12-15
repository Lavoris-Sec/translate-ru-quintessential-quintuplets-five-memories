from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib, subprocess, sys
from fontTools.ttLib import TTFont
BASE={'font_info.psb.m':'12a2daa554b058da952696d37425a953874264508e6b351e8230156d50a7d2ff','font_body.bin':'e8523782af18a73cee8fe2a12b102d17e286660237d57067d92318bc2c808c17'}
TARGET={'font_info.psb.m':'19e5cec1207be925fd936ab23e7c7570708b24c1fb85e238dfcdc125c15fa331','font_body.bin':'b3b42bf9bf1b81b1325c4cfb73904248774fa9a2b23c287c9575eccbe1e8cae2'}
NAME='tt_humming-d.ttf.m'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,what):
    if not ok: raise ValueError(what)
def unpack(tool,info,dest):
    dest.mkdir()
    subprocess.run([str(tool),'info-psb','-k','523aad2de7132','-l','131',str(info),'-o',str(dest)],check=True)
    require(len(list((dest/'font').iterdir()))==4,'Expected four font resources')
def main():
    if len(sys.argv)!=4: raise SystemExit('Usage: python patch_font.py CLEAN_ARCHIVE_DIR FREEMOTE_DIR NEW_OUTPUT_DIR')
    clean,tools,out=map(lambda x:Path(x).resolve(),sys.argv[1:])
    require(not out.exists(),'Output directory must not exist')
    require(all(sha(clean/k)==v for k,v in BASE.items()),'Unsupported stock archive SHA-256; no writes done')
    with TemporaryDirectory(prefix='goto02-font-',dir=out.parent) as temp:
        t=Path(temp); stage=t/'source'; verify=t/'verify'; packed=t/'packed'
        unpack(tools/'PsbDecompile.exe',clean/'font_info.psb.m',stage)
        font=stage/'font'/NAME
        saved={p.name:sha(p) for p in (stage/'font').iterdir()}
        require(saved[NAME]=='a0b9360fb71851b4ce299b9b75c0d8ce691c9fed5e88150fddbb4c8026c4aa57','Wrong Humming TTF')
        work=t/'edited.ttf'
        with TTFont(font,lazy=True,recalcBBoxes=False,recalcTimestamp=False) as edit, TTFont(font,lazy=True) as inspect:
            cmap=edit.getBestCmap(); cps=set(range(0x410,0x450))|{0x401,0x451}
            names={cmap[c] for c in cps}
            require(len(names)==66 and names.isdisjoint(g for k,g in cmap.items() if k not in cps),'Glyph aliases not isolated')
            changed=0
            for n in names:
                g=inspect['glyf'][n]; advance,left=edit['hmtx'][n]
                require(advance==1000 and left==g.xMin and 0<=g.xMin<=g.xMax<=advance,'Unexpected advance or bounds')
                adjusted=min(advance,g.xMax+35); changed+=adjusted!=advance
                edit['hmtx'][n]=(adjusted,left)
            require(changed==63,'Unexpected number of changed glyphs')
            edit.save(work,reorderTables=False)
        require(sha(work)=='dcb083b489ad226513ac0a3dd9afcdd90f6b12c90cd34eb8b77505b420126e27','Edited font differs from checked +35 baseline')
        work.replace(font)
        packed.mkdir()
        subprocess.run([str(tools/'PsBuild.exe'),'info-psb',str(stage/'font_info.psb.m.json')],cwd=packed,check=True)
        require(all(sha(packed/k)==v for k,v in TARGET.items()),'Packed outputs differ from verified hashes')
        unpack(tools/'PsbDecompile.exe',packed/'font_info.psb.m',verify)
        require(all(sha(p)==(sha(font) if p.name==NAME else saved[p.name]) for p in (verify/'font').iterdir()),'Roundtrip font mismatch')
        packed.rename(out)
    print('PASS: exact verified Cyrillic +35 font archive pair')
if __name__=='__main__': main()
