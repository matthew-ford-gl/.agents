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
    Write-Host "Removed: $Path"
}

if (-not (Test-Path $UserRoot)) {
    throw "User root not found: $UserRoot"
}

if (Test-Path $devinRoot) {
    $devinAgentsDir = Join-Path $devinRoot 'agents'
    $devinSkillsDir = Join-Path $devinRoot 'skills'

    if (Test-Path $canonicalAgentsRoot) {
        foreach ($agentDir in Get-ChildItem -Directory -Path $canonicalAgentsRoot | Sort-Object Name) {
            $devinFolder = Join-Path $devinAgentsDir $agentDir.Name
            Remove-Safe -Path $devinFolder
        }
    }

    if (Test-Path $canonicalSkillsRoot) {
        foreach ($skillDir in Get-ChildItem -Directory -Path $canonicalSkillsRoot | Sort-Object Name) {
            $devinDupe = Join-Path $devinSkillsDir $skillDir.Name
            Remove-Safe -Path $devinDupe
        }
    }
} else {
    Write-Warning "Devin folder not found at $devinRoot — nothing to remove"
}
