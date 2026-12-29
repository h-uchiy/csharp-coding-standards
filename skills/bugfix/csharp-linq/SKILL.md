---
name: csharp-linq
description: C# の LINQ を書くとき（クエリ形式とメソッドチェーンの選択、ToArray・ToList の位置、ループの中の探索を ToLookup・ToDictionary・join にする、独自の型をキーにする、LINQ と同じ形の拡張メソッドを書く）に使う。
---

# LINQ の書き方

規約の本体の 6.4.1〜6.4.3 の詳細と例、6.4.5 の独自のクエリメソッドの書き方。新しく書くコードに適用する。使える構文・API は、プロジェクトのプロファイルに従う。

## 3.2 ループの形ごとの書き方

| ループの形 | 書き方 | 必要なバージョン |
| ---------- | ------ | ---------------- |
| 条件を満たす要素だけ `Add` する | `Where` | すべて |
| 変換して `Add` する | `Select` | すべて |
| 入れ子のループで `Add` する | 複数の `from`、または `SelectMany`（記法の選択は 6.4.1） | すべて |
| 添字を使う | `Select((item, index) => ...)`、`Index()` | `Index()` は .NET 9 以降 |
| 重複を確認して `Add` する | `Distinct`、`DistinctBy` | `DistinctBy` は .NET 6 以降。それ以前は `GroupBy(...).Select(g => g.First())` |
| 条件を満たす間だけ `Add` する | `TakeWhile` | すべて |
| 2つのコレクションに振り分ける | `ToLookup(x => 条件)`、または条件ごとのクエリ | すべて |
| 要素ごとに `try` / `catch` する | 結果を返すローカル関数を `Select` に渡す | すべて |
| LINQ で列挙できない元データ（ストリームの読み取り、連結構造の走査等） | 列挙する部分を `yield return` のイテレーターメソッドに切り出し、その結果を LINQ に渡す | すべて |

```csharp
// NG
var result = new Dictionary<string, List<Order>>();
foreach (var customer in customers)
{
    foreach (var order in customer.Orders)
    {
        if (!order.IsCancelled)
        {
            if (!result.ContainsKey(customer.Id)) result[customer.Id] = new List<Order>();
            result[customer.Id].Add(order);
        }
    }
}

// OK（入れ子をたどるため、クエリ形式で書く。6.4.1）
var result = (
    from customer in customers
    from order in customer.Orders
    where !order.IsCancelled
    group order by customer.Id)
    .ToDictionary(group => group.Key, group => group.ToList());
```

## 6.4.1 LINQ の記法の選択

メソッドチェーンで書くと、**値を後の処理へ持ち越すためだけのタプル・匿名型**が必要になる場合は、クエリ形式で書く（クエリ形式は、すべての言語バージョンで使える）。具体的には、次のいずれかに当たる場合である。

- 複数のシーケンスを入れ子にたどる（`SelectMany` に結果セレクターが必要になる）→ 複数の `from`
- 途中で計算した値を、後の条件・並べ替え・射影で使う → `let`
- シーケンスを結合する（`Join` に4つの引数が必要になる）→ `join`
- グループ化した結果を、さらに条件・並べ替え・射影で使う → `group ... into`

それ以外はメソッドチェーンで書く。特に次の場合はメソッドチェーンにする。

- `Where`・`Select` だけの短い処理
- クエリ式のキーワードがない演算子（`Any`・`Distinct`・`Take`・`MaxBy`・`Chunk` 等）が中心の処理
- 非同期のラムダを使う処理（クエリ式の中では `await` を書けない）

クエリ形式の後に続けてよいメソッドは、結果を確定させる1つだけ（`ToList`・`ToDictionary`・`Count` 等）とする。それ以上の演算子が必要なら、全体をメソッドチェーンで書く。

```csharp
// NG（合計金額を持ち越すためだけにタプルを作っている）
var summaries = orders
    .Select(order => (Order: order, Total: order.Lines.Sum(line => line.Quantity * line.UnitPrice)))
    .Where(x => x.Total > 10_000m)
    .OrderByDescending(x => x.Total)
    .Select(x => new OrderSummary(x.Order.Id, x.Total));

// OK
var summaries =
    from order in orders
    let total = order.Lines.Sum(line => line.Quantity * line.UnitPrice)
    where total > 10_000m
    orderby total descending
    select new OrderSummary(order.Id, total);
```

