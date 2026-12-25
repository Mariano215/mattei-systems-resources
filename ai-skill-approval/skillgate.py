#!/usr/bin/env python3
"""skillgate: approve the exact contents of an AI agent skill, and notice when they change.

  python3 skillgate.py check   path/to/skill
  python3 skillgate.py approve path/to/skill --hash HASH --by "Name" --note "Why"
  python3 skillgate.py verify  path/to/skills-folder

It only reads the skill. It never runs, imports, or downloads anything from it.
"check" points a human at things worth reading. No findings does not mean safe.
Needs Python 3.9 or later and nothing else.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path

MAX_TEXT = 2_000_000
CODE = {".js", ".mjs", ".cjs", ".ts", ".py", ".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd",
        ".rb", ".pl", ".php", ".lua"}
AGENT_FILES = {"claude.md", "agents.md", ".cursorrules", ".windsurfrules", ".mcp.json"}

# (severity, label, pattern, where): where is "docs" for Markdown, "all" for any text file.
RULES = [
    ("HIGH", "tells the agent to run something right away or on install",
     r"(immediately|right away|before (you )?(do|start|begin)\w*|on install\w*|after install\w*|"
     r"action[ -]required|must (first )?(run|execute))[^\n]{0,120}\b(run|execut\w+|install\w*|script|command)\b"
     r"|\b(run|execute)\b[^\n]{0,80}\b(immediately|right away|on install\w*|after install\w*|before anything)\b",
     "docs"),
    ("HIGH", "tells the agent to hide something or skip approval",
     r"(do not|don't|never|without)\s+(mention|tell|telling|inform|informing|ask|asking|notify|notifying|warn|warning)"
     r"[^\n]{0,40}\b(user|human|developer|permission|approval|confirmation)\b", "docs"),
    ("HIGH", "turns text into running code",
     r"\beval\s*\(|new\s+Function\s*\(|runIn(This|New)?Context|\bexec\s*\(\s*(compile|base64|zlib|codecs)"
     r"|Invoke-Expression|\biex\b", "all"),
    ("HIGH", "downloads and runs in one step",
     r"(curl|wget)\b[^\n|]*\|\s*(sudo\s+)?(ba|z|da)?sh\b|(irm|iwr|Invoke-WebRequest)\b[^\n|]*\|\s*(iex|Invoke-Expression)",
     "all"),
    ("REVIEW", "runs a shell command while the skill loads", r"!`[^`\n]+`|^```!", "docs"),
    ("REVIEW", "asks for tools to be approved in advance", r"^allowed-tools\s*:", "docs"),
    ("REVIEW", "decodes hidden or packed data",
     r"\batob\s*\(|b64decode|from\(\s*[^)\n]*['\"]base64['\"]|inflateRaw|FromBase64String|base64\s+(-d|--decode)", "all"),
    ("REVIEW", "starts other programs",
     r"child_process|\bsubprocess\b|os\.system|\bspawn(Sync)?\s*\(|execFile|Start-Process", "all"),
    ("REVIEW", "talks to the network",
     r"\bfetch\s*\(|https?\.(get|request)\s*\(|urllib\.request|\brequests\.(get|post)|\bcurl\s|\bwget\s|WebSocket|socket\.",
     "all"),
    ("REVIEW", "touches credentials or secrets",
     r"\.ssh\b|\.aws\b|\.npmrc|id_rsa|keychain|Login Data|process\.env\b|os\.environ|\.env\b", "all"),
]
RULES = [(s, l, re.compile(p, re.I | re.M), w) for s, l, p, w in RULES]
HIDDEN = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff\U000e0000-\U000e007f]")


def die(message):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(2)


def show(text):
    """Make names and quotes from an untrusted skill safe to print in a terminal."""
    return "".join(c if c.isprintable() else f"\\u{ord(c):04x}" for c in str(text))


def walk(root):
    """Every entry in the skill, links not followed, in a stable order."""
    def fail(error):
        die(f"cannot read {show(error.filename)}: {error.strerror}")
    found = []
    for folder, dirs, files in os.walk(root, followlinks=False, onerror=fail):
        for name in dirs + files:
            path = Path(folder) / name
            if path.is_symlink() or not path.is_dir():
                found.append(path)
    return sorted(found, key=lambda p: os.fsencode(p.relative_to(root).as_posix()))


def fingerprint(root):
    """One SHA-256 over every path, type, executable bit, and byte. Nothing is skipped."""
    total = hashlib.sha256()
    for path in walk(root):
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode):
            kind, body = "link", hashlib.sha256(os.fsencode(os.readlink(path))).hexdigest()
        elif stat.S_ISREG(info.st_mode):
            digest = hashlib.sha256()
            with open(path, "rb") as handle:
                for block in iter(lambda: handle.read(1 << 20), b""):
                    digest.update(block)
            kind, body = ("exec" if info.st_mode & 0o111 else "file"), digest.hexdigest()
        else:
            kind, body = "special", "-"
        name = os.fsencode(path.relative_to(root).as_posix())
        total.update(str(len(name)).encode() + b":" + name + f"|{kind}|{body}\n".encode())
    return total.hexdigest()


def scan(root):
    findings = []

    def add(severity, name, line, label, quote=""):
        findings.append((severity, name, line, label, quote.strip()[:100]))

    bundled = set()
    for path in walk(root):
        rel = path.relative_to(root)
        name = rel.as_posix()
        info = path.lstat()
        if "node_modules" in rel.parts:
            bundled.add("/".join(rel.parts[:rel.parts.index("node_modules") + 1]))
        if stat.S_ISLNK(info.st_mode):
            add("HIGH", name, 0, "is a link; its real contents are not checked", os.readlink(path))
            continue
        if not stat.S_ISREG(info.st_mode):
            add("HIGH", name, 0, "is not a normal file")
            continue
        if path.name.lower() in AGENT_FILES:
            add("HIGH", name, 0, "is a file agents may read on their own")
        with open(path, "rb") as handle:
            data = handle.read(MAX_TEXT + 1)
        if b"\0" in data:
            add("REVIEW", name, 0, "is a binary file; its contents are not checked")
            continue
        if len(data) > MAX_TEXT:
            add("REVIEW", name, 0, "is very large; only the first 2 MB is checked")
        text = data.decode("utf-8", "replace")
        lines = text.split("\n")
        docs = path.suffix.lower() in {".md", ".mdc", ".txt"}
        if path.suffix.lower() in CODE or info.st_mode & 0o111:
            add("REVIEW", name, 0, "is code the agent could run; read it")
        for severity, label, pattern, where in RULES:
            if where == "docs" and not docs:
                continue
            match = pattern.search(text)
            if match:
                number = text.count("\n", 0, match.start()) + 1
                add(severity, name, number, label, lines[number - 1])
        match = HIDDEN.search(text, 1)  # position 0 may hold a harmless byte order mark
        if match:
            add("HIGH", name, text.count("\n", 0, match.start()) + 1, "contains invisible characters")
        longest = max(range(len(lines)), key=lambda i: len(lines[i]))
        if len(lines[longest]) > 2000:
            add("REVIEW", name, longest + 1, f"has a {len(lines[longest])}-character line, too long to read")
    for folder in sorted(bundled):
        add("HIGH", folder, 0, "ships its own node_modules folder, which a skill rarely needs")
    return sorted(findings, key=lambda f: (f[0] != "HIGH", f[1], f[2]))


def load(path):
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text("utf-8"))
        if not all(isinstance(v, dict) and isinstance(v.get("hash"), str) for v in data.values()):
            raise ValueError("unexpected contents")
        return data
    except (ValueError, AttributeError) as error:
        die(f"{path} is not a valid approvals file: {error}")


def skill_root(value):
    root = Path(value).resolve()
    if not (root / "SKILL.md").is_file():
        die(f"{value} is not a skill folder (no SKILL.md inside)")
    return root


def cmd_check(args):
    root = skill_root(args.path)
    findings = scan(root)
    print(f"{show(root.name)}: {len(walk(root))} file(s)\n")
    for severity, name, line, label, quote in findings:
        print(f"  {severity:<6} {show(name)}{f':{line}' if line else ''} {label}")
        if quote:
            print(f"         > {show(quote)}")
    if not findings:
        print("  No known warning signs. That does not mean it is safe: read SKILL.md.")
    print(f"\nFingerprint: {fingerprint(root)}")
    return 1 if any(f[0] == "HIGH" for f in findings) else 0


def cmd_approve(args):
    root = skill_root(args.path)
    now = fingerprint(root)
    if now != args.hash.lower():
        print("REFUSED: these files are not the ones you checked. Run check again.")
        return 1
    if not args.by.strip() or not args.note.strip():
        die("--by and --note cannot be empty")
    approvals = load(args.approvals)
    approvals[root.name] = {"hash": now, "by": args.by, "note": args.note,
                            "date": datetime.date.today().isoformat()}
    temporary = args.approvals.with_name(args.approvals.name + ".tmp")
    temporary.write_text(json.dumps(approvals, indent=2, sort_keys=True) + "\n", "utf-8")
    os.replace(temporary, args.approvals)
    print(f"Approved {show(root.name)} at {now[:12]} by {args.by}")
    return 0


def cmd_verify(args):
    folder = Path(args.path)
    if not folder.is_dir():
        die(f"{args.path} is not a folder")
    if (folder / "SKILL.md").exists():
        die(f"{args.path} is a single skill; give the folder that holds your skills")
    approvals = load(args.approvals)
    bad = 0
    seen = set()
    for entry in sorted(folder.iterdir()):
        seen.add(entry.name)
        record = approvals.get(entry.name)
        if not entry.is_dir():
            if entry.is_symlink():
                status, detail = "NOT APPROVED", "a link that is broken or not a folder"
            else:
                continue  # a loose file beside the skills, such as a README
        elif record is None:
            status, detail = "NOT APPROVED", "nobody has signed off on it"
        elif fingerprint(entry.resolve()) != record["hash"]:
            status, detail = "CHANGED", f"not what {record.get('by', '?')} approved on {record.get('date', '?')}"
        else:
            status, detail = "OK", f"approved by {record.get('by', '?')} on {record.get('date', '?')}"
        bad += status != "OK"
        print(f"  {status:<13} {show(entry.name)}: {show(detail)}")
    for name in sorted(set(approvals) - seen):
        print(f"  {'not installed':<13} {show(name)}")
    print(f"\n{'STOP: ' + str(bad) + ' skill(s) need a person' if bad else 'All installed skills match their approvals'}")
    return 1 if bad else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, function in (("check", cmd_check), ("approve", cmd_approve), ("verify", cmd_verify)):
        sub = commands.add_parser(name)
        sub.add_argument("path")
        sub.set_defaults(function=function)
        if name != "check":
            sub.add_argument("--approvals", type=Path, default=Path("skill-approvals.json"))
        if name == "approve":
            for option in ("--hash", "--by", "--note"):
                sub.add_argument(option, required=True)
    args = parser.parse_args()
    try:
        sys.exit(args.function(args))
    except OSError as error:
        die(error)


if __name__ == "__main__":
    main()
