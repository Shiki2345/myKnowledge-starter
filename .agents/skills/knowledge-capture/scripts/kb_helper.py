#!/usr/bin/env python3
"""
kb_helper.py — Portable CLI helper for Obsidian + GitHub Knowledge Base (`myKnowledge`).
Zero third-party dependencies (pure Python 3 standard library).
Automatically locates the vault root across macOS / Linux / Windows via:
  1. --vault CLI flag or MYKNOWLEDGE_VAULT env var
  2. Symlink resolution from __file__ (<VAULT>/.agents/skills/knowledge-capture/scripts/kb_helper.py)
  3. ~/.config/myknowledge/vault_path fallback pointer
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REQUIRED_KEYS = {"title", "type", "domain", "status", "review", "created", "updated", "summary"}
VALID_TYPES = {"project", "playbook", "game-review", "music-track", "music-ref", "note", "inbox", "template"}
VALID_DOMAINS = {"game", "music", "tech", "learning", "inbox"}
VALID_REVIEWS = {"approved", "pending"}
ROOT_EXEMPT_MD = {"AGENTS.md", "CLAUDE.md", "LICENSE.md", "CONTRIBUTING.md"}
MAX_FILE_BYTES = 2 * 1024 * 1024  # 2 MB guardrail


def resolve_vault_root(explicit: Optional[str] = None) -> Path:
    candidates: List[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser().resolve())
    if os.environ.get("MYKNOWLEDGE_VAULT"):
        candidates.append(Path(os.environ["MYKNOWLEDGE_VAULT"]).expanduser().resolve())

    # Resolve through symlink: <VAULT>/.agents/skills/knowledge-capture/scripts/kb_helper.py
    script_real = Path(__file__).resolve()
    if len(script_real.parents) >= 5:
        candidates.append(script_real.parents[4])

    pointer = Path.home() / ".config" / "myknowledge" / "vault_path"
    if pointer.is_file():
        raw = pointer.read_text(encoding="utf-8").strip()
        if raw:
            candidates.append(Path(raw).expanduser().resolve())

    candidates.append(Path.cwd().resolve())

    for cand in candidates:
        if (cand / "AGENTS.md").is_file() and (cand / ".obsidian").is_dir():
            return cand

    print("ERROR: Could not locate knowledge base root (missing AGENTS.md or .obsidian/).", file=sys.stderr)
    print("Set MYKNOWLEDGE_VAULT=/path/to/vault or run ./.agents/install-skill.sh inside the vault.", file=sys.stderr)
    sys.exit(1)


def parse_frontmatter(text: str) -> Tuple[Optional[Dict[str, str]], List[str]]:
    errors: List[str] = []
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, ["Missing opening YAML frontmatter delimiter '---' on line 1"]

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, ["Missing closing YAML frontmatter delimiter '---'"]

    props: Dict[str, str] = {}
    current_list_key: Optional[str] = None
    for line_no, raw in enumerate(lines[1:end_idx], start=2):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- ") and current_list_key:
            item_val = stripped[2:].strip()
            if item_val.startswith("[[") and item_val.endswith("]]"):
                errors.append(f"Line {line_no}: Unquoted wikilink '{item_val}' in YAML list (wrap in double quotes)")
            props[current_list_key] = props.get(current_list_key, "") + "," + item_val
            continue

        if ":" not in raw:
            errors.append(f"Line {line_no}: Invalid YAML line '{raw}'")
            continue

        key, val = raw.split(":", 1)
        key = key.strip()
        val = val.strip()

        if val.startswith("[["):
            errors.append(f"Line {line_no}: Unquoted wikilink in '{key}: {val}' — MUST wrap in quotes: '\"[[...]]\"'")

        if val == "":
            current_list_key = key
            props[key] = ""
        else:
            current_list_key = None
            if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                val = val[1:-1]
            props[key] = val

    return props, errors


def iter_vault_notes(vault: Path) -> List[Path]:
    notes: List[Path] = []
    for p in sorted(vault.rglob("*.md")):
        rel = p.relative_to(vault)
        if any(part.startswith(".") for part in rel.parts):
            continue
        notes.append(p)
    return notes


def cmd_info(vault: Path) -> int:
    notes = iter_vault_notes(vault)
    bases = [p for p in vault.rglob("*.base") if not any(pt.startswith(".") for pt in p.relative_to(vault).parts)]
    counts: Dict[str, int] = {}
    pending = 0
    for n in notes:
        rel = n.relative_to(vault)
        if rel.name in ROOT_EXEMPT_MD or "91-笔记模板" in rel.parts:
            continue
        props, _ = parse_frontmatter(n.read_text(encoding="utf-8"))
        dom = (props or {}).get("domain", "unknown")
        counts[dom] = counts.get(dom, 0) + 1
        if (props or {}).get("review") == "pending":
            pending += 1

    print(f"Vault Root : {vault}")
    print(f"Notes      : {len(notes)} total markdown files | {len(bases)} .base dashboards")
    print(f"By Domain  : {counts}")
    print(f"Pending AI : {pending} note(s) awaiting review")
    if (vault / ".git").exists():
        res = subprocess.run(["git", "-C", str(vault), "status", "-sb"], capture_output=True, text=True)
        print(f"Git Status : {res.stdout.strip()}")
    return 0


def cmd_search(vault: Path, query: str) -> int:
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    matches = 0
    for p in iter_vault_notes(vault):
        rel = p.relative_to(vault)
        if "91-笔记模板" in rel.parts:
            continue
        content = p.read_text(encoding="utf-8")
        props, _ = parse_frontmatter(content)
        title = (props or {}).get("title", p.stem)
        summary = (props or {}).get("summary", "")
        if pattern.search(p.name) or pattern.search(content):
            matches += 1
            print(f"[{rel}] title={title!r} | type={(props or {}).get('type', '-')}")
            if summary:
                print(f"    summary: {summary}")
    if matches == 0:
        print(f"No existing notes matched {query!r}.")
    else:
        print(f"\nFound {matches} matching file(s). Prefer incremental UPDATE if the same entity/topic exists.")
    return 0


def validate_base_file(base_path: Path, vault: Path) -> List[str]:
    errs: List[str] = []
    rel = base_path.relative_to(vault)
    lines = base_path.read_text(encoding="utf-8").splitlines()
    if not any(line.strip().startswith("views:") for line in lines):
        errs.append(f"{rel}: Missing top-level 'views:' section")

    in_props = False
    for line_no, line in enumerate(lines, start=1):
        if re.match(r"^[a-zA-Z_]+:", line):
            in_props = line.strip() == "properties:"
            continue
        if in_props and re.match(r"^\s{2}[a-zA-Z0-9_.]+\s*:", line):
            prop_key = line.strip().split(":", 1)[0].strip()
            if not (prop_key.startswith("note.") or prop_key.startswith("formula.") or prop_key.startswith("file.")):
                errs.append(
                    f"{rel}:{line_no}: Property '{prop_key}' in 'properties:' must be prefixed with 'note.', 'formula.', or 'file.'"
                )
    return errs


def cmd_validate(vault: Path) -> int:
    all_errors: List[str] = []

    # 1. Validate folder depth & frontmatter on notes
    for p in iter_vault_notes(vault):
        rel = p.relative_to(vault)
        if rel.name in ROOT_EXEMPT_MD:
            continue
        # Folder depth check: max 2 directories above filename (e.g. 10-游戏项目/11-自研项目/xxx.md -> len(rel.parts) <= 3)
        if len(rel.parts) > 3:
            all_errors.append(f"{rel}: Exceeds 2-level folder depth rule ({len(rel.parts) - 1} folders deep)")

        if "91-笔记模板" in rel.parts:
            continue

        props, errs = parse_frontmatter(p.read_text(encoding="utf-8"))
        for e in errs:
            all_errors.append(f"{rel}: {e}")
        if props is not None:
            missing = REQUIRED_KEYS - set(props.keys())
            if missing:
                all_errors.append(f"{rel}: Missing required frontmatter keys: {sorted(missing)}")
            if props.get("type") and props["type"] not in VALID_TYPES:
                all_errors.append(f"{rel}: Invalid type={props['type']!r} (expected one of {sorted(VALID_TYPES)})")
            if props.get("domain") and props["domain"] not in VALID_DOMAINS:
                all_errors.append(f"{rel}: Invalid domain={props['domain']!r} (expected one of {sorted(VALID_DOMAINS)})")
            if props.get("review") and props["review"] not in VALID_REVIEWS:
                all_errors.append(f"{rel}: Invalid review={props['review']!r} (expected approved or pending)")

    # 2. Validate .base files
    for b in sorted(vault.rglob("*.base")):
        rel = b.relative_to(vault)
        if any(pt.startswith(".") for pt in rel.parts):
            continue
        all_errors.extend(validate_base_file(b, vault))

    # 3. Large binary file check
    for f in vault.rglob("*"):
        if not f.is_file():
            continue
        rel = f.relative_to(vault)
        if ".git" in rel.parts:
            continue
        if f.stat().st_size > MAX_FILE_BYTES:
            all_errors.append(f"{rel}: File size {f.stat().st_size} bytes exceeds 2 MB vault limit")

    if all_errors:
        print(f"VALIDATION FAILED ({len(all_errors)} issue(s)):", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"VALIDATION PASSED: All notes, frontmatter schemas, folder depths, and .base views in '{vault.name}' are valid.")
    return 0


def cmd_pull(vault: Path) -> int:
    if not (vault / ".git").exists():
        print("Git repository not initialized yet; skipping pull.")
        return 0
    remotes = subprocess.run(["git", "-C", str(vault), "remote"], capture_output=True, text=True).stdout.strip()
    if not remotes:
        print("No git remote configured yet; skipping pull.")
        return 0
    res = subprocess.run(["git", "-C", str(vault), "pull", "--rebase", "--autostash"], text=True)
    return res.returncode


def cmd_sync(vault: Path, message: str, no_push: bool = False) -> int:
    if cmd_validate(vault) != 0:
        print("Aborting git sync due to validation errors.", file=sys.stderr)
        return 1
    if not (vault / ".git").exists():
        print("ERROR: Vault is not a git repository.", file=sys.stderr)
        return 1

    subprocess.run(["git", "-C", str(vault), "add", "-A"], check=True)
    diff = subprocess.run(["git", "-C", str(vault), "status", "--porcelain"], capture_output=True, text=True)
    if not diff.stdout.strip():
        print("Nothing changed to commit.")
        return 0

    subprocess.run(["git", "-C", str(vault), "commit", "-m", message], check=True)
    remotes = subprocess.run(["git", "-C", str(vault), "remote"], capture_output=True, text=True).stdout.strip()
    if remotes and not no_push:
        subprocess.run(["git", "-C", str(vault), "pull", "--rebase", "--autostash"], check=True)
        subprocess.run(["git", "-C", str(vault), "push"], check=True)
        print("Committed and pushed to remote successfully.")
    else:
        print("Committed locally (push skipped or no remote configured).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Obsidian + GitHub Knowledge Base helper")
    parser.add_argument("--vault", help="Explicit path to vault root", default=None)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("info", help="Show vault location, counts, and git status")
    p_search = sub.add_parser("search", help="Search existing notes before writing to avoid duplicates")
    p_search.add_argument("query", help="Keyword to search")

    sub.add_parser("validate", help="Validate YAML frontmatter, folder depth, .base views, and file sizes")
    sub.add_parser("pull", help="Run git pull --rebase --autostash before writing")

    p_sync = sub.add_parser("sync", help="Validate, git commit, pull --rebase, and push")
    p_sync.add_argument("-m", "--message", required=True, help="Semantic commit message, e.g. 'docs(music): ...'")
    p_sync.add_argument("--no-push", action="store_true", help="Commit locally without pushing")

    args = parser.parse_args()
    vault = resolve_vault_root(args.vault)

    if args.cmd == "info":
        return cmd_info(vault)
    if args.cmd == "search":
        return cmd_search(vault, args.query)
    if args.cmd == "validate":
        return cmd_validate(vault)
    if args.cmd == "pull":
        return cmd_pull(vault)
    if args.cmd == "sync":
        return cmd_sync(vault, args.message, args.no_push)
    return 1


if __name__ == "__main__":
    sys.exit(main())
