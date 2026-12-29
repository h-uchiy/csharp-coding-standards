---
name: csharp-ef6
description: Entity Framework 4〜6（ObjectContext・DbContext、System.Data.Entity、NuGet の EntityFramework）を使うクエリ・保存のコードを、不具合修正で書く・直すときに使う。
---

# Entity Framework 4〜6 のクエリ（不具合修正）

`IQueryable<T>` に対する LINQ は SQL に翻訳され、データベースで実行される。`IEnumerable<T>` になった後の LINQ は、取得したデータに対してメモリ上で実行される。

**既存のクエリの扱い:** 既存のクエリのマテリアライズの位置、`Include`、変更の追跡の設定、遅延読み込みの設定、`SaveChanges` の呼び出しの単位は、それが不具合の原因である場合を除き変えない。発行される SQL、読み込まれるデータ、保存される変更が変わるため。修正したコードパスにある同じ種類の問題は報告する。

## 使う API を確かめる

Entity Framework は、バージョン（EF 4.0 の `ObjectContext`、EF 4.1 以降の `DbContext`、EF 6）によって、使える LINQ の演算子と API（`Include` の書き方、追跡しない読み取り、日付の関数、非同期のメソッド、生の SQL のメソッド等）が違う。

- 新しく書くコードは、同じクラス・プロジェクトの既存のコードと同じ API（`ObjectContext` か `DbContext` か）を使う。
- 既存のコードで使っていない演算子・API を新しく使う場合は、プロジェクトが参照している EF のバージョンで使える（SQL に翻訳できる）ことを、公式のドキュメントで確かめてから使う。確かめられない場合は使わず、既存のコードで使っている書き方で書く。
- 翻訳できない式は、コンパイルでは検出されず、実行時に例外になる。新しく書いたクエリは、実際に実行して確かめる（できない場合は、確かめていないことを報告する）。

## 絞り込みと射影

- 絞り込み（`Where`）と射影（`Select`）は `IQueryable<T>` のうちに行い、必要な列だけを `Select` してからマテリアライズする。
- `AsEnumerable()`・マテリアライズの後に `Where`・`Select` を書かない。`IQueryable<T>` を `IEnumerable<T>` 型の変数・引数で受けると、それ以降の LINQ はメモリ上で実行される。
- **射影の型:** LINQ to Entities の `Select` では、引数のないコンストラクターとオブジェクト初期化子だけを使える。引数のあるコンストラクター（`new OrderSummary(o.Id, o.Total)`）は実行時に例外になる。また、マップしたエンティティの型には射影できない。射影には、DTO（引数のないコンストラクターと設定できるプロパティ）か匿名型を使う。

```csharp
// NG（引数のあるコンストラクター: 実行時に NotSupportedException）
var summaries = context.Orders
    .Where(order => order.CustomerId == customerId)
    .Select(order => new OrderSummary(order.Id, order.Total))
    .ToArray();

// OK（オブジェクト初期化子）
var summaries = context.Orders
    .Where(order => order.CustomerId == customerId)
    .Select(order => new OrderSummary { Id = order.Id, Total = order.Total })
    .ToArray();
```

- 独自のメソッドや、SQL に翻訳できることを確かめていない .NET のメソッドを、クエリの式の中に書かない。必要な列を取得してマテリアライズした後に、メモリ上で変換する。
- 動的に列を選ぶ場合は、リフレクション（`GetProperty`・`GetValue`）を使わず、`Expression` で式を組み立てる。

## 関連するデータの読み込み

- `Include` は、マテリアライズした後のコードでナビゲーションプロパティを参照する場合に限り書く。`Where`・`Select` の中でナビゲーションプロパティを参照するだけなら不要。先に `Select` で必要な形に射影できないかを検討する。
- 遅延読み込みが有効な場合、マテリアライズした後のループの中でナビゲーションプロパティを参照すると、要素ごとに SQL が発行される（N+1）。新しく書くコードでは、射影か `Include` で、必要なデータを1回のクエリで取得する。
- コンテキストを破棄した後に、読み込まれていないナビゲーションプロパティを参照しない。

## メモリ上のコレクションとの組み合わせ

- メモリ上のコレクションと `DbSet<T>`・`ObjectSet<T>` を `join` しない。含まれるかどうかで絞り込む場合は `Contains` を使う（SQL の `IN` に翻訳される）。

## 変更の追跡と保存

- 既存のクエリの追跡の設定は変えない（追跡をやめると、取得したエンティティの変更が保存されなくなる）。
- コンテキストはスレッドセーフではない。同じコンテキストで、複数の操作を同時に実行しない。
- コンテキストの生成と破棄の単位、トランザクションの範囲は、既存のコードに合わせる。

## 生の SQL

- 生の SQL を新たに書く場合は、値を文字列の連結・補間で埋め込まず、パラメーターで渡す（SQL インジェクションを防ぐため）。パラメーターの渡し方は、既存のコードと公式のドキュメントで確かめる。
