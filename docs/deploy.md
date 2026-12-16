# C# コーディング規約の配置と保守

GitHub Copilot と Claude Code に、C# コーディング規約（新規開発用・不具合修正用）を読ませるための手順。1つのリポジトリには、どちらか片方の規約だけを配置する。

## 構成

| パス | 内容 |
| ---- | ---- |
| `master/` | 規約の詳細版（正本。人間が読む）。規則を変えるときは、まずここを直す |
| `rule-map.md` | 分類表。マスターの節ごとに、置き場所（本体・スキル・プロファイル等）を決める |
| `core/new/`、`core/bugfix/` | 常に読み込む本体（新規開発用は `.csproj` 等の規則も） |
| `skills/common/`、`skills/new/`、`skills/bugfix/` | 必要な時だけ読み込むスキル |
| `data/features.toml` | 不具合修正用のプロファイルの元データ（構文・API・データアクセス） |
| `config/new/` | 新規開発用の `.editorconfig`・`Directory.Build.props`・`Directory.Packages.props` |
| `tools/build.py` | 配置一式を生成する |
| `tools/make_skills.py` | マスターの節からスキルを生成する（`csharp-ef6`・`csharp-linq-to-sql` は手で書いたもの） |
| `tools/verify_features.py` | `features.toml` の構文の行を、コンパイラーで確かめる（.NET SDK 10 以降が必要） |
| `tools/check_rule_map.py` | マスターの節が、すべて分類表にあるかを確かめる |

Python 3.11 以降が必要（`tomllib` を使う）。

## 新規開発用の配置

```text
python tools/build.py new --agent copilot --out <出力先>
python tools/build.py new --agent claude  --out <出力先>
python tools/build.py new --agent both    --out <出力先>
```

出力先には、リポジトリのルートに置くファイル（`.github/`・`.claude/`・`.editorconfig`・`Directory.Build.props`・`Directory.Packages.props`）ができる。

- 新しいリポジトリでは、出力先の内容をそのままリポジトリのルートにコピーする。
- 既存の `.editorconfig`・`Directory.Build.props`・`Directory.Packages.props` がある場合は、上書きせず、手で統合する。
- `Directory.Packages.props` の Microsoft.VisualStudio.Threading.Analyzers のバージョンを、導入する時点の最新の安定版にする。
- 配置したら、ビルドして、規約に反するコードで警告が出ることを確かめる。Microsoft.VisualStudio.Threading.Analyzers の警告（VSTHRD002 等）は、規約の作成時に確かめられていない。

## 不具合修正用の配置

```text
python tools/build.py bugfix --solution <.sln または .slnx> --agent copilot --out <リポジトリのルート>
```

- ソリューションのプロジェクトごとに、`TargetFramework`・`LangVersion`・`Nullable`・パッケージ（`PackageReference`・`packages.config`）・参照（`<Reference>`）を読み、プロファイルを生成する。内容が同じプロファイルは1つのファイルにまとめる。
- 共有プロジェクト（`.projitems`）とリンクしたファイルには、それをコンパイルするすべてのプロジェクトで使える書き方だけのプロファイルを生成する。
- パスの指定（`applyTo`・`paths`）は、ソリューションのフォルダーを基準にする。ソリューションがリポジトリのルートにない場合は、`--root <リポジトリのルート>` を指定する。
- 既存のプロファイルを作り直す場合は `--clean-profiles` を付ける（出力先にある `csharp-profile-*` を削除してから書く）。

### 設定ファイル（`--config`）

`build.py` が読み取れない値や、既定と違う値を TOML で指定する。

```toml
[language]
# LangVersion が latest・latestMajor・preview の場合に使う C# のバージョン（ビルドに使う Visual Studio・.NET SDK の C#）
latest = "14.0"

[projects.Legacy40]
# TargetFramework に変数を使っている等で読み取れない場合
target_frameworks = "v4.0"
# LangVersion をビルド環境で決めている場合
language_version = "7.3"
# packages.config 等から読み取れないパッケージ
packages = ["Microsoft.Bcl.Async"]
# Nullable 参照型（enable・disable）
nullable = "disable"
```

