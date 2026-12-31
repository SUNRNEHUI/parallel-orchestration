#!/usr/bin/env python3
"""Static compliance, budget, AST, and privacy-leak validator for parallel-orchestration."""

from __future__ import annotations

import ast
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Structural privacy / secret leak patterns (generic only — no personal strings embedded)
PRIVACY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("macOS user home path", re.compile(r"/Users/[A-Za-z0-9._-]+")),
    ("Linux user home path", re.compile(r"/home/[A-Za-z0-9._-]+")),
    ("Windows user home path", re.compile(r"[A-Za-z]:\\Users\\[A-Za-z0-9._-]+")),
    ("Private key block", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    ("GitHub personal access token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("Non-placeholder email address", re.compile(r"\b[A-Za-z0-9._%+-]+@(?!users\.noreply\.github\.com\b)(?!example\.com\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
]

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache"}


def fail(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def check_plugin_manifest() -> None:
    manifest_path = ROOT / "plugin.json"
    if not manifest_path.is_file():
        fail("Missing plugin.json")
    data = json.loads(manifest_path.read_text(encoding="utf-8"))

    for key in ("$schema", "name", "displayName", "version", "description", "logo", "author", "license"):
        if key not in data or not data[key]:
            fail(f"plugin.json missing required field: {key}")

    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", data["name"]):
        fail(f"plugin.json invalid kebab-case name: {data['name']!r}")

    if len(data["description"]) > 200:
        fail(f"plugin.json description too long ({len(data['description'])} > 200)")

    prompts = data.get("suggestedPrompts", [])
    if len(prompts) > 3:
        fail(f"plugin.json suggestedPrompts exceeds max 3 ({len(prompts)})")

    logo_path = ROOT / data["logo"]
    if not logo_path.is_file():
        fail(f"plugin.json logo file not found: {data['logo']}")

    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?", data["version"]):
        fail(f"plugin.json version is not valid SemVer: {data['version']!r}")

    changelog_path = ROOT / "CHANGELOG.md"
    if not changelog_path.is_file():
        fail("Missing CHANGELOG.md")
    changelog_text = changelog_path.read_text(encoding="utf-8")
    top_release = re.search(r"^## \[([^\]]+)\]", changelog_text, re.M)
    if not top_release:
        fail("CHANGELOG.md missing '## [<version>]' release heading")
    if top_release.group(1) != data["version"]:
        fail(
            f"Version mismatch: plugin.json has {data['version']!r}, "
            f"CHANGELOG.md top heading has {top_release.group(1)!r}"
        )
    print(f"VERSION_SYNC_OK: v{data['version']}")


def check_rules() -> None:
    rule_path = ROOT / "rules" / "AGENTS.md"
    if not rule_path.is_file():
        fail("Missing rules/AGENTS.md")
    raw = rule_path.read_bytes()
    if len(raw) == 0 or len(raw) > 4096:
        fail(f"rules/AGENTS.md size out of lean bounds (0 < bytes <= 4096): {len(raw)}")


def check_skill() -> None:
    skill_path = ROOT / "skills" / "parallel-orchestration" / "SKILL.md"
    if not skill_path.is_file():
        fail("Missing skills/parallel-orchestration/SKILL.md")

    text = skill_path.read_text(encoding="utf-8")
    raw = text.encode("utf-8")
    lines = text.splitlines()

    if len(raw) >= 24000:
        fail(f"SKILL.md exceeds 24 KB limit: {len(raw)} bytes")
    if len(lines) > 140:
        fail(f"SKILL.md exceeds 140-line single-hop budget: {len(lines)} lines")

    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        fail("SKILL.md missing YAML frontmatter")

    fm = m.group(1)
    name_m = re.search(r"^name:\s*(\S+)", fm, re.M)
    desc_m = re.search(r"^description:\s*>-\n((?:  .*\n?)+)", fm, re.M)
    if not name_m or not desc_m:
        fail("SKILL.md frontmatter missing name or folded description")

    name = name_m.group(1).strip()
    desc = " ".join(line.strip() for line in desc_m.group(1).splitlines())
    if name != "parallel-orchestration":
        fail(f"SKILL.md name mismatch: {name!r}")
    if len(desc) > 300:
        fail(f"SKILL.md description too long for budget efficiency: {len(desc)} chars")

    py_m = re.search(r"```python\n(.*?)\n```", text, re.S)
    if not py_m:
        fail("SKILL.md missing fenced Python workflow skeleton")
    wrapped = "async def __workflow_top__():\n" + "\n".join(
        f"    {line}" for line in py_m.group(1).splitlines()
    )
    try:
        ast.parse(wrapped)
    except SyntaxError as exc:
        fail(f"SKILL.md Python skeleton syntax error: {exc}")

    print(
        f"SKILL_OK: {len(lines)} lines, {len(raw)} bytes, "
        f"description={len(desc)} chars"
    )


def check_privacy() -> None:
    hits: list[str] = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            path = Path(dirpath) / fname
            rel = path.relative_to(ROOT).as_posix()
            # Skip scanning this validator's own regex definitions
            if rel == "scripts/validate.py":
                continue
            try:
                content = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for label, pattern in PRIVACY_PATTERNS:
                for m in pattern.finditer(content):
                    line_no = content.count("\n", 0, m.start()) + 1
                    hits.append(f"{rel}:{line_no} matched {label}: {m.group(0)!r}")

    if hits:
        fail("Privacy/secret leak detected:\n  " + "\n  ".join(hits))
    print("PRIVACY_SCAN_OK: 0 leaks across repository files")


def main() -> None:
    check_plugin_manifest()
    check_rules()
    check_skill()
    check_privacy()
    print("VALIDATE_ALL_PASS")


if __name__ == "__main__":
    main()
