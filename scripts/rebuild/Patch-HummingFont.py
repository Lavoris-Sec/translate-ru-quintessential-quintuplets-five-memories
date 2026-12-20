from pathlib import Path
from copy import deepcopy
from Opening import forms
from tempfile import TemporaryDirectory
import hashlib, subprocess, sys
from fontTools.ttLib import TTFont
BASE={'font_info.psb.m':'12a2daa554b058da952696d37425a953874264508e6b351e8230156d50a7d2ff','font_body.bin':'e8523782af18a73cee8fe2a12b102d17e286660237d57067d92318bc2c808c17'}
TARGET={'font_info.psb.m': '44dd5e09fdc97ed3baf09c60d2afe87bbca0cf375504c4ff8bbfe63f14986203', 'font_body.bin': '5a6026622987ff8fd551ad5d514d4a7165dd0d472980a380472116dc1db27667'}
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
            # Extra glyphs allow shorter advances without moving any existing letters.
            order=list(edit.getGlyphOrder())
            for letter,alias in forms().items():
                cp=ord(alias)
                original=cmap[ord(letter)]
                key='uni%04X'%cp
                require(cp not in cmap and key not in order,'Reserved codepoint already in use')
                order.append(key)
                edit['glyf'][key]=deepcopy(inspect['glyf'][original])
                advance,left=edit['hmtx'][original]
                edit['hmtx'][key]=(advance-100,left)
                edit['vmtx'][key]=edit['vmtx'][original]
                for table in edit['cmap'].tables:
                    if table.isUnicode():table.cmap[cp]=key
            edit.setGlyphOrder(order)
            edit.save(work,reorderTables=False)
        require(sha(work)=='b2c0e1eb384cdb9da6fa1c49d3965ee027923e892f9ad1eda254d125461cd409','Opening font differs from reference')
        work.replace(font)
        packed.mkdir()
        subprocess.run([str(tools/'PsBuild.exe'),'info-psb',str(stage/'font_info.psb.m.json')],cwd=packed,check=True)
        require(all(sha(packed/k)==v for k,v in TARGET.items()),'Packed outputs differ from verified hashes')
        unpack(tools/'PsbDecompile.exe',packed/'font_info.psb.m',verify)
        require(all(sha(p)==(sha(font) if p.name==NAME else saved[p.name]) for p in (verify/'font').iterdir()),'Roundtrip font mismatch')
        packed.rename(out)
    print('PASS: exact verified Cyrillic +35 with opening variants')
if __name__=='__main__': main()
