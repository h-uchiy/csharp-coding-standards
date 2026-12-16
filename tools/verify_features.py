"""features.toml の構文の行（[[syntax]]）の最小の C# のバージョンを、実際のコンパイラーで確かめる。

各行の test のコードを、
  - when に書いた最小の C# のバージョンでコンパイルでき、
  - 1つ前の C# のバージョンではコンパイルできない
ことを確かめる。API の可用性（TargetFramework）は確かめない（.NET 10 の参照アセンブリでコンパイルする）。

使い方:
    python verify_features.py <features.toml>

.NET SDK（10 以降）が必要。SDK に含まれる csc.dll と、Microsoft.NETCore.App.Ref の参照アセンブリを使う。
"""

from __future__ import annotations

import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib

LANGUAGE_VERSIONS = ["7.0", "7.1", "7.2", "7.3", "8.0", "9.0", "10.0", "11.0", "12.0", "13.0", "14.0"]


def find_dotnet_root() -> str:
    dotnet = shutil.which("dotnet")
    if dotnet is None:
        sys.exit(".NET SDK が見つからない。")
    return os.path.dirname(os.path.realpath(dotnet))


def find_compiler(root: str) -> str:
    candidates = sorted(glob.glob(os.path.join(root, "sdk", "*", "Roslyn", "bincore", "csc.dll")))
    if not candidates:
        sys.exit("csc.dll が見つからない。")
    return candidates[-1]


def find_references(root: str) -> list[str]:
    candidates = sorted(glob.glob(os.path.join(root, "packs", "Microsoft.NETCore.App.Ref", "*", "ref", "net*")))
    if not candidates:
        sys.exit("Microsoft.NETCore.App.Ref が見つからない。")
    return sorted(glob.glob(os.path.join(candidates[-1], "*.dll")))


def minimum_language_version(when: list[list[str]]) -> str | None:
    versions = [
        condition.removeprefix("cs>=")
        for group in when
        for condition in group
        if condition.startswith("cs>=")
    ]
    return min(versions, key=LANGUAGE_VERSIONS.index) if versions else None


def source_for(test: str, toplevel: bool) -> str:
    body = test if toplevel else f"internal class Holder\n{{\n    {test}\n}}"
    return f"namespace Verify\n{{\n{body}\n}}\n"


def compiles(compiler: str, references: list[str], source: str, language_version: str, workdir: str) -> tuple[bool, str]:
    source_path = os.path.join(workdir, "Test.cs")
    with open(source_path, "w", encoding="utf-8") as file:
        file.write(source)
    arguments = [
        "dotnet", "exec", compiler,
        "-nologo", "-noconfig", "-nostdlib+", "-target:library",
        f"-langversion:{language_version}",
        f"-out:{os.path.join(workdir, 'Test.dll')}",
        *[f"-reference:{reference}" for reference in references],
        source_path,
    ]
    result = subprocess.run(arguments, capture_output=True, text=True, check=False)
    errors = [line for line in result.stdout.splitlines() if re.search(r"error CS\d+", line)]
    return result.returncode == 0, "\n".join(errors)


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    with open(sys.argv[1], "rb") as file:
        features = tomllib.load(file)

    root = find_dotnet_root()
    compiler = find_compiler(root)
    references = find_references(root)
    failures = 0

    with tempfile.TemporaryDirectory() as workdir:
        for feature in features.get("syntax", []):
            test = feature.get("test")
            minimum = minimum_language_version(feature["when"])
            if test is None or minimum is None:
                print(f"SKIP  {feature['id']}: test または cs の条件がない")
                continue
            source = source_for(test, feature.get("toplevel", False))
            ok_at_minimum, errors_at_minimum = compiles(compiler, references, source, minimum, workdir)
            index = LANGUAGE_VERSIONS.index(minimum)
            previous = LANGUAGE_VERSIONS[index - 1] if index > 0 else None
            ok_at_previous = False
            if previous is not None:
                ok_at_previous, _ = compiles(compiler, references, source, previous, workdir)

            passed = ok_at_minimum and not ok_at_previous
            failures += 0 if passed else 1
            status = "OK  " if passed else "FAIL"
            detail = f"C# {minimum} でコンパイル{'できる' if ok_at_minimum else 'できない'}"
            if previous is not None:
                detail += f"、C# {previous} でコンパイル{'できる' if ok_at_previous else 'できない'}"
            print(f"{status}  {feature['id']}: {detail}")
            if not ok_at_minimum:
                print(f"      {errors_at_minimum}")

    print(f"\n失敗: {failures} 件")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
