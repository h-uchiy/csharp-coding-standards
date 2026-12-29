---
name: csharp-review
description: C# のコードを書き終えて出力する前に、規約に従っているかを確認するときに使う。レビューを頼まれたときにも使う。
---

# 出力前の確認（新規開発）

生成・変更したコードについて、次を1項目ずつ確認する。違反があれば直してから出力する。Cognitive Complexity は、書いたメソッドごとに `csharp-complexity` の数え方で数える。

## 9. 出力前の自己チェック

### 9.1 コードの正当性の確認の方法

- コンパイルエラーと警告（アナライザーを含む）は、IDE の診断を取得できるツール（IDE が提供する MCP のツール等）があれば、それで確認する。コードを修正するたびにビルドを実行しない（ビルドは時間がかかり、IDE の診断で同じことを確認できるため）。
- 診断は、変更したファイルについて取得する。取得した診断が変更を反映していないと考えられる場合（直したはずのエラーが残っている等）は、もう一度取得する。
- ビルドを実行するのは、次の場合だけとする。
  - 作業の最後（1回だけ）。IDE の診断はファイルごとのため、変更がほかのファイル・プロジェクトに与える影響（参照している側のコンパイルエラー等）を、ここで確かめる
  - IDE の診断を取得できるツールがない、または使えない
  - プロジェクトの設定（`.csproj`・`Directory.Build.props` 等）やパッケージの参照を変えた（IDE の診断に反映されないことがあるため）
  - テストを実行する
  - 人間に指示された

### 9.2 確認の項目

コードを出力する前に、生成・変更したコードについて次を確認する。

**コメント（8 章）: 漏れやすいため、最初に確認する**
- [ ] 生成・変更した型・メンバーを1つずつ挙げ、そのすべての直前に XML ドキュメントコメント（`///`）があることを確認したか（private メンバーを含む）
- [ ] 引数・戻り値・明示的にスローする例外に、`<param>`・`<returns>`・`<exception>` があるか（private メソッドの `<param>` は省略可）
- [ ] 名前を言い換えただけの説明になっていないか
- [ ] 仕様を変えたメンバーの XML ドキュメントコメントを更新したか
- [ ] 8.2.1 に当たる処理（回避策、順序の制約、定数の根拠、本規約の例外の使用）に、理由のコメントを書いたか
- [ ] メソッドの本体に、What / How を説明するコメント、コメントアウトしたコード、変更履歴、`Why:` 等の接頭辞を書いていないか

**前提とプロジェクトの構成（1 章）**
- [ ] .NET 10・最新の C# で使える API・構文を使い、古いバージョン向けの書き方をしていないか
- [ ] 自動生成コードを手で編集していないか
- [ ] ソリューションファイルは `.slnx` か。プロジェクトは SDK スタイルか。共通の設定を `.csproj` に重複して書いていないか
- [ ] パッケージのバージョンを `Directory.Packages.props` に書き、`.csproj` の `PackageReference` に `Version` を書いていないか
- [ ] 指示なしに NuGet パッケージを追加していないか

**不変性と再代入（2 章）**
- [ ] 宣言以外の `=`、および `+=`・`-=`・`??=`・`++`・`--` が、2.4 の例外のいずれかに該当するか
- [ ] 宣言だけして後から代入する変数がないか
- [ ] 条件演算子を入れ子にしていないか（チェーンは `:` の後に続ける形だけ。入れ子になる場合は値を返すローカル関数・メソッドにする）
- [ ] 値を上限・下限で切り詰める処理を、`if` 文や条件演算子で比較せず、`Math.Min`・`Math.Max` で書いたか（2.5）
- [ ] 引数・プライマリコンストラクター引数に代入していないか
- [ ] ラムダ式・ローカル関数でキャプチャした変数に代入していないか
- [ ] LINQ のラムダ式の中で、外部の変数や状態を変更していないか

**コレクションの構築（3 章）**
- [ ] コレクションに要素を詰め込むループ（`await foreach` を含む）を書いていないか（3.4 の対象外を除く）
- [ ] 順番に実行する必要がある非同期処理を、並行に実行していないか

