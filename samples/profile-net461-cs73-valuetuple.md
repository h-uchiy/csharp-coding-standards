# プロファイル: Orders（.NET Framework 4.6.1・ValueTuple・LINQ to SQL）

このプロファイルは、規約の本体に加えて、このプロジェクトで使う書き方を示す。

## 前提

- `TargetFramework`: net461
- C# の言語バージョン: 7.3
- Nullable 参照型: 無効（参照型に `?` を付けない）
- 考慮したパッケージ: System.ValueTuple

`.csproj` の設定がこの前提と違う場合は、作業を始めずに報告する。

## 追加で使う書き方

**2.5 再代入の代わりの書き方**

- 複数の値は名前付きタプル `(int Count, string Name)` で返し、分解（`var (count, name) = ...;`）で受ける。`Tuple<T1, T2>`・`Item1`、複数の値のための `out` 引数を新たに使わない。

**3. コレクションを構築するループ**

- 空の配列は `Array.Empty<T>()`（コレクション式が使える場合は `[]`）。

**4.3 コレクションのプロパティ**

- 変更させないコレクションは `IReadOnlyList<T>`・`IReadOnlyCollection<T>`・`IReadOnlyDictionary<TKey, TValue>` で公開し、返す。

**6. Modern C# の書き方**

- 型が文脈から明らかな場合は、`default(T)` ではなく `default`。
- 新しく書く、変更しない構造体は `readonly struct`。
- 呼び出し元のメンバー名を受け取る引数は `[CallerMemberName]`。

**6.5 非同期処理**

- `async`/`await` を使える。新しく書く時間のかかる非同期メソッドは `CancellationToken` を最後の引数で受けて呼び出し先に渡し、名前を `Async` で終える。

## データアクセス

- LINQ to SQL のクエリは `csharp-linq-to-sql` を読む。
