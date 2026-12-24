# install-skill.ps1 — One-click cross-device & multi-agent skill installer (Windows PowerShell)
# Run once after cloning the vault on Windows:
#   powershell -ExecutionPolicy Bypass -File .\.agents\install-skill.ps1

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VaultRoot = (Resolve-Path (Join-Path $ScriptDir "..")).Path
$SkillSrc  = Join-Path $VaultRoot ".agents\skills\knowledge-capture"

if (-not (Test-Path (Join-Path $SkillSrc "SKILL.md"))) {
    Write-Error "Skill source not found at $SkillSrc\SKILL.md"
    exit 1
}

# 1. Persist vault root pointer (works even if Windows Developer Mode symlinks are disabled)
$ConfigDir = Join-Path $HOME ".config\myknowledge"
New-Item -ItemType Directory -Force -Path $ConfigDir | Out-Null
Set-Content -Path (Join-Path $ConfigDir "vault_path") -Value $VaultRoot -Encoding UTF8
Write-Host "Registered vault path -> $VaultRoot"

# 2. Install into detected global AI Agent skill roots
$TargetRoots = @(
    (Join-Path $HOME ".gemini\config\skills"),
    (Join-Path $HOME ".agents\skills"),
    (Join-Path $HOME ".claude\skills"),
    (Join-Path $HOME ".codex\skills")
)

foreach ($Root in $TargetRoots) {
    $Parent = Split-Path -Parent $Root
    if ((Test-Path $Parent) -or ($Root -like "*.agents\skills")) {
        New-Item -ItemType Directory -Force -Path $Root | Out-Null
        $Dest = Join-Path $Root "knowledge-capture"
        if (Test-Path $Dest) { Remove-Item -Recurse -Force $Dest }
        try {
            New-Item -ItemType Junction -Path $Dest -Target $SkillSrc | Out-Null
            Write-Host "Linked junction -> $Dest"
        } catch {
            Copy-Item -Recurse -Force -Path $SkillSrc -Destination $Dest
            Write-Host "Copied skill (fallback) -> $Dest"
        }
    }
}

python (Join-Path $SkillSrc "scripts\kb_helper.py") --vault $VaultRoot validate
