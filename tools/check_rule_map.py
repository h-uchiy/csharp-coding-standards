"""マスター（master）の節が、分類表（rule-map.md）にすべて載っているかを確かめる。

マスターに節を追加したら、分類表にも行を追加し、置き場所（本体・スキル等）を決める。
このスクリプトは、分類表に載っていない節を一覧にする（載っていなければ終了コード 1）。

    python check_rule_map.py <rule-map.md>

分類表の最初の列の書き方:
  - `2.5`              両方の規約の節
  - `新 1.3.1`          新規開発用の節（`新` の後の番号は、次の `修` まで新規開発用）
  - `修 1.5.2`          不具合修正用の節
  - `新 7.1.1・7.1.2、修 7.1.1` のように、`・`・`、` で並べてよい
"""

from __future__ import annotations

import os
import re
import sys

MASTER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "master")
NUMBER = r"\d+(?:\.\d+)+"


def master_sections(path: str) -> list[str]:
    numbers = []
    with open(path, encoding="utf-8") as file:
        for line in file:
            match = re.match(rf"^#{{3,4}} ({NUMBER})[ .]", line)
            if match:
                numbers.append(match.group(1))
    return numbers


def mapped_sections(path: str) -> tuple[set[str], set[str]]:
    new: set[str] = set()
    bugfix: set[str] = set()
    with open(path, encoding="utf-8") as file:
        for line in file:
            if not line.startswith("| ") or line.startswith("| --"):
                continue
            cell = line.split("|")[1]
            target = "both"
            for token in re.findall(rf"新|修|{NUMBER}", cell):
                if token == "新":
                    target = "new"
                elif token == "修":
                    target = "bugfix"
                else:
                    if target in ("both", "new"):
                        new.add(token)
                    if target in ("both", "bugfix"):
                        bugfix.add(token)
    return new, bugfix


def missing(sections: list[str], mapped: set[str]) -> list[str]:
    """分類表にない節。子の節が載っている親の節は、載っているものとみなす。"""
    return [
        number for number in sections
        if number not in mapped and not any(child.startswith(number + ".") for child in mapped)
    ]


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    new, bugfix = mapped_sections(sys.argv[1])
    problems = [
        f"新規開発用 {number}" for number in missing(master_sections(os.path.join(MASTER, "csharp-new.md")), new)
    ] + [
        f"不具合修正用 {number}" for number in missing(master_sections(os.path.join(MASTER, "csharp-bugfix.md")), bugfix)
    ]
    for problem in problems:
        print(f"分類表にない: {problem}")
    print("マスターの節は、すべて分類表にある。" if not problems else f"\n{len(problems)} 件")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
