"""Replace only changed pairs. The first Steam backup remains the restore source."""
from pathlib import Path
import os,shutil,tempfile
import Release as r

ops=r.OPS

def active(target):
    for b in sorted(target.parent.parent.parent.glob('goto02-original-*'),reverse=True):
        if (b/'restored.json').exists() or not (b/'prepared.json').is_file():continue
        record=ops['read'](b/'prepared.json')
        if record['target'].casefold()==str(target).casefold():
            ops['stage_meta'](record['plan'])
            return ops['safe'](b),record
    return None,None

def save(path,data):
    staging=path.with_suffix('.next')
    if staging.exists():staging.unlink()
    ops['write'](staging,data)
    os.replace(staging,path)

def recover(target,b):
    marker=b/'transaction.json'
    if not marker.exists():return
    tx=ops['read'](marker)
    before=ops['stage_meta'](tx['old'])
    after=ops['stage_meta'](tx['new'])
    current=ops['read'](b/'prepared.json')['plan']
    r.check(current in [before,after],'Несогласованная запись обновления')
    if current==before:
        for n in r.NAMES:
            prev,now=before['after'][n],after['after'][n]
            if prev==now or ops['digest'](target/n)==prev:continue
            ops['match'](target/n,now)
            ops['match'](b/('undo-'+n),prev)
            ops['closed']()
            ops['replace'](target/n,b/('undo-'+n),None)
    for n in r.NAMES:ops['match'](target/n,current['after'][n])
    for n in r.NAMES:(b/('undo-'+n)).unlink(missing_ok=True)
    marker.unlink()

def commit(target,b,record,plan,outputs):
    old=ops['stage_meta'](record['plan'])
    ops['stage_meta'](plan)
    names=[n for n in r.NAMES if n.split('_')[0] in outputs]
    r.check(all(n in names or old['after'][n]==plan['after'][n] for n in r.NAMES),'Неполный комплект')
    with tempfile.TemporaryDirectory(prefix='goto02-update-',dir=b.parent) as tmp:
        stage=Path(tmp)
        for n in names:
            ops['match'](b/n,r.STOCK[n])
            shutil.copyfile(outputs[n.split('_')[0]]/n,stage/n)
            ops['match'](stage/n,plan['after'][n])
        ops['closed']()
        ops['write'](b/'transaction.json',dict(old=old,new=plan))
        try:
            for n in names:
                if old['after'][n]==plan['after'][n]:continue
                ops['match'](target/n,old['after'][n])
                ops['closed']()
                ops['replace'](target/n,stage/n,b/('undo-'+n))
                ops['match'](b/('undo-'+n),old['after'][n])
            for n in r.NAMES:ops['match'](target/n,plan['after'][n])
            save(b/'prepared.json',dict(record,plan=plan))
        finally:
            recover(target,b)
