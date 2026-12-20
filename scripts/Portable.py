"""Local rebuild backend. Signed data is checked by the launcher before use."""
import shutil, json, os, sys, subprocess, re
from pathlib import Path
import Release as r

ROOT=r.ROOT
TOOLS=ROOT/'tools/FreeMote'
PWSH=ROOT/'tools/ps/pwsh.exe'
WORK=ROOT/'work/build'
EXPECTED=r.read(ROOT/'docs/archive-hashes.json')
def note(text):
    print('>> '+text,flush=True)

def scenario(stock,reference=True):
    note('Распаковка сценариев')
    src=WORK/'scenario-input'
    raw=src/'scenario'
    raw.mkdir(parents=True)
    with (WORK/'scenarios.log').open('wb') as log:
        subprocess.run([TOOLS/'PsbDecompile.exe','info-psb','-k','523aad2de7132','-l','131',
                        '-o',raw,stock/'scenario_info.psb.m','-a'],stdout=log,check=True)
    base=raw/'scenario'
    index=base/'scenelist.scn.m.json'
    listing=r.read(index)
    entries={(x['storage'],x['target']):x for x in listing['list'] if x.get('selects')}
    patches={}
    for f in sorted((ROOT/'translation').glob('goto02-*.json')):
        for row in r.read(f):
            name=row.get('file',f.stem.split('-')[1])
            patches.setdefault(name,[]).append(row)
    patches['op_01_01'].append(dict(scene=2,label='*dummyselect1',choices=[
        'Признаться Итике','Признаться Нино','Признаться Мику','Признаться Ёцубе',
        'Признаться Ицуки','Никому не признаваться']))
    def language(a,t):
        a['text']=t
        a['searchtext']=a['speechtext']=t.replace('\\n',' ')
        if 'textlength' in a:a['textlength']=len(t)
    # The reference choice editor writes whole numbers as JSON integers.
    # Preserve that distinction because PSB stores integer and float tags separately.
    def whole(f):
        v=float(f)
        return int(v) if v.is_integer() else v
    def save(p,data,choice=False):
        if choice:
            data=json.loads(json.dumps(data),parse_float=whole)
        p.write_text(json.dumps(data,ensure_ascii=False),'utf8')
    count=choices=prompts=0
    note('Перевод реплик и вариантов выбора')
    for n,rows in patches.items():
        path=base/(n+'.txt.scn.m.json')
        doc=r.read(path)
        for row in rows:
            scene=doc['scenes'][row['scene']]
            if 'choices' in row:
                r.check(scene['label']==row['label'],n)
                for obj in (scene,entries[n+'.txt',row['label']]):
                    for v,t in zip(obj['selects'],row['choices'],strict=True):
                        language(v['language'][1],t)
                choices+=len(row['choices'])
                if row.get('prompt'):
                    info=scene['selectInfo']['language'][1]
                    prompt=row['prompt']
                    language(info,prompt['translation'])
                    if prompt.get('speaker') and isinstance(info.get('disp'),str):
                        info['disp']=prompt['speaker']
                    prompts+=1
                continue
            values=scene['texts'][row['text']][1]
            t=row['translation']
            flat=t.replace('\\n',' ')
            if row.get('createEnglishSlot') and values[1] is None:
                values[1]=[row['speaker'],t,len(flat)]
            en=values[1]
            if row.get('speaker'):en[0]=row['speaker']
            en[1]=t
            for j in (3,4):
                if len(en)>j:en[j]=flat
            count+=1
        save(path,doc,any("choices" in row for row in rows))
    save(index,listing,True)
    r.check((count,choices,prompts)==(21556,624,134),'Неполный каталог')
    subprocess.run([sys.executable,'-B',ROOT/'scripts/rebuild/Opening.py',base],check=True)
    built=WORK/'scenario-built'
    note('Упаковка и сверка сценарного архива')
    subprocess.run([PWSH,'-NoProfile','-File',ROOT/'scripts/graphics/motion/build.ps1',
                    src,built,TOOLS,'-Parts','scenario'],check=True)
    if not reference:return
    for name in ('scenario_body.bin','scenario_info.psb.m'):
        r.OPS['match'](built/name,EXPECTED['after'][name])

