"""Reproduce the Russian handbook, controller diagrams, story cards, tutorials and warning
from the verified unmodified Steam image pair, then copy/repoint by appending.
No archive, artwork, overlays, fonts or indexes are distributed with source.
Usage: patch_image.py <windata> <new output directory> <FreeMote dir> <recipe dir>
       [--verify-only] [--reference <installed windata>]
'Recipe dir' contains manual.py, manual.txt, ui.py, pack.py, warning.py.
Pillow 12.0.0 + Windows Arial from the same supported build recommended.
Use output on game volume with at least 5.3 GB free (plus installer backups).
"""
from pathlib import Path
import argparse, copy, hashlib, importlib, json, os, re, shutil, subprocess
import sys
import tempfile

KEY = '523aad2de7132'
EXPECTED = {
    'image_info.psb.m': 'ea95c329ad54c633ded0a6b8af7533340b616721973d1a5d72bff3c781c76826',
    'image_body.bin': 'efc6757adccd1d8672b7dfab1db1c04a19413f372c34e464ec037b944fc97d9f',
}
MANUALS = [f'man{i:03}_en' for i in range(1,18)] + ['operation_pc_en']
CARDS = [f'tuto_0{i}_en' for i in range(1,5)] + [f'ebg08{i}_en' for i in 'abcdefh'] + ['operation_ps4_en','operation_switch_en']
TARGETS = MANUALS + ['warning_en'] + CARDS
SUFFIX = '.psb.m'
BODYSIZE = 5152924813
CHUNK = 4*1024*1024

def require(condition, message):
    if not condition: raise ValueError(message)

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()

def read(path):
    return json.loads(path.read_text('utf-8-sig'))

def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), 'utf-8')

