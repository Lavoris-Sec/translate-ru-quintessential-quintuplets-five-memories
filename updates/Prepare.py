"""Build changed data on the maintainer's PC before publishing a signed Beta."""
import argparse,subprocess,sys,json,tempfile,shutil
from pathlib import Path
from Publish import CANDIDATE,HERE,ROOT,inspect_manifest,check,files,sha,read,require
import Portable as build
import Release as r

def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT,text=True,encoding='utf8').strip()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stock',type=Path,default=ROOT/'work/stock-local')
    parser.add_argument('--tools',type=Path,default=ROOT.parent/'tools/FreeMote')
    parser.add_argument('--notes')
    parser.add_argument('--interactive',action='store_true')
    parser.add_argument('--version')
    parser.add_argument('--publish',action='store_true',help='Commit the catalog and publish Beta through GitHub Actions')
    parser.add_argument('--check-only',action='store_true')
    args=parser.parse_args()
    require(not (args.publish and args.check_only),'Choose one operation')
    if args.interactive:
        require(not (args.publish or args.check_only or args.notes),'Choose one operation')
    else:
        require(args.notes and args.notes.strip() and len(args.notes)<=1500,'Empty or overlong notes')
    current=inspect_manifest(CANDIDATE)
    packets=check()
    changed={k for k in packets if sha(packets[k])!=current['components'][k]}
    major,minor,patch=map(int,current['version'].split('.'))
    version=args.version or f'{major}.{minor}.{patch+1}'
    print('Version',version,'changed:',sorted(changed))
    if not changed:
        print('Изменений в каталогах нет. Публиковать нечего.')
        return
    if args.check_only:return
    if args.interactive:
        args.notes=input('Что изменилось для игроков? ').strip()
        require(args.notes and len(args.notes)<=1500,'Empty or overlong notes')
        if input(f'Собрать, подписать и отправить Beta {version} в main? Введите ДА для подтверждения. ').strip().lower()!='да':
            print('Отменено.')
            return
        args.publish=True
    require(git('branch','--show-current')=='main','Switch to main')
    require(not git('diff','--cached','--name-only'),'Commit staged work separately')
    require(not git('diff','--name-only','HEAD','--','updates','docs/archive-hashes.json'),'Finish the previous release first')
    require(not git('diff','--name-only','HEAD','--','scripts','installer',':(exclude)**/*.json',':(exclude)**/manual.txt'),'Installer code changed, review before signing')
    archive=ROOT/'docs/archive-hashes.json'
    plan=json.loads(read(archive))
    require(plan['after']==current['after'],'Mismatched baseline')
    stock=args.stock.resolve()
    for n,h in r.STOCK.items():r.OPS['match'](stock/n,h)
    build.TOOLS=args.tools.resolve()
    build.PWSH=Path(shutil.which('pwsh.exe') or 'pwsh.exe')
    with tempfile.TemporaryDirectory(dir=ROOT/'work',prefix='prepare-') as tmp:
        build.WORK=Path(tmp)/'out'
        result=build.partial(stock,changed,reference=False)
        for part,path in result.items():
            for n in r.NAMES:
                if n.startswith(part+'_'):plan['after'][n]=r.OPS['digest'](path/n)
        if 'scenario' in changed:
            subprocess.run(['node',ROOT/'scripts/Verify-Scenario.cjs',build.WORK/'scenario-input/scenario/scenario',
                            result['scenario']/'check/scenario/scenario'],check=True)
    require(check()==packets,'Inputs changed during build')
    old=archive.read_bytes()
    previous=CANDIDATE.read_bytes()
    try:
        archive.write_text(json.dumps(plan,indent=2)+'\n','utf8')
        subprocess.run([sys.executable,'-B',HERE/'Publish.py','sign','--version',version,'--notes',args.notes],check=True)
    except BaseException:
        archive.write_bytes(old)
        CANDIDATE.write_bytes(previous)
        raise
    print('Signed Beta',version)
    if args.publish:
        paths=['docs/archive-hashes.json','updates/candidate.json']
        for k in changed:paths.extend(files()[k])
        git('add','--',*paths)
        git('commit','-m','Beta '+version+' '+args.notes[:100])
        subprocess.run(['git','push','origin','main'],cwd=ROOT,check=True)
if __name__=='__main__':main()
