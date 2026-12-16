"""C# コーディング規約の配置一式を生成する。

新規開発用:
    python build.py new --agent copilot --out <出力先>
不具合修正用（ソリューションを読み、プロジェクトごとのプロファイルを生成する）:
    python build.py bugfix --solution <.sln または .slnx> --agent claude --out <出力先>
食い違いの確認（生成し直した結果と、出力先にあるファイルを比べる。違えば終了コード 1）:
    python build.py bugfix --solution <...> --agent copilot --out <リポジトリのルート> --check

--agent は copilot・claude・both。--out は、リポジトリのルートに当たるフォルダー。
--root は、パスの指定（applyTo・paths）の基準にするリポジトリのルート（既定はソリューションのフォルダー）。
--config は、プロジェクトごとの上書き等を書いた TOML（docs/deploy.md を参照）。
"""

from __future__ import annotations

import argparse
import filecmp
import os
import re
import sys
import tempfile
import tomllib
import xml.etree.ElementTree as ElementTree
from dataclasses import dataclass, field

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from profiles import Project, render  # noqa: E402

SOURCE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PROFILE_PREFIX = "csharp-profile-"

CORE_DESCRIPTION = {
    "new": "C# コーディング規約（新規開発用）",
    "bugfix": "C# コーディング規約（不具合修正用）",
}
PROJECT_RULE_GLOBS = ["**/*.csproj", "**/*.props", "**/*.targets", "**/*.slnx"]

# LangVersion を指定していない場合の既定の C#（今の Visual Studio・.NET SDK でビルドする場合）
DEFAULT_LANGUAGE = {
    "netfx": "7.3",
    ("netstandard", (2, 0)): "7.3",
    ("netstandard", (2, 1)): "8.0",
    ("net", 5): "9.0",
    ("net", 6): "10.0",
    ("net", 7): "11.0",
    ("net", 8): "12.0",
    ("net", 9): "13.0",
    ("net", 10): "14.0",
}


# ---------------------------------------------------------------------------
# 出力
# ---------------------------------------------------------------------------

class Output:
    """出力するファイルを集める。"""

    def __init__(self) -> None:
        self.files: dict[str, str] = {}

    def add(self, relative_path: str, content: str) -> None:
        if relative_path in self.files:
            raise SystemExit(f"同じパスに2回出力しようとした: {relative_path}")
        self.files[relative_path] = content

    def write(self, root: str) -> None:
        for relative_path, content in sorted(self.files.items()):
            path = os.path.join(root, relative_path)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as file:
                file.write(content)


def read_text(*parts: str) -> str:
    with open(os.path.join(SOURCE, *parts), encoding="utf-8") as file:
        return file.read()


def copilot_instructions(globs: list[str], description: str, body: str) -> str:
    return f"---\napplyTo: '{','.join(globs)}'\ndescription: '{description}'\n---\n\n{body}"


def claude_rule(globs: list[str], body: str) -> str:
    paths = "\n".join(f'  - "{glob}"' for glob in globs)
    return f"---\npaths:\n{paths}\n---\n\n{body}"


def add_rule(output: Output, agent: str, name: str, globs: list[str], description: str, body: str) -> None:
    if agent == "copilot":
        output.add(f".github/instructions/{name}.instructions.md", copilot_instructions(globs, description, body))
    else:
        output.add(f".claude/rules/{name}.md", claude_rule(globs, body))


def add_skills(output: Output, agent: str, variant: str) -> None:
    base = ".github/skills" if agent == "copilot" else ".claude/skills"
    for group in ("common", variant):
        directory = os.path.join(SOURCE, "skills", group)
        for name in sorted(os.listdir(directory)):
            output.add(f"{base}/{name}/SKILL.md", read_text("skills", group, name, "SKILL.md"))


# ---------------------------------------------------------------------------
# プロジェクトの読み取り（不具合修正用）
# ---------------------------------------------------------------------------

