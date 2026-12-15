param([Parameter(Mandatory)][string]$GameDirectory,[Parameter(Mandatory)][string]$FreeMoteDirectory,[switch]$VerifyOnly)
$ErrorActionPreference='Stop'
$r=$PSScriptRoot;$s=Join-Path $r 'scripts';$w=Join-Path $GameDirectory 'windata';$q=Join-Path $r 'work'
$g=Get-Item -LiteralPath $GameDirectory
if(-not (Test-Path -LiteralPath (Join-Path $g.FullName '5toubun2_steam.exe') -PathType Leaf)){throw 'Invalid Steam game folder'}
$m=Join-Path $g.Parent.Parent.FullName 'appmanifest_2507620.acf';$v=Get-Content -LiteralPath $m -Raw
foreach($kv in @(@('appid','2507620'),@('installdir',$g.Name),@('buildid','13840887'))){$rx='(?m)^\s*"'+[regex]::Escape($kv[0])+'"\s+"'+[regex]::Escape($kv[1])+'"\s*$';if(([regex]::Matches($v,$rx)).Count -ne 1){throw "Unexpected Steam manifest field: $($kv[0])"}}
$before=@{'font_info.psb.m'='12a2daa554b058da952696d37425a953874264508e6b351e8230156d50a7d2ff';'font_body.bin'='e8523782af18a73cee8fe2a12b102d17e286660237d57067d92318bc2c808c17';'scenario_info.psb.m'='765a1ce6d0852d7a4f3cf46d71e804c88e03114ded9f1a6c9d27797ea22a31a1';'scenario_body.bin'='61eb484a22d816bf4c3316696621c5df222e0bc6b0617e8f1c2d850798bba8fb';'config_info.psb.m'='8a844d79dc3be26f8c9c0d8b850ae35ab289974ef1b2f362c41880917ae518fd';'config_body.bin'='4bda00edbe42120ba5f525d915ab4dadc5f26251c6c62ed978f885928a6b0f83'}
function Closed{if(Get-Process -Name '5toubun2_steam' -ErrorAction SilentlyContinue){throw 'Close the game first.'}}
Closed
if([IO.DriveInfo]::new([IO.Path]::GetPathRoot($r)).AvailableFreeSpace -lt 1GB){throw 'At least 1 GiB free required on the work drive for this text preview.'}
foreach($n in $before.Keys){if((Get-FileHash -LiteralPath (Join-Path $w $n)).Hash -ne $before[$n]){throw "Unknown or already patched archive: $n. Restore the original Steam files first."}}
$node=(Get-Command node.exe -ErrorAction SilentlyContinue).Source;$python=(Get-Command python.exe -ErrorAction SilentlyContinue).Source
if(-not $node -or -not $python){throw 'This internal preview requires local Node.js and Python 3.11 in PATH. No files have been installed.'}
$decomp=Join-Path $FreeMoteDirectory 'PsbDecompile.exe';$build=Join-Path $FreeMoteDirectory 'PsBuild.exe';$p=Join-Path $q 'prepared';$o=Join-Path $q 'packed';$verify=Join-Path $q 'verified'
$null=New-Item -ItemType Directory -Path $p,$o,$verify
function Native($exe,$argv){& $exe @argv;if($LASTEXITCODE){throw "Failed: $exe ($LASTEXITCODE)"}}
foreach($key in 'scenario','config'){Native $decomp @('info-psb','-k','523aad2de7132','-l','131','-o',$p,'-a',(Join-Path $w ($key+'_info.psb.m')))}
$sc=Join-Path $p 'scenario';$cfg=Join-Path $p 'config';$cc=Join-Path $q 'config-clean';$null=New-Item -ItemType Directory -Path $cc
foreach($i in 1..14){$n='oki{0:00}_subtitle.psb.m.json' -f $i;[IO.File]::Copy((Join-Path $cfg $n),(Join-Path $cc $n),$false)}
& (Join-Path $s 'Apply-AllDialogues.ps1') -ScenarioRoot $sc
foreach($cat in Get-ChildItem (Join-Path $r 'translation\goto02-*-choices.json')){Native $node @((Join-Path $s 'Apply-ChoiceCatalog.cjs'),$sc,$cat.FullName)}
Native $node @((Join-Path $s 'Apply-ConfessionChoices.cjs'),$sc)
Native $python @((Join-Path $s 'Apply-OkiSubtitles.py'),$cc,$cfg)
Push-Location $o;try{foreach($key in 'scenario','config'){Native $build @('info-psb',(Join-Path $p ($key+'_info.psb.m.json')))}}finally{Pop-Location}
foreach($key in 'scenario','config'){Native $decomp @('info-psb','-k','523aad2de7132','-l','131','-o',$verify,'-a',(Join-Path $o ($key+'_info.psb.m')))}
Native $python @((Join-Path $s 'Verify-Preview.py'),$p,$verify)
$font=Join-Path $q 'font-checked'
Native $python @((Join-Path $s 'Patch-HummingFont.py'),$w,$FreeMoteDirectory,$font)
foreach($n in 'font_info.psb.m','font_body.bin'){[IO.File]::Copy((Join-Path $font $n),(Join-Path $o $n),$false)}
$after=@{};foreach($n in $before.Keys){$after[$n]=(Get-FileHash -LiteralPath (Join-Path $o $n)).Hash.ToLowerInvariant()}
@{steam_build='13840887';before=$before;after=$after}|ConvertTo-Json -Depth 10|Set-Content -LiteralPath (Join-Path $o 'release-manifest.json') -Encoding utf8
if($VerifyOnly){Write-Host "Verified prepared preview only: $o";return}
Closed
$state=Join-Path $env:LOCALAPPDATA 'Goto02-RU-PreviewBackups';if(-not(Test-Path -LiteralPath $state)){$null=New-Item -ItemType Directory -Path $state}
$b=Join-Path $state ([guid]::NewGuid().ToString('N'))
Native $python @((Join-Path $s 'Apply-Goto02Release.py'),'install',$GameDirectory,$o,$b)
Write-Host "Verified uninstall source: $b"