**防御的プログラミング（4 章）**
- [ ] null を受け取る・返す・引き渡すコードを書いていないか（4.1.5 の場合を除く）。null の代わりに空文字列・空のコレクション・null-object を使っているか
- [ ] 文字列の型を `string?` にしていないか（4.1.5 の場合を除く）
- [ ] 境界（4.1.4）以外で null チェックを書いていないか。境界では null をただちに正規化しているか
- [ ] `!`（null 免除演算子）を理由なく使っていないか
- [ ] null が不正な値である場所で、`?.` や `??` を使って処理を続けていないか
- [ ] `private` 以外のメソッド・コンストラクターで、引数の値を検証しているか
- [ ] コレクションを公開するプロパティに、4.3.1 の理由なく setter（`private set` を含む）を作っていないか。作った場合は `<remarks>` に理由を書いたか
- [ ] 列挙型の `switch` で、すべてのメンバーを明示し、`_` / `default` で例外をスローしているか

**エラー処理とロギング（5 章）**
- [ ] 例外を黙って握りつぶしていないか（空の `catch`、既定値を返すだけの `catch`、観測されない `Task`）。ロガー自身の例外を除き、ログに出力するデータの組み立てで出た例外もロガーに出力しているか（5.1.4）。捕捉した例外は、回復・再スロー・ユーザーへの提示のいずれかで扱い、ログに記録しているか
- [ ] `catch (Exception)` を、最上位のハンドラー・境界でのラップ・ロギングに関わる例外（5.1.4）以外で使っていないか。再スローは `throw;` か、元の例外を内部例外にしたラップか
- [ ] ユーザーに、何が起きたか・原因・対処がわかるメッセージを提示しているか。例外のメッセージやスタックトレースをそのまま表示していないか
- [ ] `ILogger<T>` をコンストラクターで受け取ってログを出力しているか。`Console.WriteLine`・`Debug.WriteLine` をログの代わりに使っていないか
- [ ] ログのメッセージは、補間文字列ではなくメッセージテンプレートで書き、例外は第1引数に渡しているか
- [ ] 5.6.1 の詳細トレースログ（入口・出口、分岐の判断、外部との入出力、状態の変化、例外の扱い）を、Trace / Debug レベルで出力しているか
- [ ] パスワード・個人情報などをログに出力していないか

**Modern C#（6 章）**
- [ ] 6.7 の古い書き方を使っていないか
- [ ] 宣言の左辺と右辺に、同じ型名を書いていないか（6.2）
- [ ] 値を持ち越すためだけのタプル・匿名型をメソッドチェーンで作っていないか（6.4.1 に当たる場合はクエリ形式で書く）
- [ ] LINQ のチェーンの途中でマテリアライズしていないか。追加・削除しないマテリアライズに、`ToList()` ではなく `ToArray()` を使っているか（6.4.2）
- [ ] ループの中で、別のコレクションをキーで線形探索（`Where`・`FirstOrDefault`・`Any`・`List<T>.Contains`）していないか（6.4.3）
- [ ] 独自の型をハッシュ・並べ替えのキーに使う場合に、比較（`IEqualityComparer<T>`・`IComparer<T>` 等）を定義しているか（6.4.3）
- [ ] EF Core で、`Where`・`Select` を `IQueryable<T>` のうちに行っているか。不要な `Include`、メモリ上のコレクションとの `join`、SQL に翻訳できない条件、リフレクションによる列の選択を書いていないか（6.4.4）
- [ ] `yield return` のイテレーターで、引数の検証をイテレーターの外側で行っているか（6.4.5）
- [ ] `.Result`・`.Wait()`・イベントハンドラー以外の `async void` がないか
- [ ] UI 層で `ConfigureAwait(false)` を付けていないか
- [ ] 生成した `IDisposable`・`IAsyncDisposable` を、`using`・`await using`・クラスの `Dispose` で解放しているか