def partial(stock,parts,reference=True):
    """Reuse only pristine inputs. No archive from the network is ever installed."""
    ps=[PWSH,'-NoProfile','-File']
    gfx=ROOT/'scripts/graphics'
    py=[sys.executable,'-B']
    def run(*cmd):subprocess.run(cmd,check=True)
    if 'motion' in parts:
        note('Пересобираем интерфейс')
        run(*ps,gfx/'Build-Graphics.ps1','-Stock',stock,'-FreeMote',TOOLS,'-Work',WORK,'-Python',sys.executable,'-MotionOnly')
        run(*py,gfx/'motion/Verify-Graphics.py',WORK,TOOLS,WORK/'motion-built')
    else:WORK.mkdir(parents=True)
    if 'scenario' in parts:scenario(stock,reference)
    if 'config' in parts:
        note('Пересобираем системные сообщения и субтитры')
        base=WORK/'cfg/config'
        base.mkdir(parents=True)
        run(TOOLS/'PsbDecompile.exe','info-psb','-k','523aad2de7132','-l','131','-o',base,stock/'config_info.psb.m','-a')
        src=base/'config'
        dest=WORK/'cfg-edited/config'
        shutil.copytree(base,dest)
        text=dest/'config/text.psb.m.json'
        doc=r.read(text)
        def tags(t):return sorted(re.findall(r'%+C|%s|\$\{\w+\}',t))
        for k,v in r.read(gfx/'motion/config.json').items():
            r.check(v and tags(v)==tags(doc[k][1]),k)
            doc[k][1]=v
        text.write_text(json.dumps(doc,ensure_ascii=False),'utf8')
        run(*py,ROOT/'scripts/Apply-OkiSubtitles.py',src,dest/'config')
        # Match the full build: reuse every unaffected packed member verbatim.
        mixed=WORK/'cfg-packed/config'
        mixed.mkdir(parents=True)
        run(TOOLS/'PsbDecompile.exe','info-psb','-k','523aad2de7132','-l','131','-o',mixed,stock/'config_info.psb.m')
        for key in ['text']+[f'oki{i:02}_subtitle' for i in range(1,15)]:
            file=key+'.psb.m'
            for ext in ('.json','.resx.json'):
                shutil.copyfile(dest/'config'/(file+ext),mixed/'config'/(file+ext))
            (mixed/'config'/file).unlink()
        run(*ps,gfx/'motion/build.ps1',mixed.parent,WORK/'config-built',TOOLS,'-Parts','config')
    if 'image' in parts:
        note('Пересобираем руководство и иллюстрации')
        run(*py,gfx/'image/patch_image.py',stock,WORK/'image-built',TOOLS,gfx/'image/recipe','--scratch',WORK)
    if 'font' in parts:
        run(*py,ROOT/'scripts/rebuild/Patch-HummingFont.py',stock,TOOLS,WORK/'font-built')
    return {p:WORK/(p+'-built') for p in parts}

def main():
    import Upgrade,Channels
    mode,location=sys.argv[1:]
    game=Path(location)
    target=r.OPS['game'](game)
    r.OPS['closed']()
    backup,record=Upgrade.active(target)
    if backup:Upgrade.recover(target,backup)
    if mode=='restore':
        r.check(backup,'Не найден резерв этой установки в steamapps.')
        note('Возвращаем оригиналы из '+str(backup))
        r.apply('restore',game,backup)
        return
    r.check(mode=='install','Режим')
    folder=ROOT/'incoming'
    if folder.exists():
        data=Channels.apply(folder)
        EXPECTED['after']=data['after']
    else:
        import base64
        data=json.loads(base64.b64decode(r.read(ROOT/'updates/candidate.json')['payload']))
    plan=dict(EXPECTED,version=data['version'])
    note('Сверяем файлы Steam')
    live={n:r.OPS['digest'](target/n) for n in r.NAMES}
    if live==EXPECTED['after']:
        note('Эта версия перевода уже установлена.')
        return
    if live!=r.STOCK:
        r.check(backup and live==record['plan']['after'],'Нужна исходная копия или резерв предыдущей установки. Файлы не заменены.')
        r.check(folder.exists(),'Нет подтверждённого сетевого обновления. Установленный перевод сохранён.')
        for n in r.NAMES:r.OPS['match'](backup/n,r.STOCK[n])
        parts={n.split('_')[0] for n,h in live.items() if h!=EXPECTED['after'][n]}
        note('Обновляем компоненты: '+', '.join(sorted(parts)))
        outputs=partial(backup,parts)
        Upgrade.commit(target,backup,record,plan,outputs)
        note('Обновление установлено. Оригиналы сохранены.')
        return
    note('Создаём интерфейс и текстуры')
    subprocess.run([PWSH,'-NoProfile','-File',ROOT/'scripts/graphics/Build-Graphics.ps1',
                    '-Stock',target,'-FreeMote',TOOLS,'-Work',WORK,'-Python',sys.executable],check=True)
    note('Проверяем 413 надписей')
    subprocess.run([sys.executable,'-B',ROOT/'scripts/graphics/motion/Verify-Graphics.py',
                    WORK,TOOLS,WORK/'motion-built'],check=True)
    scenario(target)
    note('Проверяем все пять пар архивов')
    release=r.seal(WORK)
    r.check(r.read(release/'release-manifest.json')==EXPECTED,'Сборка отличается от проверенной. Файлы игры не заменены.')
    note('Сохраняем оригиналы и устанавливаем перевод')
    (release/'release-manifest.json').write_bytes(Channels.encode(plan))
    r.install(game,release)
    note('Перевод установлен. Выберите английский язык игры в Steam.')

if __name__=='__main__':
    try:main()
    except Exception as e:
        note(str(e))
        raise
