"""Exercise the actual installer only inside an isolated fake Steam library."""
import argparse
from pathlib import Path
import tempfile
import shutil
import Release as release

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stock',type=Path)
    parser.add_argument('release',type=Path)
    args=parser.parse_args()
    base=release.ROOT/'work'
    base.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='install-test-',dir=base) as tmp:
        steam=Path(tmp)/'steamapps'
        game=steam/'common/goto02'
        target=game/'windata'
        target.mkdir(parents=True)
        (game/'5toubun2_steam.exe').touch()
        (steam/'appmanifest_2507620.acf').write_text(
            '"appid" "2507620"\n"buildid" "13840887"\n"installdir" "goto02"\n','utf8')
        for n in release.NAMES:
            release.OPS['match'](args.stock/n,release.STOCK[n])
            shutil.copyfile(args.stock/n,target/n)
        def expect_refusal():
            try:
                release.install(game,args.release)
            except ValueError as exc:
                if 'Unexpected archive bytes' in str(exc):
                    return
                raise
            raise RuntimeError('Unexpected acceptance of modified files')
        first=target/release.NAMES[0]
        original=first.read_bytes()
        first.write_bytes(original+b'X')
        expect_refusal()
        first.write_bytes(original)
        backup=release.install(game,args.release)
        plan=release.read(args.release/'release-manifest.json')
        for n in release.NAMES:
            release.OPS['match'](target/n,plan['after'][n])
            release.OPS['match'](backup/n,release.STOCK[n])
        expect_refusal()
        release.apply('restore',game,backup)
        for n in release.NAMES:
            release.OPS['match'](target/n,release.STOCK[n])
        print('PASS: invalid input, install, backup, repeat refusal and restore')

if __name__=='__main__':
    main()
