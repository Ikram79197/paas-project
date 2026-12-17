# Exporte chaque diapositive en PNG avec PowerPoint (controle visuel)
param([string]$Deck = "$PSScriptRoot\Mini-PaaS-Soutenance.pptx", [string]$Out = "$PSScriptRoot\apercu")
New-Item -ItemType Directory -Force $Out | Out-Null
Get-ChildItem $Out -Filter *.png | Remove-Item
$app = New-Object -ComObject PowerPoint.Application
$p = $app.Presentations.Open($Deck, $true, $false, $false)
foreach ($sl in $p.Slides) { $sl.Export((Join-Path $Out ("slide-{0:D2}.png" -f $sl.SlideIndex)), "PNG", 1600, 900) }
$p.Close(); $app.Quit()
Get-ChildItem $Out -Filter *.png | ForEach-Object { $_.FullName }
