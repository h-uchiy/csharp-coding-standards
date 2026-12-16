"""マスター（master）から節を取り出す。make_skills.py から使う。"""
import re, sys
import os
_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
NEW = os.path.join(_ROOT, "master", "csharp-new.md")
BUG = os.path.join(_ROOT, "master", "csharp-bugfix.md")

def section(path, number, demote=0):
    """'### 6.4.2 ...' のような見出しから、同じか上のレベルの次の見出しまでを返す。"""
    lines = open(path, encoding="utf-8").read().split("\n")
    start = None
    level = None
    for i, line in enumerate(lines):
        m = re.match(r"^(#{2,4}) " + re.escape(number) + r"[ .]", line)
        if m:
            start, level = i, len(m.group(1))
            break
    if start is None:
        raise SystemExit(f"not found: {number} in {path}")
    end = len(lines)
    for j in range(start + 1, len(lines)):
        m = re.match(r"^(#{1,4}) ", lines[j])
        if m and len(m.group(1)) <= level:
            end = j
            break
        if lines[j].strip() == "---" :
            end = j
            break
    body = lines[start:end]
    if demote:
        body = [("#" * demote + l) if l.startswith("#") else l for l in body]
    return "\n".join(body).rstrip() + "\n"
