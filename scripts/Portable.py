"""Offline installer backend. No network, no changes to system PATH."""
import json, os, sys, subprocess, re
from pathlib import Path
import Release as r

ROOT=r.ROOT
TOOLS=ROOT/'tools/FreeMote'
WORK=ROOT/'work/build'
EXPECTED=r.read(ROOT/'docs/archive-hashes.json')
def note(text):
    print('>> '+text,flush=True)

def scenario(stock):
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
    subprocess.run([ROOT/'tools/ps/pwsh.exe','-NoProfile','-File',ROOT/'scripts/graphics/motion/build.ps1',
                    src,built,TOOLS,'-Parts','scenario'],check=True)
    for name in ('scenario_body.bin','scenario_info.psb.m'):
        r.OPS['match'](built/name,EXPECTED['after'][name])

def main():
    mode,location=sys.argv[1:]
    game=Path(location)
    target=r.OPS['game'](game)
    r.OPS['closed']()
    if mode=='restore':
        for b in sorted(game.parent.parent.glob('goto02-original-*'),reverse=True):
            if (b/'restored.json').exists() or not (b/'prepared.json').is_file():continue
            record=r.read(b/'prepared.json')
            if record.get('target','').casefold()==str(target).casefold() and record.get('plan',{}).get('before')==r.STOCK:
                note('Возвращаем оригиналы из '+str(b))
                r.apply('restore',game,b)
                return
        raise ValueError('Не найден резерв этой установки в steamapps.')
    r.check(mode=='install','Режим')
    note('Сверяем исходные файлы Steam')
    live={n:r.OPS['digest'](target/n) for n in r.NAMES}
    if live==EXPECTED['after']:
        note('Эта версия перевода уже установлена.')
        return
    r.check(live==r.STOCK,'Файлы отличаются от оригинала. Сначала верните исходную версию игры.')
    note('Создаём интерфейс и текстуры')
    subprocess.run([ROOT/'tools/ps/pwsh.exe','-NoProfile','-File',ROOT/'scripts/graphics/Build-Graphics.ps1',
                    '-Stock',target,'-FreeMote',TOOLS,'-Work',WORK,'-Python',sys.executable],check=True)
    note('Проверяем 413 надписей')
    subprocess.run([sys.executable,'-B',ROOT/'scripts/graphics/motion/Verify-Graphics.py',
                    WORK,TOOLS,WORK/'motion-built'],check=True)
    scenario(target)
    note('Проверяем все пять пар архивов')
    release=r.seal(WORK)
    r.check(r.read(release/'release-manifest.json')==EXPECTED,'Сборка отличается от проверенной. Файлы игры не заменены.')
    note('Сохраняем оригиналы и устанавливаем перевод')
    r.install(game,release)
    note('Перевод установлен. Выберите английский язык игры в Steam.')

if __name__=='__main__':
    try:main()
    except Exception as e:
        note(str(e))
        raise