`LangVersion` を指定していないプロジェクトは、今の Visual Studio・.NET SDK でビルドする前提で、`TargetFramework` の既定の C# とする（.NET Framework は 7.3）。

### 警告とエラー

- ソリューションにあるのにディスクにないプロジェクト（削除・移動したのにソリューションに残っているもの、取得していない外部参照等）は、警告を出して飛ばす。そのプロジェクトのファイルには、プロファイルが生成されない（本体だけが読み込まれる）。
- `.sln` は UTF-8 で読み、読めなければ Shift_JIS として読む。
- リポジトリのルートの外（別のドライブを含む）にあるプロジェクトは、エラーになる。`--root` を確かめる。
- プロファイルのファイル名は、プロジェクト名（40 文字まで）から作る。複数のプロジェクトでコンパイルされる共有のコードは `shared-<最初のプロジェクト名>-and-<残りの数>-more`、内容が同じで1つにまとめたものは、さらに `-and-<まとめた数>-more` を付ける。同じ名前になる場合は `-2`・`-3` を付ける。どの条件のプロファイルかは、ファイルの先頭の「前提」に書かれている。

### 読み取りの制約

- MSBuild を評価せず、XML を読むだけである。条件付きの `PropertyGroup` は、最初に現れた値を使う。
- `Directory.Build.props` は、プロジェクトに最も近いものと、それが `GetPathOfFileAbove` で読み込む親だけを読む。
- 構文に必要な型（`IsExternalInit`・`System.Index`）を自前で定義しているかは、プロジェクトのフォルダーの `.cs` を検索して判定する。

## 読み込まれたかの確認

- **Claude Code:** `/memory` で、`.claude/rules/` のファイルが読み込まれているかを確かめる。プロファイル（`paths:` で限定したもの）は、該当するフォルダーのファイルを読んだ時に読み込まれる。`paths:` の書き方によって読み込まれない不具合が報告されていたため、配置した最初に必ず確かめる。
- **GitHub Copilot:** 該当するフォルダーの `.cs` を編集させ、応答の参照に `csharp.instructions.md` と、そのプロジェクトのプロファイルが含まれるかを確かめる。
- **スキル:** エージェントにスキルの一覧を尋ね、`csharp-linq` 等が含まれるかを確かめる。

## 作り直す時機

次の場合は、`build.py` を実行し直す。

- プロジェクトを追加・削除した、または `TargetFramework`・`LangVersion`・`Nullable`・パッケージ・参照を変えた（不具合修正用）
- マスター・本体・スキル・`features.toml`・設定ファイルを変えた

`--check` を付けると、生成し直した結果と配置済みのファイルを比べ、食い違いがあれば終了コード 1 で終わる。CI やコミット前の確認で実行する。

```text
python tools/build.py bugfix --solution <...> --agent copilot --out <リポジトリのルート> --check
```

## 規約を変えるとき

1. `master/` の該当する節を直す（新規開発用・不具合修正用の両方。目的の違いから生じる相違は残し、節番号を揃える）。
2. 節を追加した場合は、`rule-map.md` に行を追加し、置き場所を決める。`python tools/check_rule_map.py rule-map.md` で漏れがないことを確かめる。
3. 置き場所に応じて反映する。
   - 本体（`core/`）: 手で直す。本体は短く保つ（理由・例は最小限にし、詳細はスキルへ）。
   - スキル: `python tools/make_skills.py` を実行する（`csharp-ef6`・`csharp-linq-to-sql` は手で直す）。
   - プロファイル: `data/features.toml` を直し、`python tools/verify_features.py data/features.toml` で構文の行を確かめる。
   - アナライザー: `config/new/.editorconfig` を直す。
4. `build.py` で配置一式を作り直す。
