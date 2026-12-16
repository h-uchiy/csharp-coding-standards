---
name: csharp-efcore
description: EF Core（Microsoft.EntityFrameworkCore）の DbContext・DbSet・IQueryable を使うクエリを書く・直すときに使う。
---

# EF Core のクエリ

絞り込み・射影を `IQueryable<T>` のうちに行い、必要な列だけを SQL で取得する。不具合修正では、既存のクエリのマテリアライズの位置・`Include` を、不具合の原因である場合を除き変えない（発行される SQL や読み込みが変わるため）。

## 6.4.4 EF Core のクエリ

`IQueryable<T>` に対する LINQ は SQL に翻訳され、データベースで実行される。`IEnumerable<T>` になった後の LINQ は、取得したデータに対してメモリ上で実行される。

- 絞り込み（`Where`）と射影（`Select`）は、`IQueryable<T>` のうちに行い、必要な列だけを `Select` してからマテリアライズする（`Select` の前にマテリアライズすると、すべての列を取得するため）。
- `AsEnumerable()`・`AsAsyncEnumerable()`・マテリアライズの後に、`Where`・`Select` を書かない。`IQueryable<T>` を `IEnumerable<T>` 型の変数・引数で受けた場合も、それ以降の LINQ はメモリ上で実行される。
- `Include` は、マテリアライズした後のコードでナビゲーションプロパティを参照する場合に限り書く。`Where`・`Select` の中でナビゲーションプロパティを参照するだけなら、EF Core が必要な結合を生成するため不要である。`Include` が必要になった場合は、先に `Select` で必要な形に射影できないかを検討する。
- メモリ上のコレクションと `DbSet<T>` を `join` しない。メモリ上のコレクションに含まれるかどうかで絞り込む場合は、`Contains` を使う（SQL の `IN` 句に翻訳される）。
- `Where`・`OrderBy` 等の条件には、SQL に翻訳できる式だけを書く（翻訳できない式は、実行時に例外になる）。翻訳できない変換（`Enum.Parse`、独自のメソッド等）は、最後の `Select` の中で行う（最後の射影は、取得した行に対してメモリ上で評価されるため）。
- 列やテーブルを動的に選ぶ場合は、リフレクション（`GetProperty`・`GetValue`）を使わない（SQL に翻訳できず、すべての列を取得してメモリ上で評価されるため）。列は `Expression` で式を組み立て、テーブルは `DbContext.Set<TEntity>()` で選ぶ。

```csharp
// NG（Select の前にマテリアライズするため、両テーブルのすべての列を取得する）
var summaries = (await context.DataValues
        .Include(value => value.Metadata)
        .Where(value => value.Metadata.Code == metadataCode)
        .ToListAsync(cancellationToken))
    .Select(value => new ValueSummary(value.Metadata.DataType, value.Value))
    .ToArray();

// OK（必要な2列だけを取得する。Include は不要）
var summaries = await context.DataValues
    .Where(value => value.Metadata.Code == metadataCode)
    .Select(value => new ValueSummary(value.Metadata.DataType, value.Value))
    .ToArrayAsync(cancellationToken);
```

## 取得

- `IQueryable<T>` は EF Core の `ToArrayAsync`・`ToListAsync` 等で取得する。
