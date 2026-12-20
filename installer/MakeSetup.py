"""Package local clean CPython 3.11, toolkit archives and pinned wheels offline."""
import argparse,hashlib,zipfile,sys,subprocess,re,shutil,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/portable'
NAME='QQ-FiveMemories-RU-Setup.exe'
HERE=ROOT/'installer'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def unpack(z,file,prefix,h):
    if digest(file)!=h:raise ValueError(file)
    with zipfile.ZipFile(file) as src:
        for i in src.infolist():
            if i.is_dir():continue
            if '..' in Path(i.filename).parts or ':' in i.filename or i.filename.startswith(('/','\\')):raise ValueError(i)
            z.writestr(prefix+i.filename,src.read(i))
def main():
    a=argparse.ArgumentParser()
    a.add_argument('--powershell',type=Path,required=True)
    a.add_argument('--freemote',type=Path,required=True)
    a.add_argument('--wheels',type=Path,required=True)
    x=a.parse_args()
    if sys.version_info[:3]!=(3,11,9):raise RuntimeError('Use clean CPython 3.11.9 x64')
    py=Path(sys.base_prefix)
    OUT.mkdir(exist_ok=True,parents=True)
    payload=OUT/'payload.zip'
    with zipfile.ZipFile(payload,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        unpack(z,x.powershell,'tools/ps/','7c74e03b20a75b59715847439d046a6214b1863ee79b187872980f139bb4a05f')
        unpack(z,x.freemote,'tools/FreeMote/','831fe10f2afe0b630dcd16b55078a79a8990b22470bf5dc4fc1a13b96ff915eb')
        for line in (HERE/'wheels.sha256').read_text().splitlines():
            h,f=line.split()
            unpack(z,x.wheels/f,'runtime/Lib/site-packages/',h)
        for f in ('python.exe','python3.dll','python311.dll','LICENSE.txt','vcruntime140.dll','vcruntime140_1.dll'):
            z.write(py/f,'runtime/'+f)
        for folder in ('DLLs','Lib'):
            for f in sorted((py/folder).rglob('*')):
                rel=f.relative_to(py)
                if set(rel.parts)&{'__pycache__','test','tests','site-packages','ensurepip','tkinter','idlelib','venv'}:continue
                if f.is_file() and f.suffix in ('.pyd','.dll','.py','.txt') and not f.name.startswith(('_test','_tkinter')):
                    z.write(f,'runtime/'+rel.as_posix())
        files=['scripts/Upgrade.py','scripts/Channels.py','updates/candidate.json','scripts/Release.py','scripts/Portable.py','scripts/Apply-OkiSubtitles.py','scripts/rebuild/Patch-HummingFont.py','scripts/rebuild/Opening.py','scripts/rebuild/opening.json',
               'docs/archive-hashes.json','requirements.txt','installer/NOTICE.txt']
        for d in ['scripts/graphics','translation']:
            files.extend(f.relative_to(ROOT).as_posix() for f in sorted((ROOT/d).rglob('*'))
                         if f.is_file() and f.suffix in ('.py','.ps1','.json','.txt'))
        for f in files:z.write(ROOT/f,f)
    exe=OUT/NAME
    csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    subprocess.run([csc,'/nologo','/target:winexe','/win32icon:'+str(HERE/'fish.ico'),'/platform:x64','/optimize+','/codepage:65001',
                    '/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll',
                    '/r:System.Web.Extensions.dll','/r:System.Windows.Forms.dll','/r:System.Drawing.dll','/out:'+str(exe),
                    '/resource:'+str(payload)+',payload.zip','/resource:'+str(ROOT/'updates/public.xml')+',public.xml','/resource:'+str(ROOT/'updates/candidate.json')+',candidate.json',HERE/'InstallerWindow.cs',HERE/'Feed.cs',HERE/'Setup.cs'],check=True,cwd=OUT)
    (OUT/(NAME+'.sha256')).write_text(digest(exe)+'  '+NAME+'\n','ascii')
    print(exe,digest(exe))
if __name__=='__main__':main()
