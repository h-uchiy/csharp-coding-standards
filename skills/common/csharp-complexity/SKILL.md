---
name: csharp-complexity
description: C# のメソッドの Cognitive Complexity を数える・15 以下に下げるときに使う。分岐やループが多いメソッドを書いたとき、レビューで複雑さを確認するとき。
---

# Cognitive Complexity の数え方と下げ方

規約の 7.1 では、メソッド・コンストラクター・プロパティのアクセサー・ローカル関数の Cognitive Complexity を 15 以下にする。

## 7.1.1 数え方

数え方は SonarSource の Cognitive Complexity の定義に従う。SonarAnalyzer.CSharp（ルール S3776）など計測ツールを導入している場合は、そのツールの結果を正とする。

**基本加算（+1）**: 次の構造が現れるたびに +1 する。

| 構造 | 備考 |
| ---- | ---- |
| `if`、条件演算子 `?:` | |
| `else if`、`else` | ネストによる加算はしない |
| `switch` 文、`switch` 式 | `case` やアームの数によらず、全体で +1 |
| `for`、`foreach`、`while`、`do` | |
| `catch` | `try`・`finally` は加算しない |
| `goto`、ラベル付きの `break` / `continue` | ラベルなしの `break` / `continue` は加算しない |
| 論理演算子の連続 | `a && b && c` は +1、`a && b \|\| c` は +2（演算子の種類が変わるたびに +1） |
| 論理パターンの連続 | `and` / `or` も論理演算子と同様に数える |
| 再帰呼び出し | 再帰の循環に含まれるメソッドごとに +1 |

**ネストによる加算**: `if`・`?:`・`switch`・ループ・`catch` には、そのときのネストの深さの分をさらに加算する。

- ネストを深くするのは `if`・`else if`・`else`・`?:`・`switch`・ループ・`catch`、およびラムダ式・ローカル関数の本体。
- ラムダ式・ローカル関数そのものは加算しないが、その中の構造はネストが 1 段深いものとして数える。

**加算しないもの**: `??`、`??=`、`?.`、`?[]`、メソッドの呼び出し（LINQ を含む）、早期 `return`、`throw`。

## 7.1.2 計算例

```csharp
public void NotifyOverdue(IReadOnlyCollection<Order> orders)
{
    if (orders.Count == 0)                               // +1
    {
        return;
    }

    foreach (var order in orders)                        // +1
    {
        if (order.IsOverdue && !order.IsNotified)        // +2（ネスト 1）、+1（&&）
        {
            _notifier.Notify(order);
        }
    }
}
// 合計: 5
```

```csharp
public void NotifyOverdue(IReadOnlyCollection<Order> orders)
{
    foreach (var order in orders.Where(order => order.IsOverdue && !order.IsNotified))  // +1、+1（&&）
    {
        _notifier.Notify(order);
    }
}
// 合計: 2
```

## 7.1.3 下げ方

新しく書くメソッドが 15 を超えそうな場合は、次の順で検討する。

1. **ガード節と早期 `return`** で、正常系のネストを浅くする。
2. **1つの値による分岐は `switch` 式・`switch` 文で書く**（`else if` の連鎖は n 個で +n だが、`switch` は全体で +1）。
3. **ネストしたループの代わりに LINQ で書く**（規約 2.5・3 章）。
4. **複雑な条件式に、名前付きのプロパティ・メソッド・ローカル変数で名前を付ける**（例: `var isShippable = order.IsPaid && !order.IsCancelled;`）。
5. **意味のあるまとまりをメソッドに分ける**。処理内容がわかる名前を付ける。

数値を下げるためだけに、意味のない単位で分割しない（`Step1`・`Part2`・`Helper` のような名前は、分割の単位が誤っている兆候である）。
