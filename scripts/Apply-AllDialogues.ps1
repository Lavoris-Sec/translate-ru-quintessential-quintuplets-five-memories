param(
    [Parameter(Mandatory = $true)][string]$ScenarioRoot,
    [string]$TranslationRoot = (Join-Path $PSScriptRoot '..\translation')
)
$ErrorActionPreference = 'Stop'
foreach ($file in Get-ChildItem -LiteralPath $TranslationRoot -Filter 'goto02-*.json' | Sort-Object Name) {
    if ($file.Name -in @('goto02-ca01-choices.json', 'goto02-ca02-choices.json', 'goto02-ca03-choices.json', 'goto02-ca04-choices.json', 'goto02-ca05-choices.json', 'goto02-ca06-choices.json', 'goto02-tu-choices.json', 'goto02-gr-choices.json')) { continue }
    if ($file.Name -notmatch '^goto02-((?:op|ca|tu|ed|gr)[a-z0-9_]+?)(?:-part[0-9]+)?\.json$') {
        throw "Unrecognised dialogue patch: $($file.Name)"
    }
    $scenario = Join-Path $ScenarioRoot ($Matches[1] + '.txt.scn.m.json')
    if (-not (Test-Path -LiteralPath $scenario -PathType Leaf)) { throw "Missing scenario: $scenario" }
    & (Join-Path $PSScriptRoot 'Apply-DialogueBlock.ps1') -ScenarioPath $scenario -TranslationsPath $file.FullName
}
