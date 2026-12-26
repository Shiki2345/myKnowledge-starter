#!/usr/bin/env python3
"""
mykb — Portable, zero-dependency CLI for Obsidian 1.12+ & Multi-Agent Knowledge Base.

Supports macOS, Linux, WSL, and Windows using only the Python 3 standard library.
Automatically resolves the vault root via:
  1. --vault CLI flag or MYKNOWLEDGE_VAULT environment variable
  2. Symlink resolution from __file__ (<VAULT>/.agents/skills/knowledge-capture/scripts/mykb.py)
  3. ~/.config/myknowledge/vault_path pointer written by install-skill.sh / install-skill.ps1
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

REQUIRED_KEYS = {"title", "type", "domain", "status", "review", "created", "updated", "summary"}
VALID_TYPES = {"project", "playbook", "game-review", "music-track", "music-ref", "note", "inbox", "template"}
VALID_DOMAINS = {"game", "music", "tech", "career", "learning", "inbox"}
VALID_REVIEWS = {"approved", "pending"}
ROOT_EXEMPT_MD = {"AGENTS.md", "CLAUDE.md", "LICENSE.md", "CONTRIBUTING.md"}
MAX_FILE_BYTES = 2 * 1024 * 1024  # 2 MB guardrail
AUTO_PULL_TTL_SEC = 300  # Silent background pull at most once every 5 minutes

TYPE_TO_TEMPLATE_AND_DIR: Dict[str, Tuple[str, str, str]] = {
    "project": ("TPL-游戏项目档案.md", "10-游戏项目/11-自研项目", "game"),
    "playbook": ("TPL-研发与创作SOP.md", "10-游戏项目/12-研发方法论", "game"),
    "game-review": ("TPL-游戏拆解与测评.md", "10-游戏项目/13-游戏拆解与鉴赏", "game"),
    "music-track": ("TPL-原创音乐单曲台账.md", "20-音乐知识库/22-原创曲目台账", "music"),
    "music-ref": ("TPL-音乐鉴赏与参考曲.md", "20-音乐知识库/23-鉴赏与参考曲库", "music"),
    "note": ("TPL-通用知识与闪念.md", "30-AI与技术基建/31-Agent架构与工具链", "tech"),
}

DOMAIN_DEFAULT_DIR: Dict[str, str] = {
    "game": "10-游戏项目/12-研发方法论",
    "music": "20-音乐知识库/21-创作与制作",
    "tech": "30-AI与技术基建/31-Agent架构与工具链",
    "career": "40-求职成长与学习/41-AI产品求职与商业探索",
    "learning": "40-求职成长与学习/42-语言与课程备考",
    "inbox": "00-收集箱",
}

WIKILINK_RE = re.compile(r"\[\[([^\]|#\\\n`]+)(?:\\?\|[^\]\n]*)?(?:#[^\]\n]*)?\]\]")


def resolve_vault_root(explicit: Optional[str] = None) -> Path:
    candidates: List[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser().resolve())
    if os.environ.get("MYKNOWLEDGE_VAULT"):
        candidates.append(Path(os.environ["MYKNOWLEDGE_VAULT"]).expanduser().resolve())

    script_real = Path(__file__).resolve()
    if len(script_real.parents) >= 5:
        candidates.append(script_real.parents[4])

    pointer = Path.home() / ".config" / "myknowledge" / "vault_path"
    if pointer.is_file():
        raw = pointer.read_text(encoding="utf-8").strip()
        if raw:
            candidates.append(Path(raw).expanduser().resolve())

    cwd = Path.cwd().resolve()
    candidates.append(cwd)
    candidates.extend(cwd.parents)

    for cand in candidates:
        if (cand / "AGENTS.md").is_file() and (cand / ".obsidian").is_dir():
            return cand

    print("ERROR: Could not locate knowledge base root (missing AGENTS.md or .obsidian/).", file=sys.stderr)
    print("Run ./.agents/install-skill.sh inside your cloned vault or set MYKNOWLEDGE_VAULT.", file=sys.stderr)
    sys.exit(1)


def non_interactive_git_env() -> Dict[str, str]:
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    env.setdefault("GIT_SSH_COMMAND", "ssh -o BatchMode=yes -o ConnectTimeout=8")
    return env


def maybe_auto_pull(vault: Path, disabled: bool = False) -> None:
    """Trigger a non-blocking background git pull if >5 min since last check (0ms latency)."""
    if disabled or not (vault / ".git").is_dir():
        return
    stamp = vault / ".git" / "mykb_last_pull"
    now = time.time()
    if stamp.is_file():
        try:
            if now - stamp.stat().st_mtime < AUTO_PULL_TTL_SEC:
                return
        except OSError:
            pass

    try:
        remotes = subprocess.run(
            ["git", "-C", str(vault), "remote"],
            capture_output=True,
            text=True,
            timeout=2,
        ).stdout.strip()
        if not remotes:
            return
        stamp.touch()
        popen_kwargs = {
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
            "env": non_interactive_git_env(),
        }
        if platform.system() == "Windows":
            popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        else:
            popen_kwargs["start_new_session"] = True
        subprocess.Popen(
            ["git", "-C", str(vault), "pull", "--rebase", "--autostash", "--quiet"],
            **popen_kwargs,
        )
    except Exception:
        pass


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
            if (item_val.startswith('"') and item_val.endswith('"')) or (
                item_val.startswith("'") and item_val.endswith("'")
            ):
                item_val = item_val[1:-1]
            existing = props.get(current_list_key, "")
            props[current_list_key] = f"{existing},{item_val}".strip(",")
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
            if val.startswith("[") and val.endswith("]"):
                inner_items = []
                for part in val[1:-1].split(","):
                    pv = part.strip()
                    if (pv.startswith('"') and pv.endswith('"')) or (pv.startswith("'") and pv.endswith("'")):
                        pv = pv[1:-1]
                    if pv:
                        inner_items.append(pv)
                props[key] = ",".join(inner_items)
            else:
                if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                    val = val[1:-1]
                props[key] = val

    return props, errors


def iter_vault_notes(vault: Path, include_templates: bool = False) -> List[Path]:
    notes: List[Path] = []
    for p in sorted(vault.rglob("*.md")):
        rel = p.relative_to(vault)
        if any(part.startswith(".") for part in rel.parts):
            continue
        if not include_templates and "91-笔记模板" in rel.parts:
            continue
        notes.append(p)
    return notes


def iter_content_notes(vault: Path) -> List[Tuple[Path, Path, Dict[str, str], str]]:
    items: List[Tuple[Path, Path, Dict[str, str], str]] = []
    for p in iter_vault_notes(vault, include_templates=False):
        rel = p.relative_to(vault)
        if rel.name in ROOT_EXEMPT_MD or rel.name == "README.md":
            continue
        text = p.read_text(encoding="utf-8")
        props, _ = parse_frontmatter(text)
        items.append((p, rel, props or {}, text))
    return items


def extract_wikilinks(text: str) -> List[str]:
    seen: List[str] = []
    for m in WIKILINK_RE.finditer(text):
        target = m.group(1).strip()
        if target and not target.endswith(".base") and target not in seen:
            seen.append(target)
    return seen


def build_backlink_map(items: List[Tuple[Path, Path, Dict[str, str], str]]) -> Dict[str, List[str]]:
    backlinks: Dict[str, List[str]] = {}
    for p, _rel, props, text in items:
        src_name = p.stem
        for target in extract_wikilinks(text):
            target_stem = Path(target).stem
            backlinks.setdefault(target_stem, [])
            if src_name not in backlinks[target_stem]:
                backlinks[target_stem].append(src_name)
    return backlinks


# ==================== CLI COMMANDS ====================


def cmd_info(vault: Path) -> int:
    notes = iter_vault_notes(vault, include_templates=True)
    bases = [p for p in vault.rglob("*.base") if not any(pt.startswith(".") for pt in p.relative_to(vault).parts)]
    counts: Dict[str, int] = {}
    pending = 0
    for _p, _rel, props, _text in iter_content_notes(vault):
        dom = props.get("domain", "unknown")
        counts[dom] = counts.get(dom, 0) + 1
        if props.get("review") == "pending":
            pending += 1

    print(f"Vault Root : {vault}")
    print(f"Assets     : {len(notes)} markdown files | {len(bases)} native .base dashboards")
    print(f"By Domain  : {counts}")
    print(f"Pending    : {pending} note(s) awaiting human review")
    if (vault / ".git").exists():
        res = subprocess.run(["git", "-C", str(vault), "status", "-sb"], capture_output=True, text=True)
        print(f"Git Status : {res.stdout.strip()}")
    return 0


def cmd_index(vault: Path, domain_filter: Optional[str] = None, as_json: bool = False) -> int:
    items = iter_content_notes(vault)
    if domain_filter:
        items = [it for it in items if it[2].get("domain") == domain_filter]

    if as_json:
        payload = [
            {
                "path": str(rel),
                "title": props.get("title", p.stem),
                "aliases": [a for a in props.get("aliases", "").split(",") if a],
                "domain": props.get("domain", ""),
                "type": props.get("type", ""),
                "status": props.get("status", ""),
                "review": props.get("review", ""),
                "tags": [t for t in props.get("tags", "").split(",") if t],
                "summary": props.get("summary", ""),
            }
            for p, rel, props, _text in items
        ]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(f"# 🧠 Knowledge Base Panorama Index ({vault.name})")
    print(f"Vault Path: {vault} | Total Notes: {len(items)}\n")

    grouped: Dict[str, List[Tuple[Path, Path, Dict[str, str]]]] = {}
    for p, rel, props, _text in items:
        dom = props.get("domain", "other")
        grouped.setdefault(dom, []).append((p, rel, props))

    domain_order = ["game", "music", "tech", "career", "learning", "inbox", "other"]
    domain_titles = {
        "game": "🎮 游戏项目与方法论 (game)",
        "music": "🎵 音乐创作与曲目台账 (music)",
        "tech": "🛠️ AI 与技术基建 (tech)",
        "career": "💼 AI 产品求职与商业探索 (career)",
        "learning": "📖 语言与课程备考 (learning)",
        "inbox": "📥 收集箱与待审草稿 (inbox)",
        "other": "📄 其他 (other)",
    }

    for dom in domain_order:
        if dom not in grouped:
            continue
        print(f"## {domain_titles.get(dom, dom)}")
        for p, rel, props in grouped[dom]:
            title = props.get("title", p.stem)
            ntype = props.get("type", "-")
            status = props.get("status", "-")
            tags = props.get("tags", "")
            summary = props.get("summary", "")
            review_flag = " [PENDING]" if props.get("review") == "pending" else ""
            tag_str = f" | tags: {tags}" if tags else ""
            print(f"- [{rel}] **{title}** ({ntype} | {status}{tag_str}){review_flag}")
            if summary:
                print(f"  摘要: {summary}")
        print("")

    print("💡 Next step: Run `mykb context <keywords>` to bundle top matching notes, or `mykb read <name>` for a single note.")
    return 0


def score_note(p: Path, rel: Path, props: Dict[str, str], text: str, keywords: List[str]) -> int:
    score = 0
    aliases_str = props.get("aliases", "").replace(",", " ")
    title_low = f"{props.get('title', '')} {aliases_str} {p.stem} {rel}".lower()
    tags_low = props.get("tags", "").lower()
    meta_low = " ".join(
        props.get(k, "") for k in ("project", "persona", "genre", "platform", "engine", "ai_model")
    ).lower()
    summary_low = props.get("summary", "").lower()
    body_low = text.lower()

    for kw in keywords:
        k = kw.strip().lower()
        if not k:
            continue
        if k in title_low:
            score += 12
        if k in tags_low:
            score += 7
        if k in meta_low:
            score += 6
        if k in summary_low:
            score += 6
        occurrences = body_low.count(k)
        if occurrences:
            score += min(occurrences * 2, 8)
    return score


def cmd_context(vault: Path, keywords: List[str], max_notes: int = 3) -> int:
    items = iter_content_notes(vault)
    backlinks = build_backlink_map(items)
    summary_by_stem = {p.stem: props.get("summary", "") for p, _rel, props, _t in items}

    # Allow space-separated or multi-arg keywords
    flat_kws: List[str] = []
    for raw in keywords:
        flat_kws.extend(part for part in re.split(r"[\s,]+", raw) if part)

    scored: List[Tuple[int, Path, Path, Dict[str, str], str]] = []
    for p, rel, props, text in items:
        s = score_note(p, rel, props, text, flat_kws)
        if s > 0:
            scored.append((s, p, rel, props, text))

    scored.sort(key=lambda x: (-x[0], x[2].as_posix()))

    if not scored:
        print(f"No direct keyword hit for {flat_kws}; falling back to full Vault Index:\n")
        return cmd_index(vault)

    selected = scored[:max_notes]
    print(f"# 📦 Knowledge Base Context Bundle (Query: {' '.join(flat_kws)} | Top {len(selected)}/{len(scored)} matches)\n")

    selected_stems: Set[str] = {p.stem for _s, p, _r, _pr, _t in selected}
    neighbor_stems: List[str] = []

    for idx, (sc, p, rel, props, text) in enumerate(selected, start=1):
        out_links = extract_wikilinks(text)
        in_links = backlinks.get(p.stem, [])
        for nb in out_links + in_links:
            nb_stem = Path(nb).stem
            if nb_stem not in selected_stems and nb_stem in summary_by_stem and nb_stem not in neighbor_stems:
                neighbor_stems.append(nb_stem)

        print(f"================================================================================")
        print(f"[{idx}/{len(selected)}] FILE: {rel} (Relevance Score: {sc})")
        if in_links:
            print(f"Incoming Backlinks: {', '.join(f'[[{b}]]' for b in in_links)}")
        if out_links:
            print(f"Outgoing Wikilinks: {', '.join(f'[[{o}]]' for o in out_links)}")
        print(f"================================================================================\n")
        print(text.rstrip())
        print("\n")

    if neighbor_stems:
        print("## 🔗 Related Linked Notes in Vault (Run `mykb read \"<name>\"` if needed)")
        for nb in neighbor_stems[:10]:
            print(f"- **[[{nb}]]**: {summary_by_stem.get(nb, '')}")

    return 0


def find_single_note(vault: Path, query: str) -> Tuple[Optional[Tuple[Path, Path, Dict[str, str], str]], List[Path]]:
    items = iter_content_notes(vault)
    q_low = query.strip().lower()

    # 1. Exact stem, filename, or alias match
    for it in items:
        exact_aliases = {a.strip().lower() for a in it[2].get("aliases", "").split(",") if a.strip()}
        if (
            it[0].stem.lower() == q_low
            or it[0].name.lower() == q_low
            or it[1].as_posix().lower() == q_low
            or q_low in exact_aliases
        ):
            return it, [it[1]]

    # 2. Substring match on stem, title, aliases, or path
    matches = [
        it
        for it in items
        if q_low in it[0].stem.lower()
        or q_low in it[2].get("title", "").lower()
        or q_low in it[2].get("aliases", "").lower()
        or q_low in it[1].as_posix().lower()
    ]
    if len(matches) == 1:
        return matches[0], [matches[0][1]]
    if len(matches) > 1:
        # Sort shortest stem first
        matches.sort(key=lambda x: len(x[0].stem))
        return matches[0], [m[1] for m in matches]
    return None, []


def cmd_read(vault: Path, query: str) -> int:
    items = iter_content_notes(vault)
    backlinks = build_backlink_map(items)
    hit, candidates = find_single_note(vault, query)
    if not hit:
        print(f"No note matched name/path {query!r}. Try `mykb search {query!r}` or `mykb index`.", file=sys.stderr)
        return 1

    p, rel, _props, text = hit
    if len(candidates) > 1:
        others = ", ".join(str(c) for c in candidates[1:5])
        print(f"Note: Multiple notes matched {query!r}; showing best match [{rel}] (others: {others})\n")

    print(f"# 📄 {rel}")
    in_links = backlinks.get(p.stem, [])
    if in_links:
        print(f"Referenced by (Backlinks): {', '.join(f'[[{b}]]' for b in in_links)}\n")
    print(text.rstrip())
    return 0


def cmd_search(vault: Path, query: str, domain_filter: Optional[str] = None, tag_filter: Optional[str] = None) -> int:
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    matches = 0
    for p, rel, props, content in iter_content_notes(vault):
        if domain_filter and props.get("domain") != domain_filter:
            continue
        if tag_filter and tag_filter.lower() not in props.get("tags", "").lower():
            continue

        title = props.get("title", p.stem)
        summary = props.get("summary", "")
        line_hits: List[str] = []
        for lno, line in enumerate(content.splitlines(), start=1):
            if pattern.search(line):
                snippet = line.strip()
                if len(snippet) > 110:
                    snippet = snippet[:107] + "..."
                line_hits.append(f"    L{lno}: {snippet}")

        if pattern.search(p.name) or line_hits:
            matches += 1
            print(f"[{rel}] title={title!r} | type={props.get('type', '-')} | domain={props.get('domain', '-')}")
            if summary:
                print(f"    summary: {summary}")
            for lh in line_hits[:4]:
                print(lh)

    if matches == 0:
        print(f"No existing notes matched {query!r}.")
    else:
        print(f"\nFound {matches} matching file(s). Prefer incremental UPDATE if the same entity/topic exists.")
    return 0


def cmd_pending(vault: Path) -> int:
    found = 0
    for _p, rel, props, _text in iter_content_notes(vault):
        in_inbox = rel.parts[0] == "00-收集箱" and rel.name != "收集箱使用与待审看板.md"
        is_pending = props.get("review") == "pending"
        if in_inbox or is_pending:
            found += 1
            print(f"- [{rel}] {props.get('title', rel.stem)} (review={props.get('review', '-')})")
            if props.get("summary"):
                print(f"  摘要: {props['summary']}")
    if found == 0:
        print("🎉 No pending drafts in Inbox — all notes are reviewed and approved!")
    else:
        print(f"\nTotal {found} item(s) awaiting review.")
    return 0


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|]+', "-", name).strip()
    return cleaned[:60] or "未命名速记"


def cmd_inbox(vault: Path, content: str, title: Optional[str], domain: str, do_sync: bool) -> int:
    today = dt.date.today().isoformat()
    short_title = title.strip() if title else sanitize_filename(content.splitlines()[0][:24])
    safe_name = sanitize_filename(short_title)
    dest = vault / "00-收集箱" / f"{today}-{safe_name}.md"
    counter = 2
    while dest.exists():
        dest = vault / "00-收集箱" / f"{today}-{safe_name}-{counter}.md"
        counter += 1

    one_line = re.sub(r"\s+", " ", content).strip()
    summary = (one_line[:75] + "...") if len(one_line) > 78 else one_line
    summary_escaped = summary.replace('"', '\\"')
    title_escaped = short_title.replace('"', '\\"')

    md = f"""---