@dataclass
class ProjectInfo:
    """ソリューションの1つのプロジェクト。"""

    name: str
    path: str
    target_frameworks: list[str]
    language_version: str | None
    nullable: bool
    packages: set[str] = field(default_factory=set)
    references: set[str] = field(default_factory=set)
    defined_types: set[str] = field(default_factory=set)
    shared_directories: set[str] = field(default_factory=set)
    linked_files: set[str] = field(default_factory=set)

    @property
    def directory(self) -> str:
        return os.path.dirname(self.path)


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_xml(path: str) -> ElementTree.Element:
    try:
        return ElementTree.parse(path).getroot()
    except ElementTree.ParseError as error:
        raise SystemExit(f"XML を読めない: {path}: {error}") from error


def solution_projects(solution: str) -> list[str]:
    directory = os.path.dirname(os.path.abspath(solution))
    if solution.lower().endswith(".slnx"):
        root = parse_xml(solution)
        paths = [element.get("Path", "") for element in root.iter() if local_name(element.tag) == "Project"]
    else:
        text = read_solution_text(solution)
        paths = re.findall(r'^Project\("\{[^}]+\}"\)\s*=\s*"[^"]*",\s*"([^"]+)"', text, flags=re.MULTILINE)
    projects = [
        actual_path(os.path.join(directory, path.replace("\\", os.sep)))
        for path in paths
        if path.lower().endswith(".csproj")
    ]
    return sorted(projects)


