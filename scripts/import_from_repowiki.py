#!/usr/bin/env python3
"""Convert Qoder repowiki (content/) into a flattened GitHub wiki structure.

- Flattens nested category dirs into "Cat - Sub - Page" page names
  (GitHub wiki renders only root-level .md files).
- Rewrites `](file://<repo-path>#anchor)` citations into absolute
  github.com/voidvec/fulla blob URLs (with #anchor kept).
- Applies the authforge -> fulla rename mapping (identifiers only;
  OAuth2 protocol terms untouched), incl. page/file names.
- Generates Home.md and _Sidebar.md from the original tree.
"""
import os
import re
import sys
from pathlib import Path
from collections import Counter

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    "../authforge/.qoder/repowiki/zh/content")
DST = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(".")
REPO_URL = "https://github.com/voidvec/fulla/blob/master"

# ordered longest-first; OAuth2 camel-case protocol words deliberately absent
REPLACEMENTS = [
    ("AUTHFORGE", "FULLA"),
    ("AuthForge", "Fulla"),
    ("Authforge", "Fulla"),
    ("authforge", "fulla"),
    ("OAUTH2_", "FULLA_"),
    ("oauth2_db_prod", "fulla_db_prod"),
    ("oauth2_db", "fulla_db"),
    ("oauth2_user", "fulla_user"),
    ("oauth2-prometheus", "fulla-prometheus"),
    ("oauth2-postgres", "fulla-postgres"),
    ("oauth2-frontend", "fulla-frontend"),
    ("oauth2-backend", "fulla-backend"),
    ("oauth2-admin", "fulla-admin"),
    ("oauth2-redis", "fulla-redis"),
]

# repo-path rewrites for links whose targets moved (Phase 1 / mirror policy)
PATH_REDIRECTS = [
    (".kiro/specs/", "docs/history/design/kiro-specs/"),
    (".codebuddy/rules/", ".claude/rules/"),
    (".codebuddy/skills/", ".claude/skills/"),
    (".codebuddy/agents/", ".claude/agents/"),
    (".codebuddy/commands/", ".claude/commands/"),
    (".zcode/skills/", ".claude/skills/"),
]

LINK_RE = re.compile(r"\]\(file://([^)#]+)(#[^)]*)?\)")


def replace_all(text: str) -> str:
    for old, new in REPLACEMENTS:
        text = text.replace(old, new)
    return text


def redirect(path: str) -> str:
    for old, new in PATH_REDIRECTS:
        if path.startswith(old):
            return new + path[len(old):]
    return path


def page_name(rel: Path) -> str:
    parts = list(rel.with_suffix("").parts)
    # collapse "Dir/Dir.md" self-repeating tails: [a, b, b] -> [a, b]
    if len(parts) >= 2 and parts[-1] == parts[-2]:
        parts = parts[:-1]
    return replace_all(" - ".join(parts))


def main():
    src, dst = SRC.resolve(), DST.resolve()
    md_files = sorted(p.relative_to(src) for p in src.rglob("*.md"))
    stats = Counter()
    tree = {}  # top-dir -> list[(page, original_rel)]

    for rel in md_files:
        name = page_name(rel)
        text = (src / rel).read_text(encoding="utf-8")

        def sub(m):
            stats["links"] += 1
            frag = m.group(2) or ""
            return f"]({REPO_URL}/{redirect(m.group(1))}{frag})"

        text = LINK_RE.sub(sub, text)
        text = replace_all(text)
        (dst / f"{name}.md").write_text(text, encoding="utf-8", newline="\n")
        stats["pages"] += 1
        top = rel.parts[0] if len(rel.parts) > 1 else ""
        tree.setdefault(top, []).append((name, rel))

    # _Sidebar.md — preserve original hierarchy
    lines = ["**fulla wiki**", ""]
    for top in sorted(tree):
        if not top:
            lines += [f"- [[{n}]]" for n, _ in tree[top]]
    for top in sorted(k for k in tree if k):
        subs = {}
        for name, rel in tree[top]:
            sub = rel.parts[1] if len(rel.parts) > 2 else ""
            subs.setdefault(sub, []).append(name)
        lines.append(f"- **{replace_all(top)}**")
        for sub in sorted(subs):
            indent = "  - " if sub else "  "
            if sub:
                lines.append(f"  - {replace_all(sub)}")
                indent = "    - "
            lines += [f"{indent}[[{n}]]" for n in sorted(subs[sub])]
    (dst / "_Sidebar.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    # Home.md — generated landing page
    home = [
        "# fulla wiki",
        "",
        "> 高性能 C++ 开源 IAM 核心 + 商业增强模块 —— 中文 wiki",
        "> （由仓库 wiki 工具导出快照转换生成；页面内 `github.com` 链接指向源码位置）",
        "",
        "## 快速入口",
        "",
        "- [[快速开始]]",
        "- [[开发指南]]",
        "- [[附录]]",
        "",
        "## 内容导航",
        "",
    ]
    for top in sorted(k for k in tree if k):
        first = sorted(tree[top])[0][0]
        n = len(tree[top])
        home.append(f"- **{replace_all(top)}**（{n} 页）— [[{first}]]")
    (dst / "Home.md").write_text("\n".join(home) + "\n", encoding="utf-8", newline="\n")

    print(f"pages={stats['pages']} links_rewritten={stats['links']} sidebar_groups={len(tree)}")


if __name__ == "__main__":
    main()