title: "{title_escaped}"
type: "inbox"
domain: "{domain}"
status: "active"
review: "pending"
created: {today}
updated: {today}
tags:
  - inbox/quick-capture
summary: "{summary_escaped}"
---

# {short_title}

{content.strip()}

## 迭代日志
- {today}：通过 `mykb inbox` 快速收录（待审阅归档）。
"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(md, encoding="utf-8")
    rel = dest.relative_to(vault)
    print(f"✅ Captured to Inbox: {rel}")
    if do_sync:
        return cmd_sync(vault, f"docs(inbox): capture {short_title}")
    return 0


def cmd_new(vault: Path, note_type: str, title: str, domain: Optional[str], folder: Optional[str]) -> int:
    if note_type not in TYPE_TO_TEMPLATE_AND_DIR:
        print(f"ERROR: Unsupported --type {note_type!r}. Choose from {sorted(TYPE_TO_TEMPLATE_AND_DIR)}", file=sys.stderr)
        return 1

    tpl_name, default_dir, default_dom = TYPE_TO_TEMPLATE_AND_DIR[note_type]
    final_dom = domain or default_dom
    target_dir = folder or (DOMAIN_DEFAULT_DIR.get(final_dom, default_dir) if domain else default_dir)

    tpl_path = vault / "90-系统与模板" / "91-笔记模板" / tpl_name
    today = dt.date.today().isoformat()
    if tpl_path.is_file():
        raw = tpl_path.read_text(encoding="utf-8")
        rendered = raw.replace("{{title}}", title.replace('"', '\\"')).replace("{{date}}", today)
        rendered = re.sub(r'^domain:\s*".*"$', f'domain: "{final_dom}"', rendered, count=1, flags=re.MULTILINE)
    else:
        rendered = f'---\ntitle: "{title}"\ntype: "{note_type}"\ndomain: "{final_dom}"\nstatus: "active"\nreview: "approved"\ncreated: {today}\nupdated: {today}\ntags:\n  - {final_dom}\nsummary: "待补充一句话核心摘要"\n---\n\n# {title}\n'

    dest = vault / target_dir / f"{sanitize_filename(title)}.md"
    if len(dest.relative_to(vault).parts) > 3:
        print("ERROR: Target folder exceeds 2-level Johnny.Decimal depth rule.", file=sys.stderr)
        return 1
    if dest.exists():
        print(f"ERROR: Note already exists at {dest.relative_to(vault)}. Prefer incremental update!", file=sys.stderr)
        return 1

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(rendered, encoding="utf-8")
    print(f"✅ Created new note from template: {dest.relative_to(vault)}")
    return 0


