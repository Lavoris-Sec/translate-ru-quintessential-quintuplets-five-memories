"""Build, verify and install a local Russian patch for Steam 2507620."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
OPS = runpy.run_path(str(SCRIPTS/'graphics/Install-Prepared.py'))
NAMES = OPS['NAMES']
STOCK = OPS['STOCK']

def check(condition, message):
    if not condition:
        raise ValueError(message)

def read(path):
    return json.loads(path.read_text('utf-8-sig'))

def build(stock, tools, work):
    stock = OPS['safe'](stock)
    tools = OPS['safe'](tools)
    work = work.resolve()
    check(work.parent == ROOT/'work' and not work.exists(), 'Нужна новая папка внутри work.')
    check(not sys.flags.optimize, 'Отключите оптимизацию Python.')
    check(not work.is_relative_to(stock.parent) or stock.name.lower()!='windata',
          'Распакуйте установщик вне папки игры.')
    for line in (ROOT/'requirements.txt').read_text('utf8').splitlines():
        name,version = line.split('==')
        check(importlib.metadata.version(name)==version, 'Установите '+line)
    for exe in ('pwsh.exe','node.exe'):
        check(shutil.which(exe), 'Не найден '+exe)
    for exe in ('PsBuild.exe','PsbDecompile.exe','EmtConvert.exe'):
        check((tools/exe).is_file(), 'Нет файла '+str(tools/exe))
    for n in NAMES:
        OPS['match'](stock/n,STOCK[n])
    env = dict(os.environ,PYTHONUTF8='1',PYTHONOPTIMIZE='0',PYTHONDONTWRITEBYTECODE='1')
    for stage in ('graphics/Build-Graphics.ps1','Build-Scenario.ps1'):
        print('Сборка',stage,flush=True)
        args = ['pwsh.exe','-NoProfile','-File',SCRIPTS/stage,'-Stock',stock,'-FreeMote',tools,'-Work',work]
        if stage.startswith('graphics'):
            args.extend(['-Python',sys.executable])
        subprocess.run(args,cwd=ROOT,env=env,check=True)
    subprocess.run([sys.executable,'-B',SCRIPTS/'graphics/motion/Verify-Graphics.py',
                    work,tools,work/'motion-built'],cwd=ROOT,env=env,check=True)
    return seal(work)

def seal(work):
    cfg = work/'config-built/check/config/config'
    expected = work/'motion-generation/edited/config/config'
    for f in [expected/'text.psb.m.json', *expected.glob('oki*_subtitle.psb.m.json')]:
        check(read(f)==read(cfg/f.name), 'Изменился текст '+f.name)
    ui = read(cfg/'text.psb.m.json')
    for key,value in read(SCRIPTS/'graphics/motion/config.json').items():
        check(ui[key][1]==value,key)
    for name,row in read(ROOT/'translation/subtitles/oki-ru.json').items():
        check([s[6] for s in read(cfg/name)[1:]]==row['ru'],name)
    dest = work/'release'
    dest.mkdir()
    after = {}
    for n in NAMES:
        part = n.split('_')[0]
        folder = work/(part+'-built')
        f = folder/n
        after[n] = OPS['digest'](f)
        if part in ('image','motion'):
            check(read(folder/(part+'-receipt.json'))['sha256'][n]==after[n],n)
        if n.endswith('.bin'):
            check(after[n]!=STOCK[n],'Архив не изменился '+n)
        f.rename(dest/n)
    OPS['write'](dest/'release-manifest.json',dict(before=STOCK,after=after,steam_build='13840887'))
    print('Проверенная сборка',dest,flush=True)
    return dest

def install(game, release):
    target = OPS['game'](game)
    OPS['closed']()
    release = OPS['safe'](release)
    plan = OPS['stage_meta'](read(release/'release-manifest.json'))
    parent = target.parent.parent.parent
    backup = parent/('goto02-original-'+datetime.now().strftime('%Y%m%d-%H%M%S'))
    print('Оригиналы будут сохранены в',backup,flush=True)
    with tempfile.TemporaryDirectory(prefix='goto02-stage-',dir=parent) as tmp:
        stage = Path(tmp)
        for n in NAMES:
            OPS['match'](target/n,STOCK[n])
            shutil.copyfile(release/n,stage/n)
            OPS['match'](stage/n,plan['after'][n])
        OPS['write'](stage/'release-manifest.json',plan)
        apply('install',game,backup,'--stage',stage)
    return backup

def apply(action,game,backup,*args):
    subprocess.run([sys.executable,'-B',SCRIPTS/'graphics/Install-Prepared.py',action,game,backup,*args,'--yes'],check=True)

def choose(title,initial=None):
    from tkinter import filedialog
    p = filedialog.askdirectory(title=title,initialdir=initial,mustexist=True)
    if not p:
        raise SystemExit('Отменено')
    return Path(p)

def runtime():
    # Keep the optional pip installation local to this checkout.
    for python in (Path(sys.executable),ROOT/'work/venv/Scripts/python.exe'):
        if not python.is_file():
            continue
        test = subprocess.run([python,'-c',
            "from importlib.metadata import version; import PIL,cv2,numpy,fontTools; "
            "raise SystemExit(any(version(n)!=v for n,v in "
            "(s.split('==') for s in open('requirements.txt').read().splitlines())))"],
            cwd=ROOT,stderr=subprocess.DEVNULL)
        if test.returncode==0:
            return python
    print((ROOT/'requirements.txt').read_text('utf8'))
    if input('Скачать эти библиотеки из PyPI в work/venv? Введите 1 для согласия\n> ').strip()!='1':
        raise SystemExit('Отменено')
    venv=ROOT/'work/venv'
    subprocess.run([sys.executable,'-m','venv',venv],check=True)
    python=venv/'Scripts/python.exe'
    subprocess.run([python,'-m','pip','install','--only-binary=:all:','-r',ROOT/'requirements.txt'],check=True)
    return python

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',nargs='?',choices=['build','install','restore'])
    parser.add_argument('--stock',type=Path)
    parser.add_argument('--tools',type=Path)
    parser.add_argument('--work',type=Path)
    parser.add_argument('--game',type=Path)
    parser.add_argument('--release',type=Path)
    parser.add_argument('--backup',type=Path)
    parser.add_argument('--yes',action='store_true')
    a=parser.parse_args()
    interactive = not a.action
    if interactive:
        a.action={'1':'install','2':'restore','3':'build'}.get(input('1. Установить перевод\n2. Вернуть оригиналы\n3. Только собрать\n> ').strip())
        if not a.action:
            raise SystemExit('Отменено')
    if interactive and a.action!='restore':
        python=runtime()
        if python!=Path(sys.executable):
            raise SystemExit(subprocess.call([python,'-B',__file__,a.action]))
    if a.action!='build':
        game=a.game or choose('Папка Steam с игрой, steamapps/common/goto02')
        target=OPS['game'](game)
        OPS['closed']()
        print('Выбрана игра',target)
        if a.action=='restore':
            backup=a.backup or choose('Папка goto02-original с файлом prepared.json',game.parent.parent)
            print('Восстановление из',backup)
        if not a.yes and input('Для замены файлов введите 1 и нажмите Enter\n> ').strip()!='1':
            raise SystemExit('Отменено')
        if a.action=='restore':
            return apply('restore',game,backup)
        for n in NAMES:
            OPS['match'](target/n,STOCK[n])
    if a.action=='build' or not a.release:
        stock=(a.stock or choose('Папка windata с чистыми архивами')) if a.action=='build' else target
        tools=a.tools or choose('Папка FreeMote с PsBuild.exe')
        if a.action=='install':
            same=ROOT.drive.casefold()==target.drive.casefold()
            check(shutil.disk_usage(ROOT).free >= (30 if same else 24)*1024**3,
                  'Мало места на диске сборки. Нужно 30 ГиБ при установке на том же диске или 24 ГиБ на отдельном.')
            check(shutil.disk_usage(target).free >= 6*1024**3,'На диске игры нужно 6 ГиБ.')
        work=a.work or ROOT/'work'/datetime.now().strftime('build-%Y%m%d-%H%M%S')
        a.release=build(stock,tools,work)
    if a.action=='install':
        install(game,a.release)
        print('Готово. Запустите игру через Steam на английском языке.')

if __name__=='__main__':
    try:
        main()
    except Exception as e:
        print('Ошибка.',e,file=sys.stderr)
        sys.exit(1)
