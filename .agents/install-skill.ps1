# install-skill.ps1 — Cross-device & multi-agent installer for `mykb` CLI + Auto-Context Skill (Windows PowerShell)
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\.agents\install-skill.ps1

param(
    [switch]$NoGlobalRules
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VaultRoot = (Resolve-Path (Join-Path $ScriptDir "..")).Path
$SkillSrc  = Join-Path $VaultRoot ".agents\skills\knowledge-capture"
$CliSrc    = Join-Path $SkillSrc "scripts\mykb.py"

if (-not (Test-Path $CliSrc)) {
    Write-Error "mykb.py not found at $CliSrc"
    exit 1
}

# 1. Persist vault root pointer
$ConfigDir = Join-Path $HOME ".config\myknowledge"
New-Item -ItemType Directory -Force -Path $ConfigDir | Out-Null
Set-Content -Path (Join-Path $ConfigDir "vault_path") -Value $VaultRoot -Encoding UTF8
Write-Host "Registered vault path -> $VaultRoot"

# 2. Install `mykb.cmd` and `kb.cmd` wrappers into ~/.local/bin & add to User PATH
$BinDir = Join-Path $HOME ".local\bin"
New-Item -ItemType Directory -Force -Path $BinDir | Out-Null
$CmdBody = "@echo off`r`npython `"$CliSrc`" %*`r`n"
Set-Content -Path (Join-Path $BinDir "mykb.cmd") -Value $CmdBody -Encoding ASCII
Set-Content -Path (Join-Path $BinDir "kb.cmd") -Value $CmdBody -Encoding ASCII
Write-Host "Installed global CLI -> $BinDir\mykb.cmd (alias: kb.cmd)"

$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
if (-not $UserPath) { $UserPath = "" }
if (($UserPath -split ";") -notcontains $BinDir) {
    $NewPath = if ($UserPath) { "$BinDir;$UserPath" } else { $BinDir }
    [Environment]::SetEnvironmentVariable("Path", $NewPath, "User")
    $env:Path = "$BinDir;$env:Path"
    Write-Host "Added $BinDir to User PATH"
}

# 3. Link skill into detected AI Agent global skill directories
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

# 4. Idempotently inject lightweight zero-context auto-trigger pointer
if (-not $NoGlobalRules) {
    $Begin = "<!-- BEGIN MYKNOWLEDGE AUTO-CONTEXT -->"
    $End   = "<!-- END MYKNOWLEDGE AUTO-CONTEXT -->"
    $Block = @"
$Begin
## 个人主脑知识库自动上下文（`mykb` CLI）

本机已安装个人主脑知识库全局 CLI `mykb`（短别名 `kb`）。
- **空白新会话自动召回上下文**：当新会话缺少背景信息，或话题涉及用户的游戏研发项目、音乐创作与曲库、个人云服务器基建、语言与课程学习，或用户提到“我的项目/之前的经验/知识库”时，**先运行只读命令 `mykb index` 或 `mykb context "<关键词>"`** 获取真实背景后再作答，切勿凭空猜测。
- **知识沉淀与多端同步**：当需要归档项目进展、SOP、单曲台账或灵感时，按 `knowledge-capture` 技能执行（先 `mykb search` 查重增量更新，再 `mykb validate` 与 `mykb sync -m "docs(...): ..."`；临时闪念可用 `mykb inbox "..."`）。
$End
"@

    $RuleTargets = @()
    if (Test-Path (Join-Path $HOME ".gemini\config")) {
        New-Item -ItemType Directory -Force -Path (Join-Path $HOME ".gemini\config\rules") | Out-Null
        $RuleTargets += (Join-Path $HOME ".gemini\config\rules\myknowledge.md")
        $RuleTargets += (Join-Path $HOME ".gemini\config\AGENTS.md")
    }
    if (Test-Path (Join-Path $HOME ".claude")) { $RuleTargets += (Join-Path $HOME ".claude\CLAUDE.md") }
    if (Test-Path (Join-Path $HOME ".codex"))  { $RuleTargets += (Join-Path $HOME ".codex\AGENTS.md") }

    foreach ($RulePath in $RuleTargets) {
        $Existing = if (Test-Path $RulePath) { Get-Content -Raw -Encoding UTF8 $RulePath } else { "" }
        if ($Existing.Contains($Begin) -and $Existing.Contains($End)) {
            $Pre  = ($Existing -split [regex]::Escape($Begin), 2)[0].TrimEnd()
            $Post = ($Existing -split [regex]::Escape($End), 2)[1].TrimStart()
            $Updated = (@($Pre, $Block, $Post) | Where-Object { $_ }) -join "`r`n`r`n"
        } elseif ($Existing.Trim()) {
            $Updated = $Existing.TrimEnd() + "`r`n`r`n---`r`n`r`n" + $Block
        } else {
            $Updated = $Block
        }
        Set-Content -Path $RulePath -Value ($Updated + "`r`n") -Encoding UTF8
        Write-Host "Configured zero-context auto-trigger rule -> $RulePath"
    }
}

python $CliSrc --vault $VaultRoot doctor
