#Requires -Version 5.1
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'

# The repo must be cloned into the user's home as ~/.agents so the parent of
# $PSScriptRoot is the correct user profile.
$UserRoot = Split-Path -Parent $PSScriptRoot

$canonicalAgentsRoot = Join-Path $PSScriptRoot 'agents'
$canonicalSkillsRoot = Join-Path $PSScriptRoot 'skills'

$devinRoot = Join-Path $UserRoot 'AppData\Roaming\devin'

function Remove-Safe {
    param([string]$Path)
    $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
    if (-not $item) { return }

    if ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
        if ($item.PSIsContainer) {
            [System.IO.Directory]::Delete($Path, $false)
        } else {
            [System.IO.File]::Delete($Path)
        }
    } elseif ($item.PSIsContainer) {
        [System.IO.Directory]::Delete($Path, $true)
    } else {
        [System.IO.File]::Delete($Path)
    }
}

function Remove-StaleDevinCopies {
    param([string]$Root, [string]$Kind)
    if (-not (Test-Path $Root) -or -not (Test-Path $devinRoot)) { return }

    foreach ($dir in Get-ChildItem -Directory -Path $Root | Sort-Object Name) {
        $stale = Join-Path $devinRoot "$Kind\$($dir.Name)"
        if (Test-Path $stale) {
            Remove-Safe -Path $stale
            Write-Host "Removed stale Devin $Kind copy: $($dir.Name)"
        }
    }
}

function Install-AzureSkills {
    $npx = Get-Command npx -ErrorAction SilentlyContinue
    if (-not $npx) {
        throw 'npx (Node.js) is required to install Azure skills from microsoft/azure-skills.'
    }
    & $npx.Source --yes skills add microsoft/azure-skills -g -y -a universal -s '*'
    if ($LASTEXITCODE -ne 0) { throw 'Failed to install Azure skills.' }

    $lockFile = Join-Path $PSScriptRoot '.skill-lock.json'
    if (-not (Test-Path $lockFile)) { return }
    $lock = Get-Content -Raw $lockFile | ConvertFrom-Json
    $names = @($lock.skills.PSObject.Properties |
        Where-Object { $_.Value.source -eq 'microsoft/azure-skills' } |
        ForEach-Object { "/$($_.Name)/" } | Sort-Object)
    $lines = @('/.gitignore') + $names
    [System.IO.File]::WriteAllText((Join-Path $canonicalSkillsRoot '.gitignore'), (($lines -join "`n") + "`n"), [System.Text.UTF8Encoding]::new($false))
}

function Install-SkillDependencies {
    $python = Get-Command py -ErrorAction SilentlyContinue
    $pythonArgs = @('-3')
    if (-not $python) {
        $python = Get-Command python -ErrorAction SilentlyContinue
        $pythonArgs = @()
    }
    if (-not $python) {
        throw 'Python 3 is required to install screenshot and browser-control dependencies.'
    }

    $screenshotRequirements = Join-Path $canonicalSkillsRoot 'screenshot\requirements.txt'
    $browserRequirements = Join-Path $canonicalSkillsRoot 'browser-control\requirements.txt'
    & $python.Source @pythonArgs -m pip install -r $screenshotRequirements -r $browserRequirements
    if ($LASTEXITCODE -ne 0) { throw 'Failed to install screenshot and browser-control Python dependencies.' }
    & $python.Source @pythonArgs -m playwright install chromium
    if ($LASTEXITCODE -ne 0) { throw 'Failed to install Playwright Chromium.' }
}

if (-not (Test-Path $UserRoot)) {
    throw "User root not found: $UserRoot"
}

if (-not (Test-Path $devinRoot)) {
    Write-Warning "Devin folder not found at $devinRoot - skipping stale copy cleanup"
}

Install-SkillDependencies
Install-AzureSkills
Remove-StaleDevinCopies -Root $canonicalAgentsRoot -Kind 'agents'
Remove-StaleDevinCopies -Root $canonicalSkillsRoot -Kind 'skills'

Write-Host "Done. Devin CLI reads agents/ and skills/ from $PSScriptRoot directly."
Write-Host "Hooks: merge hooks\hooks.json into the 'hooks' key of $devinRoot\config.json if not already present."
