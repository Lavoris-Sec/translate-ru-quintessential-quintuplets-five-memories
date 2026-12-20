param([Parameter(Mandatory)][string]$Stock,[Parameter(Mandatory)][string]$FreeMote,[Parameter(Mandatory)][string]$Work,[string]$Python="python.exe")
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$inputRoot=Join-Path $Work 'scenario-input'
$dir=Join-Path $inputRoot 'scenario'
$sc=Join-Path $dir 'scenario'
$built=Join-Path $Work 'scenario-built'
if((Test-Path $inputRoot) -or (Test-Path $built)){throw 'Use a fresh scenario workspace'}
$null=New-Item -ItemType Directory -Path $dir
& "$FreeMote/PsbDecompile.exe" info-psb -k 523aad2de7132 -l 131 -o $dir "$Stock/scenario_info.psb.m" -a *> "$Work/scenario-extract.log"
if($LASTEXITCODE){throw 'Scenario extraction failed'}
& "$PSScriptRoot/Apply-AllDialogues.ps1" -ScenarioRoot $sc
foreach($file in Get-ChildItem "$root/translation/goto02-*-choices.json" | Sort-Object Name){
 & node "$PSScriptRoot/Apply-ChoiceCatalog.cjs" $sc $file.FullName
 if($LASTEXITCODE){throw $file}
}
& node "$PSScriptRoot/Apply-ConfessionChoices.cjs" $sc
if($LASTEXITCODE){throw 'Confession choices failed'}
& $Python -B "$PSScriptRoot/rebuild/Opening.py" $sc
if($LASTEXITCODE){throw "Opening typography failed"}
& "$PSScriptRoot/graphics/motion/build.ps1" $inputRoot $built $FreeMote -Parts scenario
& node "$PSScriptRoot/Verify-Scenario.cjs" $sc "$built/check/scenario/scenario"
if($LASTEXITCODE){throw 'Scenario verification failed'}
