# PowerPoint 로 모든 장을 PNG 로 뽑는다 (눈으로 확인용).
#   powershell -ExecutionPolicy Bypass -File slides\src\render.ps1 -Pptx slides\math-biseo-book1-workshop.pptx -Out $env:TEMP\slides1
# PowerPoint 가 깔린 Windows 에서만 동작한다. 같은 파일을 PowerPoint 로 열어 둔 채여도 읽기 전용으로 연다.
param(
  [Parameter(Mandatory = $true)][string]$Pptx,
  [Parameter(Mandatory = $true)][string]$Out
)
$Pptx = (Resolve-Path $Pptx).Path
if (Test-Path $Out) { Remove-Item -Recurse -Force $Out }
New-Item -ItemType Directory $Out | Out-Null
$Out = (Resolve-Path $Out).Path
$app = New-Object -ComObject PowerPoint.Application
try {
  $doc = $app.Presentations.Open($Pptx, $true, $false, $false)   # 읽기 전용, 창 없이
  $doc.Export($Out, "PNG", 1600, 900)
  $doc.Close()
} finally {
  $app.Quit()
}
$n = (Get-ChildItem $Out -Filter *.png).Count
Write-Host "PNG $n 장: $Out"
