"""features.toml から、1つのプロジェクトのプロファイル（不具合修正用）を組み立てる。

build.py から使う。単独でも、条件を指定して見本を出力できる。

    python profiles.py <features.toml> --name Orders --cs 7.3 --tfm net45 \
        --pkg System.ValueTuple --ref System.Data.Entity --nullable disable
"""

from __future__ import annotations

import argparse
import fnmatch
import re
import sys
import tomllib
from dataclasses import dataclass, field

SECTION_TITLES = {
    "2": "2. 不変性と再代入",
    "2.5": "2.5 再代入の代わりの書き方",
    "3": "3. コレクションを構築するループ",
    "4": "4. 防御的プログラミング",
    "4.1": "4.1 null の扱い",
    "4.2": "4.2 引数の検証",
    "4.3": "4.3 コレクションのプロパティ",
    "6": "6. Modern C# の書き方",
    "6.5": "6.5 非同期処理",
    "6.6": "6.6 リソース管理",
}


@dataclass(frozen=True)
class Project:
    """プロファイルを作るプロジェクトの条件。"""

    name: str
    language_version: str
    target_framework: str
    packages: frozenset[str] = field(default_factory=frozenset)
    references: frozenset[str] = field(default_factory=frozenset)
    defined_types: frozenset[str] = field(default_factory=frozenset)
    nullable: bool = False


def version_tuple(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split("."))


def framework_family(target_framework: str) -> tuple[str, tuple[int, ...]]:
    """TFM（net48、v4.0、net8.0-windows、netstandard2.0 等）を、種類とバージョンにする。"""
    tfm = target_framework.strip().lower()
    if tfm.startswith("v"):
        return "netfx", version_tuple(tfm[1:])
    if tfm.startswith("netstandard"):
        return "netstandard", version_tuple(tfm.removeprefix("netstandard"))
    match = re.fullmatch(r"net(\d+)\.(\d+)(-.+)?", tfm)
    if match:
        return "net", (int(match.group(1)), int(match.group(2)))
    match = re.fullmatch(r"net(\d)(\d)(\d)?", tfm)
    if match:
        digits = [int(digit) for digit in match.groups() if digit is not None]
        return "netfx", tuple(digits)
    raise ValueError(f"TargetFramework を解釈できない: {target_framework}")


def condition_holds(condition: str, project: Project) -> bool:
    family, framework_version = framework_family(project.target_framework)
    match = re.fullmatch(r"(cs|netfx|net|netstandard)(>=|<)([\d.]+)", condition)
    if match:
        kind, operator, version_text = match.groups()
        required = version_tuple(version_text)
        if kind == "cs":
            actual = version_tuple(project.language_version)
        elif kind == family:
            actual = framework_version
        else:
            return False
        return actual >= required if operator == ">=" else actual < required
    if condition.startswith("pkg:"):
        pattern = condition.removeprefix("pkg:").lower()
        return any(fnmatch.fnmatch(package.lower(), pattern) for package in project.packages)
    if condition.startswith("ref:"):
        name = condition.removeprefix("ref:").lower()
        return any(reference.lower() == name for reference in project.references)
    if condition.startswith("type:"):
        return condition.removeprefix("type:") in project.defined_types
    raise ValueError(f"条件を解釈できない: {condition}")


def applies(entry: dict, project: Project) -> bool:
    return any(all(condition_holds(condition, project) for condition in group) for group in entry["when"])


def applies_to_all(entry: dict, variants: list[Project]) -> bool:
    return all(applies(entry, variant) for variant in variants)


def render(features: dict, title: str, variants: list[Project]) -> str:
    """variants のすべてで使える書き方だけを書いたプロファイルを返す。

    variants は、1つのプロジェクトの TargetFramework ごとの条件、または、
    同じファイルをコンパイルする複数のプロジェクトの条件。
    """
    syntax = [entry for entry in features.get("syntax", []) if applies_to_all(entry, variants)]
    apis = features.get("api", [])
    available_apis = [entry for entry in apis if applies_to_all(entry, variants)]
    missing_apis = [entry for entry in apis if "fallback" in entry and not applies_to_all(entry, variants)]
    data_access = [
        entry for entry in features.get("data_access", [])
        if any(applies(entry, variant) for variant in variants)
    ]
    nullable = all(variant.nullable for variant in variants)
    frameworks = sorted({variant.target_framework for variant in variants})
    languages = sorted({variant.language_version for variant in variants}, key=version_tuple)
    packages = sorted(set().union(*(variant.packages for variant in variants)))

    lines = [
        f"# プロファイル: {title}",
        "",
        "このプロファイルは、規約の本体に加えて、このプロジェクトで使う書き方を示す。",
        "",
        "## 前提",
        "",
        f"- `TargetFramework`: {', '.join(frameworks)}",
        f"- C# の言語バージョン: {', '.join(languages)}",
        f"- Nullable 参照型: {'有効（新しく書くコードで、null になりうる参照に `?` を付ける）' if nullable else '無効（参照型に `?` を付けない）'}",
    ]
    if packages:
        lines.append(f"- 考慮したパッケージ: {', '.join(packages)}")
    distinct = {(v.target_framework, v.language_version, v.packages, v.references, v.defined_types, v.nullable) for v in variants}
    if len(distinct) > 1:
        lines.append("- 複数の条件でコンパイルされるため、そのすべてで使える書き方だけを書いている。")
    lines += [
        "",
        "`.csproj` の設定がこの前提と違う場合は、作業を始めずに報告する。",
    ]

    by_section: dict[str, list[str]] = {}
    for entry in syntax + available_apis:
        by_section.setdefault(entry["section"], []).append(entry["guide"])

    if by_section:
        lines += ["", "## 追加で使う書き方", ""]
        for section in sorted(by_section, key=lambda key: version_tuple(key)):
            lines.append(f"**{SECTION_TITLES.get(section, section)}**")
            lines.append("")
            lines += [f"- {guide}" for guide in by_section[section]]
            lines.append("")
    if missing_apis:
        lines += ["## このプロジェクトで使えないもの", ""]
        lines += [f"- {entry['fallback']}" for entry in missing_apis]
        lines.append("")
    if data_access:
        lines += ["## データアクセス", ""]
        lines += [f"- {entry['guide']}" for entry in data_access]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("features")
    parser.add_argument("--name", required=True)
    parser.add_argument("--cs", required=True, help="C# の言語バージョン（例: 7.3）")
    parser.add_argument("--tfm", required=True, help="TargetFramework（例: net40、net48、net8.0-windows）")
    parser.add_argument("--pkg", action="append", default=[])
    parser.add_argument("--ref", action="append", default=[])
    parser.add_argument("--type", action="append", default=[])
    parser.add_argument("--nullable", choices=["enable", "disable"], default="disable")
    arguments = parser.parse_args()

    with open(arguments.features, "rb") as file:
        features = tomllib.load(file)
    project = Project(
        name=arguments.name,
        language_version=arguments.cs,
        target_framework=arguments.tfm,
        packages=frozenset(arguments.pkg),
        references=frozenset(arguments.ref),
        defined_types=frozenset(arguments.type),
        nullable=arguments.nullable == "enable",
    )
    sys.stdout.write(render(features, arguments.name, [project]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
