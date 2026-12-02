#!/usr/bin/env python3
"""Count the parts of the kit and scan every file for things that must never be in it.

Usage:
    python3 tools/check_kit.py            # prints the counts and any findings, exit 1 if there is a finding
    python3 tools/check_kit.py --counts   # prints only the counts

The counts are what the README says. The tests compare the two, so a number in a
document can never drift away from the real count.
"""
import ast
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

SKIP_DIRS = {".git", "__pycache__", "results", "reports", "drafts", "work", ".venv", "venv", "node_modules"}
DASHES = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"
EMAIL = re.compile(r"[A-Za-z0-9._%+]+@[A-Za-z0-9][A-Za-z0-9.\-]*\.[A-Za-z]{2,}")
URL = re.compile(r"https?://[^\s)>\]\"'`]+")
REPO_HOME = "https://github.com/onittindwani-ai/dead-time-toolkit"
URL_PREFIXES = (
    "https://code.claude.com/", "https://developers.openai.com/", "https://learn.chatgpt.com/",
    "https://forum.cursor.com/",
)
SECRET_SHAPES = [
    re.compile(r"sk-[A-Za-z0-9]{20,}"), re.compile(r"AKIA[0-9A-Z]{16}"), re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"), re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._]{24,}"), re.compile(r"(?i)api[_-]?key\s*[:=]\s*[\"']?[A-Za-z0-9]{16,}"),
]
# Written in pieces so this scanner does not contain the words it forbids.
BANNED_WORDS = ["send" "ora", "business" " os", "co-authored-by", "drive.google" ".com", "docs.google" ".com", "notion" ".so", "notion" ".site",
                "/users/", "c:\\users", "/private/tmp", "gmail.com", "outlook.com", "yahoo.com", "linkedin.com/in/"]
NETWORK_MODULES = {"socket", "ssl", "urllib", "http", "smtplib", "imaplib", "poplib", "ftplib", "telnetlib", "xmlrpc",
                   "requests", "webbrowser", "subprocess", "asyncio", "smtpd", "socketserver"}


def kit_files():
    out = []
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            out.append(os.path.relpath(os.path.join(folder, name), ROOT))
    return out


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as handle:
        return handle.read()


def email_allowed(address):
    domain = address.rsplit("@", 1)[1].lower()
    return domain == "example.test" or domain.endswith(".example.test") or domain.endswith(".invalid") or domain == "example.invalid"


def url_allowed(url):
    url = url.rstrip(".,;:")
    return url == REPO_HOME or url.startswith(URL_PREFIXES)


def hygiene_findings():
    findings = []
    total = 0
    for rel in kit_files():
        path = os.path.join(ROOT, rel)
        total += os.path.getsize(path)
        if rel.endswith((".pyc", ".DS_Store")) or "/.git/" in rel:
            findings.append((rel, "file that should not ship"))
            continue
        if rel.endswith(".png"):
            if os.path.getsize(path) > 600 * 1024:
                findings.append((rel, "image larger than 600 KB"))
            with open(path, "rb") as image:
                if image.read(8) != b"\x89PNG\r\n\x1a\n":
                    findings.append((rel, "not a real PNG"))
            continue
        try:
            text = read(rel)
        except UnicodeDecodeError:
            findings.append((rel, "not a UTF-8 text file"))
            continue
        for ch in DASHES:
            if ch in text:
                findings.append((rel, "dash character U+%04X" % ord(ch)))
        for match in EMAIL.findall(text):
            if not email_allowed(match):
                findings.append((rel, "email address that is not a reserved example address"))
        for url in URL.findall(text):
            if not url_allowed(url):
                findings.append((rel, "link not on the allowed list: %s" % url))
        for shape in SECRET_SHAPES:
            if shape.search(text):
                findings.append((rel, "secret shaped text"))
        lowered = text.lower()
        for word in BANNED_WORDS:
            if word in lowered and rel != os.path.join("tools", "check_kit.py"):
                findings.append((rel, "banned text: %s" % word))
    if total > 5 * 1024 * 1024:
        findings.append(("(whole kit)", "larger than 5 MB: %d bytes" % total))
    return findings


def network_imports():
    """Python files in deadtime/ and tools/ that import a network or mail module."""
    bad = []
    for rel in kit_files():
        if not rel.endswith(".py") or not rel.startswith(("deadtime", "tools")):
            continue
        tree = ast.parse(read(rel))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names = [node.module.split(".")[0]]
            for name in names:
                if name in NETWORK_MODULES:
                    bad.append((rel, name))
    return bad


def count_tests():
    total = 0
    for rel in kit_files():
        if rel.startswith("tests") and os.path.basename(rel).startswith("test_") and rel.endswith(".py"):
            tree = ast.parse(read(rel))
            total += sum(1 for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_"))
    return total


def counts():
    files = kit_files()
    workflows = sorted(f for f in files if f.startswith("workflows/") and f.endswith("WORKFLOW.md"))
    claude = [f for f in files if f.startswith(".claude/skills/") and f.endswith("SKILL.md")]
    codex = [f for f in files if f.startswith(".agents/skills/") and f.endswith("SKILL.md")]
    cursor = [f for f in files if f.startswith(".cursor/rules/deadtime-") and f.endswith(".mdc") and "-00-" not in f]
    with open(os.path.join(ROOT, "data", "datasets.json"), encoding="utf-8") as handle:
        manifest = json.load(handle)
    return {
        "workflows": len(workflows),
        "instruction_files": len(claude) + len(codex) + len(cursor),
        "claude_code_files": len(claude),
        "codex_files": len(codex),
        "cursor_files": len(cursor),
        "datasets": len(manifest["datasets"]),
        "jobs": manifest["total_jobs"],
        "rows": sum(d["rows"] for d in manifest["datasets"]),
        "tests": count_tests(),
        "docs": len([f for f in files if f.startswith("docs/") and f.endswith(".md")]),
        "templates": len([f for f in files if f.startswith("templates/")]),
        "files": len(files),
    }


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    c = counts()
    for key, value in c.items():
        print("%-18s %s" % (key, value))
    if "--counts" in argv:
        return 0
    findings = hygiene_findings() + [(rel, "imports %s" % name) for rel, name in network_imports()]
    for rel, problem in findings:
        print("FINDING %s: %s" % (rel, problem))
    print("%d findings" % len(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
