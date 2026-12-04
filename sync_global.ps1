$ErrorActionPreference = "Stop"

$src = Join-Path $PSScriptRoot ".agents\skills\sys-search"
$dst = Join-Path $env:USERPROFILE ".gemini\config\skills\sys-search"

if (-not (Test-Path $src)) {
    throw "Source skill directory not found: $src"
}

if (Test-Path $dst) {
    Remove-Item -Path $dst -Recurse -Force
}

New-Item -ItemType Directory -Force -Path $dst | Out-Null
Copy-Item -Path "$src\*" -Destination $dst -Recurse -Force

# Clean any Python bytecode caches in destination
Get-ChildItem -Path $dst -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force

Write-Host "Synced sys-search skill to global location: $dst"