def cmd_open(vault: Path, query: Optional[str]) -> int:
    target_path = vault / "README.md"
    if query:
        hit, _ = find_single_note(vault, query)
        if not hit:
            print(f"No note matched {query!r}.", file=sys.stderr)
            return 1
        target_path = hit[0]

    uri = "obsidian://open?path=" + urllib.parse.quote(str(target_path), safe="")
    sys_name = platform.system()
    try:
        if sys_name == "Darwin":
            subprocess.run(["open", uri], check=True)
        elif sys_name == "Windows":
            os.startfile(uri)  # type: ignore[attr-defined]
        else:
            subprocess.run(["xdg-open", uri], check=True)
        print(f"🚀 Opened in Obsidian: {target_path.relative_to(vault)}")
        return 0
    except Exception as exc:
        print(f"Could not launch Obsidian URI ({uri}): {exc}", file=sys.stderr)
        return 1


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

    for p in iter_vault_notes(vault, include_templates=True):
        rel = p.relative_to(vault)
        if rel.name in ROOT_EXEMPT_MD:
            continue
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

    for b in sorted(vault.rglob("*.base")):
        rel = b.relative_to(vault)
        if any(pt.startswith(".") for pt in rel.parts):
            continue
        all_errors.extend(validate_base_file(b, vault))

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
    if res.returncode == 0:
        try:
            (vault / ".git" / "mykb_last_pull").touch()
        except OSError:
            pass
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
        try:
            (vault / ".git" / "mykb_last_pull").touch()
        except OSError:
            pass
        print("Committed and pushed to remote successfully.")
    else:
        print("Committed locally (push skipped or no remote configured).")
    return 0


