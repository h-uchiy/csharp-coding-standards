# プロファイル: Monitor（.NET 8・EF Core）

このプロファイルは、規約の本体に加えて、このプロジェクトで使う書き方を示す。

## 前提

- `TargetFramework`: net8.0-windows
- C# の言語バージョン: 12.0
- Nullable 参照型: 有効（新しく書くコードで、null になりうる参照に `?` を付ける）
- 考慮したパッケージ: Microsoft.EntityFrameworkCore.SqlServer

`.csproj` の設定がこの前提と違う場合は、作業を始めずに報告する。

## 追加で使う書き方

**2. 不変性と再代入**

- プライマリコンストラクターを使う場合は、引数に代入しない（`class` の引数は変更可能な変数としてキャプチャされる）。値を保持するなら `private readonly` フィールドに受ける。

**2.5 再代入の代わりの書き方**

- 複数の値は名前付きタプル `(int Count, string Name)` で返し、分解（`var (count, name) = ...;`）で受ける。`Tuple<T1, T2>`・`Item1`、複数の値のための `out` 引数を新たに使わない。
- 1つの値を定数・パターンで分岐して値を決めるときは、値を返すローカル関数ではなく `switch` 式。列挙型の `switch` 式は、すべてのメンバーと、例外をスローする `_` を書く（4.4）。

**3. コレクションを構築するループ**

- 非同期に順次得られるデータは `IAsyncEnumerable<T>`・`await foreach` で扱う。`IAsyncDisposable` は `await using`。
- 要素を列挙するだけの固定のコレクションと、空のコレクションはコレクション式（`[1, 2, 3]`、`[]`）。
- 空の配列は `Array.Empty<T>()`（コレクション式が使える場合は `[]`）。
- `HashSet<T>` は `query.ToHashSet()` で作る。
- 不変のコレクションが必要なら `ImmutableArray<T>` 等（`ToImmutableArray()`）を使ってよい。

**4. 防御的プログラミング**

- 空文字列の検証は `ArgumentException.ThrowIfNullOrEmpty(arg)`。列挙型の `switch` の想定外の値は `UnreachableException` をスローする（`InvalidOperationException` の代わり）。

**4.1 null の扱い**

- null でないことの判定は `is not null`（`!(x is null)` の代わり）。範囲の判定は関係パターン・論理パターン（`code is >= 200 and < 300`）。

**4.2 引数の検証**

- null の検証は `ArgumentNullException.ThrowIfNull(arg)`。
- 空白・範囲の検証は `ArgumentException.ThrowIfNullOrWhiteSpace`、`ArgumentOutOfRangeException.ThrowIfNegative`・`ThrowIfGreaterThan` 等。

**4.3 コレクションのプロパティ**

- 変更させないコレクションは `IReadOnlyList<T>`・`IReadOnlyCollection<T>`・`IReadOnlyDictionary<TKey, TValue>` で公開し、返す。

**6. Modern C# の書き方**

- 型が文脈から明らかな場合は、`default(T)` ではなく `default`。
- 新しく書く、変更しない構造体は `readonly struct`。
- 複数のプロパティの条件は、プロパティパターン（`obj is Customer { IsActive: true } customer`）。
- 外側の変数をキャプチャしないローカル関数に `static` を付ける。
- 末尾からの要素・範囲はインデックスと範囲（`items[^1]`、`text[..3]`）。
- 新しく書く、データを運ぶ型（DTO・値オブジェクト・キーにする型）は `record`。一部を変えたコピーは `with` 式。初期化後に変えないプロパティは `init`。既存のクラスを `record` に変えない。
- フィールド・プロパティの初期化と、型を書いたローカル変数は、ターゲット型の `new()`（`private readonly Dictionary<string, Device> _devices = new();`）。左辺と右辺に同じ型名を書かない。
- 外側の変数をキャプチャしないラムダに `static` を付ける。
- 入れ子のプロパティの条件は、拡張プロパティパターン（`{ Orders.Count: > 0 }`）。
- 小さな値のデータは `readonly record struct`。
- 複数行・エスケープの多い文字列（JSON、SQL、正規表現、パス）は、逐語的文字列ではなく生文字列リテラル（`"""..."""`）。
- 配列・リストの形に依存する判定は、リストパターン（`[var first, .., var last]`）。
- オブジェクト初期化子で必ず設定させるプロパティは `required`。
- 呼び出し元のメンバー名を受け取る引数は `[CallerMemberName]`。
- 目的に合った LINQ のメソッドを使う: `MaxBy`・`MinBy`（最大・最小の要素）、`DistinctBy`（キーで重複除去）、`Chunk`（一定数ごとに分割）、`FirstOrDefault(predicate, defaultValue)`。

**6.5 非同期処理**

- `async`/`await` を使える。新しく書く時間のかかる非同期メソッドは `CancellationToken` を最後の引数で受けて呼び出し先に渡し、名前を `Async` で終える。

**6.6 リソース管理**

- スコープの末尾まで使う `IDisposable` は `using` 宣言（`using var stream = ...;`）。

## データアクセス

- EF Core のクエリは `csharp-efcore` を読む。
