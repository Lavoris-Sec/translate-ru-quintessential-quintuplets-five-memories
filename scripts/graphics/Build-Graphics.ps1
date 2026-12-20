param([Parameter(Mandatory)][string]$Stock,[Parameter(Mandatory)][string]$FreeMote,[Parameter(Mandatory)][string]$Work,[string]$Python='python.exe',[switch]$MotionOnly)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$workRoot=[IO.Path]::GetFullPath((Join-Path $root 'work'))+'\'
$w=[IO.Path]::GetFullPath($Work);$stock=(Resolve-Path -LiteralPath $Stock).Path;$FreeMote=(Resolve-Path -LiteralPath $FreeMote).Path
if(-not $w.StartsWith($workRoot,[StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $w)){throw 'Choose a new directory under this checkout work/'}
if($stock.StartsWith($w+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Keep stock data outside output.'}
if([IO.DriveInfo]::new([IO.Path]::GetPathRoot($w)).AvailableFreeSpace -lt 24GB){throw 'Reserve at least 24 GiB on the work drive for this developer build.'}
$tools=$PSScriptRoot;$u=Join-Path $tools 'motion';$im=Join-Path $tools 'image'
$null=New-Item -ItemType Directory -Path $w
function N($e,$a){& $e @a;if($LASTEXITCODE){throw "Failed: $e ($LASTEXITCODE)"}}
$m=Join-Path $w 'motion-generation';$null=New-Item -ItemType Directory -Path $m
Push-Location $m
$oldPath=$env:PYTHONPATH;$oldWork=$env:GOTO02_WORK;$oldTools=$env:GOTO02_TOOLS
try{
 foreach($stage in 'base','packed'){foreach($part in 'motion','config'){
  $output=Join-Path $m "$stage\$part";$null=New-Item -ItemType Directory -Path $output
  $a=@('info-psb','-k','523aad2de7132','-l','131','-o',$output,(Join-Path $stock ($part+'_info.psb.m')));if($stage -eq 'base'){$a+='-a'}
  N "$FreeMote\PsbDecompile.exe" $a
 }}
 N $Python @('-B',(Join-Path $u 'ui.py'),'render','base','edited')
 & (Join-Path $u 'build.ps1') (Join-Path $m 'edited') (Join-Path $m 'output') $FreeMote -Parts motion
 $rp=Join-Path $m 'repacked\motion';$null=New-Item -ItemType Directory -Path $rp
 N "$FreeMote\PsbDecompile.exe" @('info-psb','-k','523aad2de7132','-l','131','-o',$rp,(Join-Path $m 'output\motion_info.psb.m'))
 N $Python @('-B',(Join-Path $u 'pack.py'))
 $out=Join-Path $m 'donors';$null=New-Item -ItemType Directory -Path $out
 foreach($k in 'command','dialog','guide','manual','option','saveload','title','cgselect','musicmode','map','move','main_telop2','emotion','scenetitle','loading','scenemove'){[IO.File]::Copy((Join-Path $m "final\motion\motion\$k.psb.m"),(Join-Path $out "$k.psb.m"),$false)}
 N $Python @('-B',(Join-Path $u 'Apply-EndingBadges.py'),(Join-Path $m 'packed\motion\motion\gamemode.psb.m'),(Join-Path $m 'final\motion\motion\gamemode.psb.m'),(Join-Path $out 'gamemode.psb.m'))
 $compact=Join-Path $m 'compact';N $Python @('-B',(Join-Path $u 'Apply-CompactHud.py'),(Join-Path $m 'base\motion\motion'),$compact)
 $one=Join-Path $m 'main-compact-raw.psb';N "$FreeMote\PsBuild.exe" @('-ns','-o',$one,(Join-Path $compact 'main.psb.m.json'))
 N $Python @('-B',(Join-Path $u 'Apply-HudOption.py'),'shared-hud',$one,(Join-Path $out 'main.psb.m'))
 $env:PYTHONPATH=Join-Path $im 'recipe'
 N $Python @('-B',(Join-Path $im 'patch_logo.py'),(Join-Path $m 'packed\motion\motion\logo.psb.m'),(Join-Path $out 'logo.psb.m'),$FreeMote)
 $env:PYTHONPATH=$u;$env:GOTO02_WORK=$m;$env:GOTO02_TOOLS=$FreeMote
 @'
import os
from pathlib import Path
import confession_recipe as c
p=Path(os.environ['GOTO02_WORK'])
for k in ('kokuhaku',):
 raw=(p/'packed'/'motion'/'motion'/f'{k}.psb.m').read_bytes()
 d=c.apply(raw,k,p,Path(os.environ['GOTO02_TOOLS']))
 with (p/'donors'/f'{k}.psb.m').open('xb') as f:f.write(d)
'@ | & $Python -B -
 if($LASTEXITCODE){throw 'Confession donor failed'}
 N $Python @('-B',(Join-Path $tools 'Build-MotionPair.py'),$stock,$FreeMote,$out,(Join-Path $w 'motion-verify-work'),(Join-Path $w 'motion-built'))
 if($MotionOnly){return}
 N $Python @('-B',(Join-Path $root 'scripts\Apply-OkiSubtitles.py'),(Join-Path $m 'base\config\config'),(Join-Path $m 'edited\config\config'))
 foreach($i in 1..14){$n='oki{0:00}_subtitle.psb.m' -f $i;foreach($suffix in '.json','.resx.json'){[IO.File]::Copy((Join-Path $m ('edited\config\config\'+$n+$suffix)),(Join-Path $m ('final\config\config\'+$n+$suffix)),$false)};[IO.File]::Delete((Join-Path $m ('final\config\config\'+$n)))}
 & (Join-Path $u 'build.ps1') (Join-Path $m 'final') (Join-Path $w 'config-built') $FreeMote -Parts config
 $imageScratch=Join-Path $w 'image-scratch';$null=New-Item -ItemType Directory -Path $imageScratch
 N $Python @('-B',(Join-Path $im 'patch_image.py'),$stock,(Join-Path $w 'image-built'),$FreeMote,(Join-Path $im 'recipe'),'--scratch',$imageScratch)
 N $Python @('-B',(Join-Path $root 'scripts\rebuild\Patch-HummingFont.py'),$stock,$FreeMote,(Join-Path $w 'font-built'))
}finally{Pop-Location;$env:PYTHONPATH=$oldPath;$env:GOTO02_WORK=$oldWork;$env:GOTO02_TOOLS=$oldTools}
Write-Host "Built developer archive pairs in $w. Nothing installed."
