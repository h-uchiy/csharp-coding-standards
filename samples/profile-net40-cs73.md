# プロファイル: LegacyA（.NET Framework 4.0・EF4）

このプロファイルは、規約の本体に加えて、このプロジェクトで使う書き方を示す。

## 前提

- `TargetFramework`: v4.0
- C# の言語バージョン: 7.3
- Nullable 参照型: 無効（参照型に `?` を付けない）
- 考慮したパッケージ: Microsoft.Bcl, Microsoft.Bcl.Async

`.csproj` の設定がこの前提と違う場合は、作業を始めずに報告する。

## 追加で使う書き方

**6. Modern C# の書き方**

- 型が文脈から明らかな場合は、`default(T)` ではなく `default`。
- 新しく書く、変更しない構造体は `readonly struct`。
- 呼び出し元のメンバー名を受け取る引数は `[CallerMemberName]`。

**6.5 非同期処理**

- `async`/`await` を使える。新しく書く時間のかかる非同期メソッドは `CancellationToken` を最後の引数で受けて呼び出し先に渡し、名前を `Async` で終える。
- `Task.Run`・`Task.Delay`・`Task.WhenAll` は .NET Framework 4.0 にないため、Microsoft.Bcl.Async の `TaskEx.Run`・`TaskEx.Delay`・`TaskEx.WhenAll` を使う。

## このプロジェクトで使えないもの

- `IReadOnlyList<T>` 等はない。変更させないコレクションは `IEnumerable<T>` か `ReadOnlyCollection<T>` で公開する。

## データアクセス

- Entity Framework（4〜6）のクエリは `csharp-ef6` を読む。