def cmd_doctor(vault: Path) -> int:
    print("🩺 Running Knowledge Base Cross-Device & Multi-Agent Health Check...\n")
    ok = True

    # 1. Python & Vault
    print(f"  [OK] Python {platform.python_version()} | Vault -> {vault}")

    # 2. Global CLI in PATH
    mykb_bin = shutil.which("mykb")
    kb_bin = shutil.which("kb")
    if mykb_bin:
        print(f"  [OK] CLI in PATH -> mykb ({mykb_bin})" + (f", kb ({kb_bin})" if kb_bin else ""))
    else:
        ok = False
        print("  [WARN] `mykb` not found in current PATH. Run `./.agents/install-skill.sh` and open a new terminal.")

    # 3. Git identity
    g_name = subprocess.run(["git", "-C", str(vault), "config", "user.name"], capture_output=True, text=True).stdout.strip()
    g_mail = subprocess.run(["git", "-C", str(vault), "config", "user.email"], capture_output=True, text=True).stdout.strip()
    if g_name and g_mail:
        print(f"  [OK] Git Author  -> {g_name} <{g_mail}>")
    else:
        ok = False
        print("  [WARN] Git user.name/email not configured! Run: git config --global user.name 'YourName' && git config --global user.email 'you@example.com'")

    # 4. GitHub Remote & Auth
    if (vault / ".git").is_dir():
        rem = subprocess.run(
            ["git", "-C", str(vault), "remote", "get-url", "origin"], capture_output=True, text=True
        ).stdout.strip()
        if rem:
            try:
                ls_rem = subprocess.run(
                    ["git", "-C", str(vault), "ls-remote", "--heads", "origin"],
                    capture_output=True,
                    text=True,
                    timeout=15,
                    env=non_interactive_git_env(),
                )
                if ls_rem.returncode == 0:
                    print(f"  [OK] GitHub Auth -> Authenticated & reachable ({rem})")
                else:
                    print(f"  [WARN] GitHub Remote ({rem}) unreachable or not logged in on this machine.")
                    print("         To enable sync on a new computer, run `gh auth login` or add your SSH key to GitHub.")
                    print("         (Offline local read/write via `mykb` still works normally!)")
            except subprocess.TimeoutExpired:
                print(f"  [WARN] GitHub SSH/HTTPS check timed out (>15s) for {rem} (slow proxy or offline).")
                print("         Local `mykb` commands work at full speed; retry `mykb pull/sync` when network is stable.")
        else:
            print("  [INFO] No Git remote `origin` configured yet (local-only mode).")

    # 5. Agent Global Skill & Auto-Trigger Rule mounts
    home = Path.home()
    skill_mounts = [
        ("Antigravity Skill", home / ".gemini/config/skills/knowledge-capture/SKILL.md"),
        ("Antigravity Rule", home / ".gemini/config/rules/myknowledge.md"),
        ("Claude Code Skill", home / ".claude/skills/knowledge-capture/SKILL.md"),
        ("Codex Skill", home / ".codex/skills/knowledge-capture/SKILL.md"),
        ("Hermes Skill", home / ".hermes/skills/knowledge-capture/SKILL.md"),
        ("Universal .agents", home / ".agents/skills/knowledge-capture/SKILL.md"),
    ]
    mounted = [label for label, path in skill_mounts if path.is_file()]
    print(f"  [OK] Agent Mounts -> {', '.join(mounted) if mounted else 'None yet (run install-skill)'}")

    # 6. Schema validation
    print("")
    val_rc = cmd_validate(vault)
    return 0 if (ok and val_rc == 0) else val_rc


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="mykb",
        description="Obsidian 1.12+ & Multi-Agent Personal Knowledge Base CLI (zero dependencies)",
    )
    parser.add_argument("--vault", help="Explicit path to vault root", default=None)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_idx = sub.add_parser("index", help="Print compact panorama index of all notes & summaries (ideal first step for AI)")
    p_idx.add_argument("--domain", choices=sorted(VALID_DOMAINS), default=None, help="Filter by domain")
    p_idx.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    p_idx.add_argument("--no-pull", action="store_true", help="Skip silent background git pull")

    p_ctx = sub.add_parser("context", help="Bundle top relevant full notes + backlinks as ready-to-use AI context")
    p_ctx.add_argument("keywords", nargs="+", help="Topic keywords to recall")
    p_ctx.add_argument("--max", type=int, default=3, help="Max full notes to bundle (default: 3)")
    p_ctx.add_argument("--no-pull", action="store_true", help="Skip silent background git pull")

    p_read = sub.add_parser("read", help="Fuzzy-find and print a single note with its incoming backlinks")
    p_read.add_argument("query", help="Note title, filename substring, or relative path")
    p_read.add_argument("--no-pull", action="store_true", help="Skip silent background git pull")

    p_search = sub.add_parser("search", help="Search note titles, properties, and body snippets")
    p_search.add_argument("query", help="Keyword to search")
    p_search.add_argument("--domain", choices=sorted(VALID_DOMAINS), default=None)
    p_search.add_argument("--tag", default=None, help="Filter by tag substring")
    p_search.add_argument("--no-pull", action="store_true")

    p_pend = sub.add_parser("pending", help="List Inbox items & AI drafts awaiting human review")
    p_pend.add_argument("--no-pull", action="store_true")

    p_inbox = sub.add_parser("inbox", help="Quick-capture a fleeting thought or draft into 00-收集箱/")
    p_inbox.add_argument("content", help="Note body text")
    p_inbox.add_argument("--title", default=None, help="Optional title")
    p_inbox.add_argument("--domain", choices=sorted(VALID_DOMAINS), default="inbox")
    p_inbox.add_argument("--sync", action="store_true", help="Immediately commit & push to GitHub")

    p_new = sub.add_parser("new", help="Create a structured note from standard templates")
    p_new.add_argument("--type", required=True, choices=sorted(TYPE_TO_TEMPLATE_AND_DIR.keys()))
    p_new.add_argument("--title", required=True, help="Note title")
    p_new.add_argument("--domain", choices=sorted(VALID_DOMAINS), default=None)
    p_new.add_argument("--folder", default=None, help="Optional 2-level target folder override")

    p_open = sub.add_parser("open", help="Open vault or fuzzy-matched note directly in Obsidian desktop app")
    p_open.add_argument("query", nargs="?", default=None, help="Optional note name to open")

    sub.add_parser("info", help="Show vault location, counts, and git status")
    sub.add_parser("doctor", help="Check cross-device CLI, Git identity, GitHub auth, Agent mounts, and schema")
    sub.add_parser("validate", help="Validate YAML frontmatter, folder depth, .base views, and 2MB size limit")
    sub.add_parser("pull", help="Run git pull --rebase --autostash")

    p_sync = sub.add_parser("sync", help="Validate, git commit, pull --rebase, and push")
    p_sync.add_argument("-m", "--message", required=True, help="Semantic commit message, e.g. 'docs(music): ...'")
    p_sync.add_argument("--no-push", action="store_true", help="Commit locally without pushing")

    args = parser.parse_args()
    vault = resolve_vault_root(args.vault)

    if args.cmd in {"index", "context", "read", "search", "pending"}:
        maybe_auto_pull(vault, disabled=getattr(args, "no_pull", False))

    if args.cmd == "index":
        return cmd_index(vault, args.domain, args.json)
    if args.cmd == "context":
        return cmd_context(vault, args.keywords, args.max)
    if args.cmd == "read":
        return cmd_read(vault, args.query)
    if args.cmd == "search":
        return cmd_search(vault, args.query, args.domain, args.tag)
    if args.cmd == "pending":
        return cmd_pending(vault)
    if args.cmd == "inbox":
        return cmd_inbox(vault, args.content, args.title, args.domain, args.sync)
    if args.cmd == "new":
        return cmd_new(vault, args.type, args.title, args.domain, args.folder)
    if args.cmd == "open":
        return cmd_open(vault, args.query)
    if args.cmd == "info":
        return cmd_info(vault)
    if args.cmd == "doctor":
        return cmd_doctor(vault)
    if args.cmd == "validate":
        return cmd_validate(vault)
    if args.cmd == "pull":
        return cmd_pull(vault)
    if args.cmd == "sync":
        return cmd_sync(vault, args.message, args.no_push)
    return 1


if __name__ == "__main__":
    sys.exit(main())