**コードの構造（7 章）**
- [ ] 7.1.1 の数え方で、生成・変更したメソッドの Cognitive Complexity が 15 以下か
- [ ] 数値を下げるためだけの、意味のないメソッド分割をしていないか
- [ ] `#region` / `#endregion`、またはその代わりの区切りコメント・意味のない `partial class` を書いていないか
- [ ] `bool` の名前と条件式が肯定形か。`else` のある分岐・条件演算子の条件を否定していないか。二重否定、`bool` と `true`・`false` の比較を書いていないか（7.3）

## 8.3 完全な例

本規約に従ってすべてのコメントを書いた例を示す。型・定数・フィールド・コンストラクター・プロパティ・メソッドのすべてに XML ドキュメントコメントがあり、理由が必要な処理には `//` のコメントがある。ロギングも 5 章に従っている。

```csharp
namespace Factory.Monitoring;

/// <summary>
/// 装置から取得した温度の測定値を監視し、しきい値を超えた測定値を警告として通知する。
/// </summary>
/// <remarks>
/// スレッドセーフではない。UI スレッドから呼び出すこと。
/// </remarks>
public sealed class TemperatureMonitor
{
    /// <summary>警告とみなす温度の既定値（℃）。</summary>
    public const double DefaultThreshold = 80.0;

    /// <summary>警告の通知先。</summary>
    private readonly IAlertNotifier _notifier;

    /// <summary>ログの出力先。</summary>
    private readonly ILogger<TemperatureMonitor> _logger;

    /// <summary>
    /// <see cref="TemperatureMonitor"/> クラスの新しいインスタンスを初期化する。
    /// </summary>
    /// <param name="notifier">
    /// 警告の通知先。通知が不要な場合は <see cref="NullAlertNotifier.Instance"/> を渡す。
    /// </param>
    /// <param name="logger">ログの出力先。</param>
    /// <param name="threshold">警告とみなす温度（℃）。この値を超えた測定値を警告とする。</param>
    public TemperatureMonitor(
        IAlertNotifier notifier,
        ILogger<TemperatureMonitor> logger,
        double threshold = DefaultThreshold)
    {
        _notifier = notifier;
        _logger = logger;
        Threshold = threshold;
    }

    /// <summary>警告とみなす温度。</summary>
    /// <value>摂氏（℃）。この値を超えた測定値を警告とする。</value>
    public double Threshold { get; }

    /// <summary>
    /// 測定値のうち、しきい値を超えたものを警告として通知する。
    /// </summary>
    /// <param name="readings">装置から取得した測定値。空の場合は何も通知しない。</param>
    /// <returns>通知した測定値の件数。</returns>
    public int NotifyOverheated(IReadOnlyCollection<Reading> readings)
    {
        _logger.LogTrace("警告の判定を開始する。測定値: {Count} 件、しきい値: {Threshold}℃", readings.Count, Threshold);

        // 装置は起動直後の数秒間、センサー未接続を示す値（-273.15）を返す（装置仕様書 4.2 節）。
        // これを除外しないと起動のたびに誤った警告が出るため、IsValid で有効な測定値だけを対象にする。
        var overheated = readings
            .Where(reading => reading.IsValid && reading.Celsius > Threshold)
            .ToArray();

        foreach (var reading in overheated)
        {
            _logger.LogDebug(
                "しきい値を超えた測定値を通知する。装置: {DeviceName}、温度: {Celsius}℃、測定時刻: {MeasuredAt}",
                reading.DeviceName, reading.Celsius, reading.MeasuredAt);
            _notifier.Notify(CreateMessage(reading));
        }

        _logger.LogTrace("警告の判定を終了する。通知: {NotifiedCount} 件", overheated.Length);
        return overheated.Length;
    }

    /// <summary>測定値から警告メッセージを作る。</summary>
    /// <returns>装置名・温度・測定時刻を含むメッセージ。</returns>
    private static string CreateMessage(Reading reading) =>
        $"{reading.DeviceName}: {reading.Celsius:F1}℃ ({reading.MeasuredAt:HH:mm:ss})";
}
```
