# C# コーディング規約

GitHub Copilot と Claude Code に読ませる C# コーディング規約と、それをリポジトリに配置するためのツール。

規約は2種類ある。1つのリポジトリには、どちらか片方だけを配置する。

| 規約 | 対象 |
| ---- | ---- |
| 新規開発用 | .NET 10 以降・最新の C# で新しく作るコード |
| 不具合修正用 | 既存のコードの不具合修正（.NET Framework 4.0 以降、C# 7.0 以降。プロジェクトごとに、使える構文・API を示す「プロファイル」を生成する） |

## 構成

エージェントが常に読み込むのは短い本体だけにし、詳細は必要な時だけ読み込むスキルに分けている。規約の正本は `master/` の詳細版である。

| パス | 内容 |
| ---- | ---- |
| `master/` | 規約の詳細版（正本） |
| `rule-map.md` | 分類表（マスターの節ごとの置き場所） |
| `core/` | 常に読み込む本体 |
| `skills/` | 必要な時だけ読み込むスキル |
| `data/features.toml` | 不具合修正用のプロファイルの元データ |
| `config/new/` | 新規開発用の `.editorconfig`・`Directory.Build.props`・`Directory.Packages.props` |
| `tools/` | 配置一式の生成（`build.py`）と、保守用のスクリプト |
| `samples/` | プロファイルの見本 |
| `docs/deploy.md` | 配置と保守の手順 |
| `docs/context.md` | 改訂作業の経緯・決定事項・未決事項 |

## 使い方

Python 3.11 以降が必要。

```text
# 新規開発用
python tools/build.py new --agent both --out <出力先>

# 不具合修正用（ソリューションを読み、プロジェクトごとのプロファイルを生成する）
python tools/build.py bugfix --solution <.sln または .slnx> --agent both --out <リポジトリのルート>
```

詳しくは [docs/deploy.md](docs/deploy.md) を参照。
