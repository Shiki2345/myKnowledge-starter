#!/usr/bin/env bash
# install-skill.sh — One-click cross-device & multi-agent skill installer (macOS / Linux / WSL)
# Run once after cloning the vault on any machine:
#   ./.agents/install-skill.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VAULT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SKILL_SRC="${VAULT_ROOT}/.agents/skills/knowledge-capture"

if [[ ! -f "${SKILL_SRC}/SKILL.md" ]]; then
  echo "❌ Error: Skill source not found at ${SKILL_SRC}/SKILL.md" >&2
  exit 1
fi

chmod +x "${SKILL_SRC}/scripts/kb_helper.py"

# 1. Persist vault root pointer as fallback for non-symlink setups
CONFIG_DIR="${HOME}/.config/myknowledge"
mkdir -p "${CONFIG_DIR}"
printf "%s\n" "${VAULT_ROOT}" > "${CONFIG_DIR}/vault_path"
echo "✅ Registered vault path -> ${VAULT_ROOT} (${CONFIG_DIR}/vault_path)"

# 2. Symlink skill into all mainstream AI Agent global skill directories on this machine
declare -a TARGET_ROOTS=(
  "${HOME}/.gemini/config/skills"   # Google Antigravity / Gemini
  "${HOME}/.agents/skills"          # Universal .agents standard
  "${HOME}/.claude/skills"          # Claude Code
  "${HOME}/.codex/skills"           # OpenAI Codex
  "${HOME}/.hermes/skills"          # Hermes Agent
)

for root in "${TARGET_ROOTS[@]}"; do
  parent_dir="$(dirname "${root}")"
  # Create global skill symlink if the agent's config folder exists (or always for .agents & .gemini)
  if [[ -d "${parent_dir}" || "${root}" == "${HOME}/.agents/skills" ]]; then
    mkdir -p "${root}"
    dest="${root}/knowledge-capture"
    ln -sfn "${SKILL_SRC}" "${dest}"
    echo "🔗 Linked global skill -> ${dest}"
  fi
done

echo ""
echo "🎉 All set! Running vault health check..."
python3 "${SKILL_SRC}/scripts/kb_helper.py" --vault "${VAULT_ROOT}" validate
python3 "${SKILL_SRC}/scripts/kb_helper.py" --vault "${VAULT_ROOT}" info
