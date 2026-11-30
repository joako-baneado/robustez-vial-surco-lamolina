param([ValidateSet('download','audit','centrality','simulate','cases','summarize','figures','all','app','test')][string]$Stage='all')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:PYTHONPATH = Join-Path $PSScriptRoot 'src'
$env:PYTHONIOENCODING = 'utf-8'
$pythonExe = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
function Invoke-PythonStage([string[]]$Arguments) {
    & $pythonExe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Falló Python: $Arguments" }
}
switch ($Stage) {
 'download' { Invoke-PythonStage -Arguments @('-m','vial.acquire') }
 'figures' { Invoke-PythonStage -Arguments @('-m','vial.figures') }
 'test' { Invoke-PythonStage -Arguments @('-m','pytest','-q') }
 'app' { Invoke-PythonStage -Arguments @('-m','streamlit','run','app.py') }
 'all' {
   Invoke-PythonStage -Arguments @('-m','vial.research','all')
   Invoke-PythonStage -Arguments @('-m','vial.figures')
 }
 default { Invoke-PythonStage -Arguments @('-m','vial.research',$Stage) }
}
