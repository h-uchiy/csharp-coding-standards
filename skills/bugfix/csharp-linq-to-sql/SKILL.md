---
name: csharp-linq-to-sql
description: LINQ to SQL（System.Data.Linq の DataContext・Table）を使うクエリ・保存のコードを、不具合修正で書く・直すときに使う。
---

# LINQ to SQL のクエリ（不具合修正）

`Table<T>`・`IQueryable<T>` に対する LINQ は SQL に翻訳され、データベースで実行される。`IEnumerable<T>` になった後の LINQ は、取得したデータに対してメモリ上で実行される。

**既存のクエリの扱い:** 既存のクエリのマテリアライズの位置、`DataLoadOptions`、`ObjectTrackingEnabled`・`DeferredLoadingEnabled` の設定、`SubmitChanges` の呼び出しの単位は、それが不具合の原因である場合を除き変えない。発行される SQL、読み込まれるデータ、保存される変更が変わるため。修正したコードパスにある同じ種類の問題は報告する。

## 絞り込みと射影

- 絞り込み（`Where`）と射影（`Select`）は `IQueryable<T>` のうちに行い、必要な列だけを `Select` してからマテリアライズする。
- `AsEnumerable()`・マテリアライズの後に `Where`・`Select` を書かない。`IQueryable<T>` を `IEnumerable<T>` 型の変数・引数で受けると、それ以降の LINQ はメモリ上で実行される。

## SQL に翻訳できる式

- クエリの式には、SQL に翻訳できる式だけを書く。翻訳できない式（独自のメソッド等）は、コンパイルでは検出されず、実行時に `NotSupportedException` になる。
- 独自のメソッドや、SQL に翻訳できることを確かめていない .NET のメソッドを、クエリの式の中に書かない。必要な列を取得してマテリアライズした後に、メモリ上で変換する。
- 既存のコードで使っていない演算子・API を新しく使う場合は、LINQ to SQL で使えることを公式のドキュメントで確かめてから使う。確かめられない場合は使わない。新しく書いたクエリは、実際に実行して確かめる（できない場合は、確かめていないことを報告する）。
- 動的に列を選ぶ場合は、リフレクション（`GetProperty`・`GetValue`）を使わず、`Expression` で式を組み立てる。

## 関連するデータの読み込み

- 関連するデータ（`EntitySet<T>`・`EntityRef<T>`）は、既定で遅延して読み込まれる。マテリアライズした後のループの中で参照すると、要素ごとに SQL が発行される（N+1）。新しく書くコードでは、射影で必要な列を1回のクエリで取得する。
- `DataLoadOptions.LoadWith` は、`DataContext` で最初のクエリを実行する前に設定する（クエリの実行後に設定すると例外になる）。既存の `DataContext` の `LoadOptions` を変えない（同じ `DataContext` を使う他のクエリの読み込みが変わる）。
- `DataContext` を破棄した後に、読み込まれていない関連するデータを参照しない。

## メモリ上のコレクションとの組み合わせ

- メモリ上のコレクションと `Table<T>` を `join` しない。含まれるかどうかで絞り込む場合は `Contains` を使う（SQL の `IN` に翻訳される）。
- `Contains` の要素は1つずつ SQL のパラメーターになる。SQL Server のパラメーターの上限（2100 個）を超えると例外になるため、要素が多くなりうる場合は、一定数（例: 1000 個）ごとに分けて取得する。

```csharp
// Contains の要素は1つずつ SQL のパラメーターになり、SQL Server の上限（2100 個）を超えると
// 例外になるため、1000 個ごとに分けて取得する。
const int ChunkSize = 1000;
var deviceIdChunks = Enumerable.Range(0, (deviceIds.Length + ChunkSize - 1) / ChunkSize)
    .Select(index => deviceIds.Skip(index * ChunkSize).Take(ChunkSize).ToArray());
var readings = deviceIdChunks
    .SelectMany(chunk => context.Readings
        .Where(reading => chunk.Contains(reading.DeviceId))
        .Select(reading => new ReadingRow { DeviceId = reading.DeviceId, Value = reading.Value }))
    .ToArray();
```

## 変更の追跡と保存

- 新しく書く、読み取りだけの処理で新しい `DataContext` を作る場合は、`ObjectTrackingEnabled = false` にしてよい（最初のクエリの前に設定する。`SubmitChanges` と遅延読み込みはできなくなる）。既存の `DataContext` の設定は変えない。
- `DataContext` はスレッドセーフではない。複数のスレッドから同じ `DataContext` を使わない。
- `DataContext` の生成と破棄の単位、トランザクションの範囲は、既存のコードに合わせる。

## 生の SQL

- 生の SQL を新たに書く場合は、値を文字列の連結・補間で埋め込まず、`ExecuteQuery`・`ExecuteCommand` の `{0}` のプレースホルダーで渡す（パラメーターになり、SQL インジェクションを防ぐ）。

```csharp
// NG
var orders = context.ExecuteQuery<OrderRow>($"SELECT * FROM Orders WHERE Code = '{code}'").ToArray();

// OK（{0} はパラメーターになる）
var orders = context.ExecuteQuery<OrderRow>("SELECT * FROM Orders WHERE Code = {0}", code).ToArray();
```