## 6.4.2 遅延実行とマテリアライズ

6.4.2〜6.4.5 は、新しく書くコードに適用する。既存のコードのマテリアライズの位置、ループの中の探索、`Include` は、それが修正する不具合の原因である場合を除き、書き換えない（マテリアライズの位置や `Include` を変えると、発行される SQL や、ナビゲーションプロパティが読み込まれるかどうかが変わり、動作が変わるため）。修正したコードパスにある同じ種類の問題は、報告する（1.7）。

LINQ の多くのメソッド（`Where`・`Select`・`OrderBy` 等）は、要素の取り出し方を表すクエリを返すだけで、列挙されるまで実行されない（遅延実行）。クエリを `ToArray()`・`ToList()` 等で実際のコレクションにすることを、本規約ではマテリアライズと呼ぶ。

- LINQ のチェーンの途中でマテリアライズしない（後段の処理が1回の列挙・1本の SQL に合成されなくなり、不要な要素・列まで取得するため）。
- マテリアライズするのは、次の場合に限る。
  - 結果をメソッドの戻り値として返す、またはフィールド・プロパティに保持する（戻り値・プロパティの型は、既存のコードに合わせる）
  - 同じ結果を複数回列挙する（遅延実行のクエリは、列挙するたびに実行し直されるため）
  - 列挙中に、元のコレクションを変更する（後述）
- マテリアライズには、原則として `ToArray()` を使う。マテリアライズした後に要素を追加・削除する場合と、既存のメンバーの型が `List<T>` である場合に限り、`ToList()` を使う（`List<T>` は要素の追加に備えて余分な容量を確保するため）。
- 列挙中に、元のコレクションの要素を追加・削除する処理を新たに書かない。削除は `RemoveAll` 等、列挙とは別の操作で行う。やむを得ず列挙中に変更する場合は、`foreach (var item in items.ToArray())` のように、列挙の対象をマテリアライズする。
- 列挙中に要素のプロパティを変更するだけなら、`InvalidOperationException` にはならない（例外になるのは、コレクション自体の変更だけである）。これを避けるためのマテリアライズをしない。

## 6.4.3 探索の計算量

`Where`・`Any`・`FirstOrDefault`・`Single`、および `List<T>`・配列の `Contains` は、要素を先頭から順に調べる線形探索（O(N)）である。これをループの中で呼ぶと、全体の計算量が O(M×N) になり、両方のデータ量が10倍になると処理時間が100倍になる。開発環境の少ないデータでは問題にならず、本番のデータ量で表面化する。

- ループ（`foreach` のほか、`Select` 等に渡すラムダ式を含む）の中で、別のコレクションをキーで線形探索しない。ループの外で探索用のコレクションを1回だけ作り、ループの中ではそれを引く。

| ループの中の処理 | 書き方 | 必要なバージョン |
| ---------------- | ------ | ---------------- |
| `list.FirstOrDefault(x => x.Key == key)`（0〜1件を探す） | `join`、見つからない場合の分岐があれば group join（`join ... into`）と `DefaultIfEmpty`、またはループの外で `ToDictionary` し、`TryGetValue` で引く | すべて |
| `list.Where(x => x.Key == key)`（0件以上を探す） | `join ... into`、またはループの外で `ToLookup` し、`lookup[key]` で引く | すべて |
| `list.Any(x => x.Key == key)`、`list.Contains(key)`（存在を判定する） | ループの外で `ToHashSet` し、`Contains` で判定する | `ToHashSet` は 3.1 を参照 |
| 既出かどうかを `List<T>` で判定してから追加する | `HashSet<T>.Add` の戻り値（初めての要素なら `true`）で、判定と追加を1回で行う | すべて |

- `ToLookup` の `lookup[key]` は、キーがない場合に空のシーケンスを返す。`string.Join` は、空のシーケンスに対して空文字列を返す。これを利用して、null チェックや「該当なし」の分岐を書かない。

```csharp
// NG（rows の件数 × errors の件数だけ比較する）
foreach (var row in rows)
{
    var columnNames = errors.Where(error => error.RowNo == row.RowNo).Select(error => error.ColumnName);
    row.ErrorColumns = string.Join(",", columnNames);
}

// OK（ToLookup の作成が errors の件数、引く処理が rows の件数だけになる）
var errorsByRowNo = errors.ToLookup(error => error.RowNo);
foreach (var row in rows)
{
    row.ErrorColumns = string.Join(",", errorsByRowNo[row.RowNo].Select(error => error.ColumnName));
}
```