def invoke(tools, exe, args, folder):
    run = subprocess.run([str(tools / exe), *map(str,args)], cwd=folder,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if run.returncode or b'Done.' not in run.stdout or b'Convert failed' in run.stdout:
        raise RuntimeError(run.stdout.decode('utf-8', 'replace'))

def decode_index(tools, path, dest, cwd):
    invoke(tools, 'PsbDecompile.exe', ['-s',KEY+'image_info.psb.m','-l',131,path,'-o',dest], cwd)
    jsonpath = dest / (path.name+'.json')
    index = read(jsonpath)
    resx = read(dest / (path.name+'.resx.json'))
    require(index['expire_suffix_list'] == [SUFFIX], 'Unexpected image suffix')
    return index,resx

def safe_slots(index, length, count=5363):
    require(len(index['file_info'])==count, 'Unexpected file count')
    for name,pair in index['file_info'].items():
        require(isinstance(pair,list) and len(pair)==2, f'Invalid slot: {name}')
        a,n=pair
        require(type(a)==int and type(n)==int and 0<=a<length and 0<n<=length-a, f'Invalid range: {name}')

def unpack_target(tools, src, index, name, dest):
    # The source seek is bounded, no other member is written or decompressed.
    packed=dest / (name+SUFFIX)
    offset,length=index['file_info'][name]
    with src.open('rb') as f:
        f.seek(offset)
        b=f.read(length)
    require(len(b)==length and b[:4]==b'mdf\0',f'Unexpected shell: {name}')
    with packed.open('xb') as f: f.write(b)
    invoke(tools, 'EmtConvert.exe', ['mpack','-s',KEY+packed.name,'-l',131,packed.name], dest)
    raw = dest / (name+'.psb.decompressed.psb')
    with raw.open('rb') as f: require(f.read(4)==b'PSB\0',f'Invalid raw PSB: {name}')
    return raw

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for x in ('source','output','tools','recipe'): parser.add_argument(x,type=Path)
    parser.add_argument('--scratch',type=Path,help='Existing scratch parent (defaults to TEMP)')
    parser.add_argument('--verify-only', action='store_true',help='Test slots, renderer, mini archive and index; no 5 GB body is created')
    parser.add_argument('--reference',type=Path,help='Optional decoded content comparison against previous installed image pair')
    a=parser.parse_args()
    source,output,tools,recipe=(x.resolve() for x in (a.source,a.output,a.tools,a.recipe))
    # Do not let a caller target live windata or overwrite existing files.
    require(not output.exists() and output.name!='windata' and output.parent.is_dir(), 'Output must be a new directory outside windata')
    require(all(x.name.lower()!='windata' for x in output.parents), 'Output must be outside windata')
    if not a.verify_only:
        require(shutil.disk_usage(output.parent).free>=BODYSIZE+64*1024**2,'Need about 5.3 GB for output image candidate (not counting backups)')
    src=source/'image_body.bin'
    require(src.stat().st_size==BODYSIZE,'Unexpected original image body length')
    for name,h in EXPECTED.items():
        require(sha(source/name)==h,f'Unexpected Steam input: {name}')
    sys.path.insert(0,str(recipe))
    manual=importlib.import_module('manual')
    from PIL import Image, __version__ as pillow_version
    from pack import chunks
    from ui import digest
    with tempfile.TemporaryDirectory(prefix='goto02-image-',dir=a.scratch.resolve() if a.scratch else None) as name:
        w=Path(name)
        original,resx=decode_index(tools,source/'image_info.psb.m',w/'index',w)
        safe_slots(original,BODYSIZE)
        resx_mini=copy.deepcopy(resx)
        resx_mini['Context'].update(ArchiveSource=['image'],MdfMtKey=KEY,ArchiveItemFileNames=[],BodyBinName='image_body.bin')
        combined=copy.deepcopy(original)
        if a.reference:
            ref=a.reference.resolve()
            ref_index,_=decode_index(tools,ref/'image_info.psb.m',w/'reference',w)
            safe_slots(ref_index,(ref/'image_body.bin').stat().st_size)
        content_sha={}
        raw_dir=w/'raw';raw_dir.mkdir()
        part=w/'append.bin'
        pages=(recipe/'manual.txt').read_text('utf-8-sig').strip().split('\n\n')
        require(len(pages)==17,'Expected 17 manual cards')
        with part.open('xb') as suffix:
            for i,n in enumerate(TARGETS,1):
                with tempfile.TemporaryDirectory(prefix='member-',dir=w) as sub:
                    x=Path(sub)
                    p=unpack_target(tools,src,original,n,raw_dir)
                    mini=x/'mini';mini.mkdir()
                    mini_image=mini/'image';mini_image.mkdir()
                    out_psb=mini_image/(n+SUFFIX)
                    if n in CARDS:
                        import cards
                        cards.apply(p,out_psb,n)
                    elif n=='warning_en':
                        subprocess.run([sys.executable,'-B',str(recipe/'warning.py'),str(p),str(out_psb)],cwd=x,check=True)
                    else:
                        # Keep only this page in scratch. Reproduce manual.apply without
                        # baking or distributing the original image, or writing overlays.
                        invoke(tools,'PsbDecompile.exe',[p,'-o',x/'decoded'],x)
                        images=list((x/'decoded').rglob('*.png'))
                        require(len(images)==1,f'Expected one decoded manual image: {n}')
                        page_png=images[0]
                        with Image.open(page_png) as im: page=im.convert('RGBA')
                        raw=bytearray(p.read_bytes())
                        tex=chunks(raw)[-1]
                        height=1024 if i==18 else 2048
                        require(len(tex)==height*2048*4,f'Unexpected texture dimensions: {n}')
                        target=Image.frombytes('RGBA',(2048,height),bytes(tex),'raw','BGRA')
                        patch=manual.make(i if i<18 else 3,pages[i-1 if i<=17 else 2].splitlines())
                        if i==18:
                            patch.paste('#fffafb',(0,990,1920,1080))
                            target=target.crop((0,0,2048,1080))
                            target.paste(page.crop((0,1024,1920,1080)),(0,1024))
                            patch.paste((0,0,0,0),(0,1024,1920,1080))
                        require(page.size==(1920,1080) and digest(target.crop((0,0,1920,1080)))==digest(page),f'Input texture does not match decoded page: {n}')
                        target.alpha_composite(patch)
                        tex[:]=target.crop((0,0,2048,height)).tobytes('raw','BGRA')
                        with out_psb.open('xb') as f:f.write(raw)
                    p.unlink()
                    (raw_dir/(n+SUFFIX)).unlink()
                    small=copy.deepcopy(original)
                    small['file_info']={n:[0,out_psb.stat().st_size]}
                    write(mini/'image_info.psb.m.json',small)
                    write(mini/'image_info.psb.m.resx.json',resx_mini)
                    packed=x/'packed';packed.mkdir()
                    invoke(tools,'PsBuild.exe',['info-psb',mini/'image_info.psb.m.json'],packed)
                    ind,_=decode_index(tools,packed/'image_info.psb.m',x/'mini-check',x)
                    b=packed/'image_body.bin'
                    safe_slots(ind,b.stat().st_size,1)
                    require(set(ind['file_info'])=={n} and ind['file_info'][n]==[0,b.stat().st_size], 'Incorrect mini archive member')
                    verify=x/'verify';verify.mkdir()
                    actual=unpack_target(tools,b,ind,n,verify)
                    wanted=sha(out_psb)
                    require(sha(actual)==wanted,f'Packed resource differs: {n}')
                    if a.reference:
                        ref_raw=x/'ref-raw';ref_raw.mkdir()
                        a2=unpack_target(tools,ref/'image_body.bin',ref_index,n,ref_raw)
                        require(sha(a2)==wanted,f'Decoded runtime resource differs from requested reference: {n}')
                    content_sha[n]=wanted
                    combined['file_info'][n]=[BODYSIZE+suffix.tell(),b.stat().st_size]
                    with b.open('rb') as f:shutil.copyfileobj(f,suffix)
                    print(f'{n}: verified',flush=True)
        planned_size=BODYSIZE+part.stat().st_size
        safe_slots(combined,planned_size)
        require({n for n in original['file_info'] if original['file_info'][n]!=combined['file_info'][n]}==set(TARGETS),'Unexpected index changes')
        altered=w/'altered';altered.mkdir()
        write(altered/'image_info.psb.m.json',combined)
        write(altered/'image_info.psb.m.resx.json',resx)
        make=w/'compiled';make.mkdir()
        compiled=make/'image_info.psb.m'
        invoke(tools,'PsBuild.exe',['-O0','-o',compiled,altered/'image_info.psb.m.json'],w)
        checked,_=decode_index(tools,compiled,w/'full-check',w)
        require(checked==combined,'Compiled index round-trip differs')
        h=hashlib.sha256()
        if not a.verify_only:
            output.mkdir()
            # Copy the pristine body exactly once, then append only the targeted
            # packed records. Hash original while copying to detect concurrent edit.
            prefix=hashlib.sha256()
            with (output/'image_body.bin').open('xb') as f:
                for path in (src,part):
                    with path.open('rb') as r:
                        for b in iter(lambda:r.read(CHUNK),b''):
                            h.update(b)
                            if path==src: prefix.update(b)
                            f.write(b)
                f.flush();os.fsync(f.fileno())
            require(prefix.hexdigest()==EXPECTED['image_body.bin'],'Original archive changed while copying; discard candidate output')
            require((output/'image_body.bin').stat().st_size==planned_size,'Candidate body length differs')
            with (output/'image_info.psb.m').open('xb') as f: f.write(compiled.read_bytes())
        dest=output if not a.verify_only else output.parent
        receipt={'pillow':pillow_version,'verified_against_installed':bool(a.reference),'decoded_sha256':content_sha,
                 'archive_entries':5363,'changed':len(TARGETS),'preserved':5363-len(TARGETS),
                 'body_size':planned_size,'body_original_prefix_sha256':EXPECTED['image_body.bin'],
                 'sha256':{'image_info.psb.m':sha(compiled),'image_body.bin':h.hexdigest() if not a.verify_only else None}}
        out=dest/'image-receipt.json' if not a.verify_only else dest/(output.name+'-receipt.json')
        with out.open('x',encoding='utf-8') as f: json.dump(receipt,f,indent=2);f.write('\n')
        print(json.dumps({k:v for k,v in receipt.items() if k!='decoded_sha256'},indent=2))

if __name__=='__main__':
    main()
