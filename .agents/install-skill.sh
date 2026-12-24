#!/usr/bin/env bash
# install-skill.sh — Cross-device & multi-agent installer for `mykb` CLI + Auto-Context Skill (macOS / Linux / WSL)
# Usage:
#   ./.agents/install-skill.sh                 # Full install: CLI (mykb + kb) + Multi-Agent Skill + Global Auto-Trigger Rules
#   ./.agents/install-skill.sh --no-global-rules  # Skip injecting 10-line pointer into global CLAUDE.md / AGENTS.md

set -euo pipefail

INJECT_GLOBAL_RULES=1
for arg in "$@"; do
  if [[ "${arg}" == "--no-global-rules" ]]; then
    INJECT_GLOBAL_RULES=0
  fi
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VAULT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SKILL_SRC="${VAULT_ROOT}/.agents/skills/knowledge-capture"
CLI_SRC="${SKILL_SRC}/scripts/mykb.py"

if [[ ! -f "${SKILL_SRC}/SKILL.md" || ! -f "${CLI_SRC}" ]]; then
  echo "❌ Error: Skill or mykb.py not found under ${SKILL_SRC}" >&2
  exit 1
fi

chmod +x "${CLI_SRC}" "${SKILL_SRC}/scripts/kb_helper.py"

# 1. Persist vault root pointer (fallback for copied skills or non-symlink setups)
CONFIG_DIR="${HOME}/.config/myknowledge"
mkdir -p "${CONFIG_DIR}"
printf "%s\n" "${VAULT_ROOT}" > "${CONFIG_DIR}/vault_path"
echo "✅ Registered vault path -> ${VAULT_ROOT}"

# 2. Install global CLI (`mykb` + short alias `kb`) into ~/.local/bin
BIN_DIR="${HOME}/.local/bin"
mkdir -p "${BIN_DIR}"
ln -sfn "${CLI_SRC}" "${BIN_DIR}/mykb"
ln -sfn "${CLI_SRC}" "${BIN_DIR}/kb"
echo "⚡ Installed global CLI -> ${BIN_DIR}/mykb (alias: kb)"

# Ensure ~/.local/bin is in shell PATH on new computers
if [[ ":${PATH}:" != *":${BIN_DIR}:"* ]]; then
  for rc in "${HOME}/.zshrc" "${HOME}/.bashrc"; do
    if [[ -f "${rc}" ]] && ! grep -q "# mykb-cli-path" "${rc}"; then
      printf '\n# mykb-cli-path\nexport PATH="$HOME/.local/bin:$PATH"\n' >> "${rc}"
      echo "➕ Added ~/.local/bin to PATH in ${rc}"
    fi
  done
  export PATH="${BIN_DIR}:${PATH}"
fi

# 3. Symlink bidirectional skill into all mainstream AI Agent global skill directories
declare -a TARGET_ROOTS=(
  "${HOME}/.gemini/config/skills"   # Google Antigravity / Gemini
  "${HOME}/.agents/skills"          # Universal .agents standard
  "${HOME}/.claude/skills"          # Claude Code
  "${HOME}/.codex/skills"           # OpenAI Codex
  "${HOME}/.hermes/skills"          # Hermes Agent
)

for root in "${TARGET_ROOTS[@]}"; do
  parent_dir="$(dirname "${root}")"
  if [[ -d "${parent_dir}" || "${root}" == "${HOME}/.agents/skills" ]]; then
    mkdir -p "${root}"
    dest="${root}/knowledge-capture"
    ln -sfn "${SKILL_SRC}" "${dest}"
    echo "🔗 Linked global skill -> ${dest}"
  fi
done

# 4. Idempotently inject lightweight 10-line zero-context auto-trigger pointer into global Agent rules
if [[ "${INJECT_GLOBAL_RULES}" -eq 1 ]]; then
  python3 - <<'PY'
from pathlib import Path

BEGIN = "<!-- BEGIN MYKNOWLEDGE AUTO-CONTEXT -->"
END = "<!-- END MYKNOWLEDGE AUTO-CONTEXT -->"
BLOCK = f"""{BEGIN}
## 个人主脑知识库自动上下文（`mykb` CLI）

本机已安装个人主脑知识库全局 CLI `mykb`（短别名 `kb`）。
- **空白新会话自动召回上下文**：当新会话缺少背景信息，或话题涉及用户的游戏研发项目、音乐创作与曲库、个人云服务器基建、语言与课程学习，或用户提到“我的项目/之前的经验/知识库”时，**先运行只读命令 `mykb index`（查看全库摘要目录）或 `mykb context "<关键词>"`（打包相关笔记全文与双链）** 获取真实背景后再作答，切勿凭空猜测。
- **知识沉淀与多端同步**：当需要归档项目进展、SOP、单曲台账或灵感时，按 `knowledge-capture` 技能执行（先 `mykb search` 查重增量更新，再 `mykb validate` 与 `mykb sync -m "docs(...): ..."`；临时闪念可用 `mykb inbox "..."`）。
{END}"""

home = Path.home()
targets = []

# Antigravity global rules
gemini_cfg = home / ".gemini" / "config"
if gemini_cfg.is_dir():
    (gemini_cfg / "rules").mkdir(parents=True, exist_ok=True)
    targets.append(gemini_cfg / "rules" / "myknowledge.md")
    targets.append(gemini_cfg / "AGENTS.md")

# Claude Code global CLAUDE.md
if (home / ".claude").is_dir():
    targets.append(home / ".claude" / "CLAUDE.md")

# OpenAI Codex global AGENTS.md
if (home / ".codex").is_dir():
    targets.append(home / ".codex" / "AGENTS.md")

for path in targets:
    existing = path.read_text(encoding="utf-8") if path.is_file() else ""
    if BEGIN in existing and END in existing:
        pre = existing.split(BEGIN, 1)[0].rstrip()
        post = existing.split(END, 1)[1].lstrip()
        parts = [p for p in (pre, BLOCK, post) if p]
        updated = "\n\n".join(parts) + "\n"
    elif existing.strip():
        updated = existing.rstrip() + "\n\n---\n\n" + BLOCK + "\n"
    else:
        updated = BLOCK + "\n"
    path.write_text(updated, encoding="utf-8")
    print(f"🧠 Configured zero-context auto-trigger rule -> {path}")
PY
fi

echo ""
python3 "${CLI_SRC}" --vault "${VAULT_ROOT}" doctor
