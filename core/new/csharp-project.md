# C# のプロジェクトの構成（新規開発用）

`.slnx`・`.csproj`・`.props`・`.targets` を作る・変更するときの規則。

## ソリューションとプロジェクト

- ソリューションは `.slnx` で作る。`.sln` を作らない。
- `.csproj` は SDK スタイル（`<Project Sdk="Microsoft.NET.Sdk">`）。WPF は `TargetFramework` を `net10.0-windows`、`<UseWPF>true</UseWPF>`。
- `LangVersion` を指定しない（既定の最新を使う）。`preview` にしない。
- `<Compile Include>` でファイルを列挙しない（除外だけ `<Compile Remove>`）。`AssemblyInfo.cs` を作らない（属性は `Directory.Build.props` の `Version`・`Company` 等で設定する）。
- NuGet パッケージを、指示なしに追加しない。必要なら理由とともに提案する。

## `Directory.Build.props`

- 共通の設定はルートの `Directory.Build.props` に書く。`.csproj` には固有の設定（`TargetFramework`、`OutputType`、`UseWPF`、既定と異なる `RootNamespace`・`AssemblyName`、参照）だけを書く。
- `Directory.Build.props` と同じ値を `.csproj` に書かない。上書きする場合は、理由を `<!-- -->` で書く。
- 少なくとも次を設定する。

```xml
<Project>
  <PropertyGroup>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <GenerateDocumentationFile>true</GenerateDocumentationFile>
    <!-- null 安全の警告と、XML ドキュメントコメントの欠落（CS1591）をエラーにする -->
    <WarningsAsErrors>$(WarningsAsErrors);nullable;CS1591</WarningsAsErrors>
    <AnalysisLevel>latest-recommended</AnalysisLevel>
    <!-- .editorconfig のコードスタイルの規則（IDExxxx）を、ビルドでも検出する -->
    <EnforceCodeStyleInBuild>true</EnforceCodeStyleInBuild>
  </PropertyGroup>
</Project>
```

- サブフォルダーに `Directory.Build.props` を置く場合は、親を明示的にインポートする（MSBuild は最も近い1つしか読み込まない）。

```xml
<Import Project="$([MSBuild]::GetPathOfFileAbove('Directory.Build.props', '$(MSBuildThisFileDirectory)../'))" />
```

- プロジェクトで設定した値を参照する処理は、`Directory.Build.targets` に書く（`.props` はプロジェクトより前、`.targets` は後に読み込まれる）。

## `Directory.Packages.props`（中央パッケージ管理）

- パッケージのバージョンは `Directory.Packages.props` の `PackageVersion` に書き、`.csproj` の `PackageReference` には `Version` を書かない。
- すべてのプロジェクトで使うアナライザーは `GlobalPackageReference` にする。
- `VersionOverride` を使わない。やむを得ず使う場合は、理由を `<!-- -->` で書く。

```xml
<Project>
  <PropertyGroup>
    <ManagePackageVersionsCentrally>true</ManagePackageVersionsCentrally>
  </PropertyGroup>
  <ItemGroup>
    <GlobalPackageReference Include="Microsoft.VisualStudio.Threading.Analyzers" Version="(導入時の最新の安定版)" />
  </ItemGroup>
  <ItemGroup>
    <PackageVersion Include="CommunityToolkit.Mvvm" Version="(導入時の最新の安定版)" />
  </ItemGroup>
</Project>
```

## アナライザー

- 規約のうち機械的に検出できる規則は、リポジトリのルートの `.editorconfig` で重大度を `warning` にしている。`.editorconfig` の規則の重大度を下げない。新しく規則を無効にする場合は、理由をコメントで書く。
- 規約で認めた例外（`catch (Exception)` 等）で警告を抑制する場合は、その箇所だけ `#pragma warning disable` / `restore` で囲み、理由をコメントで書く。プロジェクト全体で `NoWarn` にしない。