- 一方のコレクションの要素ごとに、もう一方のコレクションから対応する要素を探し、見つからない場合も処理する場合は、group join（`join ... into`）と `DefaultIfEmpty` で書く。要素ごとに処理する側のコレクションを先に書いてそのすべての要素を残し、見つからない場合（`DefaultIfEmpty` が返す `null`）の値は `select` の中で決める。

```csharp
// NG（orders の件数 × customers の件数だけ比較し、見つからない場合を分岐で扱う）
var lines = new List<string>();
foreach (var order in orders)
{
    var customer = customers.FirstOrDefault(candidate => candidate.Id == order.CustomerId);
    if (customer is null)
    {
        lines.Add($"{order.Id}: 顧客不明");
    }
    else
    {
        lines.Add($"{order.Id}: {customer.Name}");
    }
}

// OK（group join と DefaultIfEmpty。orders のすべての要素を残し、該当する顧客がない場合は customer が null になる）
var lines = (
    from order in orders
    join candidate in customers on order.CustomerId equals candidate.Id into matchedCustomers
    from customer in matchedCustomers.DefaultIfEmpty()
    select customer is null ? $"{order.Id}: 顧客不明" : $"{order.Id}: {customer.Name}")
    .ToArray();
```

- 独自の型を、キーや比較の対象として使う場合は、探索の方法に合った比較を定義する。定義しないと、参照が同じかどうかで比較され、例外にならずに検索が空振りする（`Distinct` で重複が消えない、`TryGetValue` が常に `false` になる等）。

| 探索の方法 | 使うもの | 必要な比較 |
| ---------- | -------- | ---------- |
| ハッシュ | `Dictionary`・`HashSet`・`ToLookup`・`Distinct`・`GroupBy`・`Join` 等 | `IEqualityComparer<T>` を渡す、または型で `Equals`・`GetHashCode` をオーバーライドする（`record` では自動で生成される） |
| 並べ替え・二分探索 | `OrderBy`・`SortedDictionary`・`SortedSet`・`SortedList` 等 | `IComparer<T>` を渡す、または型に `IComparable<T>` を実装する |

- 既存の型に `Equals`・`GetHashCode`・`IComparable<T>` を追加すると、その型を使う既存のコードの比較の結果が変わる。既存の型をキーにする場合は、`IEqualityComparer<T>`・`IComparer<T>` を新しく書いて渡す。
- 新しく書く、キーにする型は、`record` が使える場合（プロファイル）は `record` で定義する。

## 6.4.5 独自のクエリメソッド

- LINQ と同じ形の拡張メソッドを独自に書く前に、標準ライブラリ（`TargetFramework` で使えるもの）と、プロジェクトがすでに参照しているライブラリに同じものがないかを確認する。新しいライブラリは参照しない（1.3）。
- `yield return` のイテレーターで遅延実行のメソッドを書く場合は、引数の検証をイテレーターの外側で行い、列挙する処理をローカル関数に分ける（イテレーターの本体は列挙されるまで実行されないため、本体の中で検証すると、例外が列挙するときまで遅れる）。
- 入力のシーケンスは1回だけ列挙する（入力がデータベースへのクエリやストリームの場合、2回列挙すると2回読み込むため）。
- `GetEnumerator()` で取得した列挙子は、`using` で解放する。
- 要素やキーを比較するメソッドには、`IEqualityComparer<T>`・`IComparer<T>` を受け取るオーバーロードを用意する（6.4.3）。

```csharp
// C# 7.0 の例。タプルは、プロファイルでタプルが使えるプロジェクトに限る（System.ValueTuple が必要）
public static IEnumerable<(TSource Previous, TSource Current)> Pairwise<TSource>(
    this IEnumerable<TSource> source)
{
    if (source is null) throw new ArgumentNullException(nameof(source));
    return Iterator();

    IEnumerable<(TSource Previous, TSource Current)> Iterator()
    {
        using (var enumerator = source.GetEnumerator())
        {
            if (!enumerator.MoveNext())
            {
                yield break;
            }

            // 直前の要素はループの反復状態そのものであるため、再代入する（2.4 の 2）。
            var previous = enumerator.Current;
            while (enumerator.MoveNext())
            {
                yield return (previous, enumerator.Current);
                previous = enumerator.Current;
            }
        }
    }
}
```
