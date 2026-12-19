param([string]$Source,[string]$Output,[string]$Tools,[string[]]$Parts=@('motion','config'))
$ErrorActionPreference='Stop'
New-Item -ItemType Directory -Path $Output | Out-Null
Push-Location $Output
try {
foreach($part in $Parts){
 if($part -notin 'image','config','motion','scenario'){throw $part}
 & "$Tools/PsBuild.exe" info-psb "$Source/$part/${part}_info.psb.m.json" *> "$part-build.log"
 if($LASTEXITCODE -or !(Test-Path "${part}_body.bin")){throw "build $part"}
 $paramsList=@('info-psb','-k','523aad2de7132','-l','131',"$PWD/${part}_info.psb.m",'-o',"$PWD/check/$part")
 if($part -ne 'image'){$paramsList+='-a'}
 & "$Tools/PsbDecompile.exe" @paramsList *> "$part-check.log"
 if($LASTEXITCODE){throw "extract $part"}
}
}finally{Pop-Location}