def read_solution_text(solution: str) -> str:
    """.sln を読む。UTF-8 で読めない場合は、古い Visual Studio が保存した Shift_JIS として読む。"""
    with open(solution, "rb") as file:
        data = file.read()
    for encoding in ("utf-8-sig", "cp932"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise SystemExit(f"ソリューションの文字コードを判定できない: {solution}")


def actual_path(path: str) -> str:
    """パスを正規化する。存在するファイルは、ディスク上の実際の大文字・小文字にそろえる（Windows）。"""
    normalized = os.path.normpath(path)
    return os.path.realpath(normalized) if os.path.exists(normalized) else normalized


def is_under(path: str, directory: str) -> bool:
    """path が directory の中にあるか（Windows では大文字・小文字を区別しない）。"""
    return os.path.normcase(path).startswith(os.path.normcase(directory) + os.sep)


def property_files(project_path: str, root: str) -> list[str]:
    """プロジェクトに読み込まれる Directory.Build.props（親から順）を返す。"""
    chain: list[str] = []
    directory = os.path.dirname(project_path)
    while True:
        candidate = os.path.join(directory, "Directory.Build.props")
        if os.path.isfile(candidate):
            chain.insert(0, candidate)
            with open(candidate, encoding="utf-8-sig") as file:
                imports_parent = "GetPathOfFileAbove('Directory.Build.props'" in file.read()
            if not imports_parent:
                break
        parent = os.path.dirname(directory)
        if parent == directory or not is_under(os.path.join(parent, "x"), os.path.abspath(root)):
            break
        directory = parent
    return chain


def read_properties(paths: list[str]) -> dict[str, str]:
    """PropertyGroup の値を読む（後のファイルが前を上書きする）。条件付きの値は、最初に現れたものを使う。"""
    properties: dict[str, str] = {}
    for path in paths:
        seen: set[str] = set()
        for group in parse_xml(path).iter():
            if local_name(group.tag) != "PropertyGroup":
                continue
            for element in group:
                name = local_name(element.tag)
                value = (element.text or "").strip()
                if value and name not in seen:
                    properties[name] = value
                    seen.add(name)
    return properties


def resolve(base_directory: str, include: str) -> str:
    include = include.replace("$(MSBuildThisFileDirectory)", "").replace("$(MSBuildProjectDirectory)", "")
    return os.path.normpath(os.path.join(base_directory, include.replace("\\", os.sep)))


def scan_defined_types(directory: str) -> set[str]:
    """プロジェクトのソースで自前に定義している、構文に必要な型を探す。"""
    found: set[str] = set()
    patterns = {
        "System.Runtime.CompilerServices.IsExternalInit": (r"namespace\s+System\.Runtime\.CompilerServices\b", r"\bclass\s+IsExternalInit\b"),
        "System.Index": (r"namespace\s+System\s*[;{]", r"\bstruct\s+Index\b"),
    }
    for current, directories, files in os.walk(directory):
        directories[:] = [name for name in directories if name.lower() not in ("bin", "obj", ".vs")]
        for name in files:
            if not name.endswith(".cs"):
                continue
            with open(os.path.join(current, name), encoding="utf-8-sig", errors="replace") as file:
                text = file.read()
            for type_name, (namespace_pattern, type_pattern) in patterns.items():
                if re.search(namespace_pattern, text) and re.search(type_pattern, text):
                    found.add(type_name)
    return found


def read_project(path: str, root: str, config: dict) -> ProjectInfo:
    name = os.path.splitext(os.path.basename(path))[0]
    directory = os.path.dirname(path)
    properties = read_properties(property_files(path, root) + [path])
    overrides = config.get("projects", {}).get(name, {})

    frameworks_text = (
        overrides.get("target_frameworks")
        or properties.get("TargetFrameworks")
        or properties.get("TargetFramework")
        or properties.get("TargetFrameworkVersion")
    )
    if not frameworks_text:
        raise SystemExit(f"{name}: TargetFramework を読み取れない。設定ファイルの [projects.{name}] に target_frameworks を書く。")
    if "$(" in frameworks_text:
        raise SystemExit(f"{name}: TargetFramework に変数がある（{frameworks_text}）。設定ファイルの [projects.{name}] に target_frameworks を書く。")
    frameworks = [value.strip() for value in frameworks_text.split(";") if value.strip()]

    project = ProjectInfo(
        name=name,
        path=path,
        target_frameworks=frameworks,
        language_version=overrides.get("language_version") or properties.get("LangVersion"),
        nullable=str(overrides.get("nullable", properties.get("Nullable", "disable"))).lower() == "enable",
    )

    root_element = parse_xml(path)
    for element in root_element.iter():
        tag = local_name(element.tag)
        include = element.get("Include", "")
        if tag == "PackageReference" and include:
            project.packages.add(include)
        elif tag == "Reference" and include:
            project.references.add(include.split(",")[0].strip())
        elif tag == "Import" and element.get("Label") == "Shared":
            project.shared_directories.add(os.path.dirname(resolve(directory, element.get("Project", ""))))
        elif tag == "Compile" and include and not any(char in include for char in "*?"):
            file_path = actual_path(resolve(directory, include))
            if not is_under(file_path, directory):
                project.linked_files.add(file_path)

    packages_config = os.path.join(directory, "packages.config")
    if os.path.isfile(packages_config):
        for element in parse_xml(packages_config).iter():
            if local_name(element.tag) == "package" and element.get("id"):
                project.packages.add(element.get("id", ""))

    project.packages.update(overrides.get("packages", []))
    project.defined_types = scan_defined_types(directory)
    return project


def framework_key(target_framework: str) -> object:
    tfm = target_framework.lower()
    if tfm.startswith("v") or re.fullmatch(r"net\d{2,3}", tfm):
        return "netfx"
    if tfm.startswith("netstandard"):
        major, minor = tfm.removeprefix("netstandard").split(".")[:2]
        return ("netstandard", (int(major), int(minor)))
    match = re.match(r"net(\d+)\.", tfm)
    if match:
        return ("net", int(match.group(1)))
    raise SystemExit(f"TargetFramework を解釈できない: {target_framework}")


def language_version(project: ProjectInfo, target_framework: str, config: dict) -> str:
    latest = config.get("language", {}).get("latest", "14.0")
    value = (project.language_version or "default").strip().lower()
    if value in ("latest", "latestmajor", "preview"):
        return latest
    if value == "default":
        key = framework_key(target_framework)
        if key not in DEFAULT_LANGUAGE:
            raise SystemExit(f"{project.name}: {target_framework} の既定の C# がわからない。設定ファイルで language_version を指定する。")
        return DEFAULT_LANGUAGE[key]
    if re.fullmatch(r"\d+", value):
        return f"{value}.0"
    if re.fullmatch(r"\d+\.\d+", value):
        return value
    raise SystemExit(f"{project.name}: LangVersion を解釈できない: {project.language_version}")


def variants(project: ProjectInfo, config: dict) -> list[Project]:
    return [
        Project(
            name=project.name,
            language_version=language_version(project, framework, config),
            target_framework=framework,
            packages=frozenset(project.packages),
            references=frozenset(project.references),
            defined_types=frozenset(project.defined_types),
            nullable=project.nullable,
        )
        for framework in project.target_frameworks
    ]


def relative_glob(path: str, root: str, directory: bool) -> str:
    try:
        relative = os.path.relpath(path, root).replace(os.sep, "/")
    except ValueError as error:
        # Windows で、path と root のドライブが違う場合
        raise SystemExit(f"リポジトリのルートと違うドライブにある: {path}（--root を確かめる）") from error
    if relative.startswith(".."):
        raise SystemExit(f"リポジトリのルートの外にある: {path}（--root を確かめる）")
    return f"{relative}/**/*.cs" if directory else relative


def slug(text: str) -> str:
    # 英数字と、日本語などの文字は残し、それ以外（記号・空白）を - にする
    return re.sub(r"[\W_]+", "-", text.lower()).strip("-") or "project"


MAX_NAME_PART = 40


def short_list(items: list[str], limit: int = 5) -> str:
    """先頭の limit 個を並べ、残りは件数だけにする（タイトルが長くなりすぎないように）。"""
    shown = ", ".join(items[:limit])
    return shown if len(items) <= limit else f"{shown} ほか {len(items) - limit} 件"


def profile_name(owners: frozenset[str], other_groups: int) -> str:
    """プロファイルのファイル名の一部。Windows のパスの長さの上限を超えないよう、短くする。

    1つのプロジェクト: <プロジェクト名>
    複数のプロジェクトでコンパイルされる共有のコード: shared-<最初のプロジェクト名>-and-<残りの数>-more
    内容が同じで1つにまとめたもの: さらに -and-<まとめた数>-more
    """
    names = sorted(owners)
    name = slug(names[0])[:MAX_NAME_PART].rstrip("-")
    if len(names) > 1:
        name = f"shared-{name}-and-{len(names) - 1}-more"
    if other_groups:
        name += f"-and-{other_groups}-more"
    return name


def build_profiles(solution: str, root: str, config: dict, features: dict) -> list[tuple[str, str, list[str]]]:
    """（ファイル名の一部、本文、パスの指定）のリストを返す。"""
    project_paths = solution_projects(solution)
    missing = [path for path in project_paths if not os.path.isfile(path)]
    for path in missing:
        print(f"警告: ソリューションにあるプロジェクトが見つからないため、飛ばす: {path}", file=sys.stderr)
    if missing:
        print("      このプロジェクトのファイルには、プロファイルが生成されない（本体だけが読み込まれる）。", file=sys.stderr)
    projects = [read_project(path, root, config) for path in project_paths if path not in missing]
    if not projects:
        raise SystemExit(f"ソリューションに C# のプロジェクトがない: {solution}")
    by_name = {project.name: project for project in projects}

    # パスの指定ごとに、そのファイルをコンパイルするプロジェクトの集合を求める。
    owners: dict[str, frozenset[str]] = {
        relative_glob(project.directory, root, directory=True): frozenset([project.name]) for project in projects
    }
    shared: dict[str, set[str]] = {}
    for project in projects:
        # 共有プロジェクト（.projitems）のフォルダー
        for directory in project.shared_directories:
            shared.setdefault(relative_glob(directory, root, directory=True), set()).add(project.name)
        # リンクしたファイル。別のプロジェクトのフォルダーにある場合は、そのプロジェクトも含める
        for file_path in project.linked_files:
            names = shared.setdefault(relative_glob(file_path, root, directory=False), set())
            names.add(project.name)
            names.update(owner.name for owner in projects if is_under(file_path, owner.directory))
    owners.update({glob: frozenset(names) for glob, names in shared.items()})

    # 内容が同じプロファイルになるものを、1つのファイルにまとめる。
    groups: dict[str, tuple[list[frozenset[str]], list[str]]] = {}
    for glob, names in owners.items():
        project_variants = [variant for name in sorted(names) for variant in variants(by_name[name], config)]
        key = render(features, "", project_variants)
        owner_sets, globs = groups.setdefault(key, ([], []))
        if names not in owner_sets:
            owner_sets.append(names)
        globs.append(glob)

    results: list[tuple[str, str, list[str]]] = []
    used: set[str] = set()
    for owner_sets, globs in sorted(groups.values(), key=lambda value: sorted(value[1])[0].lower()):
        ordered = sorted(owner_sets, key=lambda names: (len(names), sorted(names)))
        titles = [
            next(iter(names)) if len(names) == 1 else f"共有のコード（{short_list(sorted(names))} でコンパイルされる）"
            for names in ordered
        ]
        first = ordered[0]
        name = profile_name(first, len(owner_sets) - 1)
        base, number = name, 2
        while name in used:
            name, number = f"{base}-{number}", number + 1
        used.add(name)
        # まとめたものは内容が同じなので、最初の集合の条件で本文を作る
        project_variants = [variant for project_name in sorted(first) for variant in variants(by_name[project_name], config)]
        results.append((name, render(features, short_list(titles), project_variants), sorted(globs)))
    return results


# ---------------------------------------------------------------------------
# 生成
# ---------------------------------------------------------------------------

def generate(arguments: argparse.Namespace) -> Output:
    output = Output()
    agents = ["copilot", "claude"] if arguments.agent == "both" else [arguments.agent]
    config: dict = {}
    if arguments.config:
        with open(arguments.config, "rb") as file:
            config = tomllib.load(file)

    for agent in agents:
        if arguments.target == "new":
            add_rule(output, agent, "csharp", ["**/*.cs"], CORE_DESCRIPTION["new"], read_text("core", "new", "csharp.md"))
            add_rule(output, agent, "csharp-project", PROJECT_RULE_GLOBS,
                     "C# のプロジェクトの構成（新規開発用）", read_text("core", "new", "csharp-project.md"))
            add_skills(output, agent, "new")
        else:
            add_rule(output, agent, "csharp", ["**/*.cs"], CORE_DESCRIPTION["bugfix"], read_text("core", "bugfix", "csharp.md"))
            add_skills(output, agent, "bugfix")
            with open(os.path.join(SOURCE, "data", "features.toml"), "rb") as file:
                features = tomllib.load(file)
            root = os.path.abspath(arguments.root or os.path.dirname(os.path.abspath(arguments.solution)))
            for name, body, globs in build_profiles(os.path.abspath(arguments.solution), root, config, features):
                add_rule(output, agent, PROFILE_PREFIX + name, globs, f"プロファイル（{name}）", body)

    if arguments.target == "new":
        for name in (".editorconfig", "Directory.Build.props", "Directory.Packages.props"):
            output.add(name, read_text("config", "new", name))
    return output


def stale_profiles(out: str) -> list[str]:
    """出力先にある、生成し直した結果に含まれないプロファイル。"""
    found = []
    for directory in (".github/instructions", ".claude/rules"):
        path = os.path.join(out, directory)
        if os.path.isdir(path):
            found += [f"{directory}/{name}" for name in os.listdir(path) if name.startswith(PROFILE_PREFIX)]
    return found


def check(output: Output, out: str) -> int:
    with tempfile.TemporaryDirectory() as temporary:
        output.write(temporary)
        problems = []
        for relative_path in sorted(output.files):
            deployed = os.path.join(out, relative_path)
            if not os.path.isfile(deployed):
                problems.append(f"ない: {relative_path}")
            elif not filecmp.cmp(deployed, os.path.join(temporary, relative_path), shallow=False):
                problems.append(f"違う: {relative_path}")
        problems += [f"余分: {path}" for path in stale_profiles(out) if path not in output.files]
    for problem in problems:
        print(problem)
    print("食い違いはない。" if not problems else f"\n食い違い: {len(problems)} 件。build.py を実行し直す。")
    return 1 if problems else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", choices=["new", "bugfix"])
    parser.add_argument("--agent", choices=["copilot", "claude", "both"], required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--solution")
    parser.add_argument("--root")
    parser.add_argument("--config")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--clean-profiles", action="store_true", help="出力先にある古いプロファイルを削除してから書く")
    arguments = parser.parse_args()
    if arguments.target == "bugfix" and not arguments.solution:
        parser.error("bugfix には --solution が必要")

    output = generate(arguments)
    if arguments.check:
        return check(output, arguments.out)
    if arguments.clean_profiles:
        for path in stale_profiles(arguments.out):
            os.remove(os.path.join(arguments.out, path))
    output.write(arguments.out)
    for relative_path in sorted(output.files):
        print(relative_path)
    leftovers = [path for path in stale_profiles(arguments.out) if path not in output.files]
    if leftovers:
        print("\n古いプロファイルが残っている（--clean-profiles で削除できる）:")
        for path in leftovers:
            print(f"  {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
