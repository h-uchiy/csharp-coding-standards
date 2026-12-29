"""マスター（master）の節から、スキル（skills）のうちマスターに元の文章があるものを生成する。

csharp-ef6・csharp-linq-to-sql は手で書いたもので、このスクリプトでは生成しない。
マスターを直したら、このスクリプトを実行してスキルを作り直す。
"""
import os, re
from sections import section, NEW, BUG

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills")

def rebase(text, top=2):
    lines = text.split("\n")
    levels = [len(m.group(1)) for l in lines if (m := re.match(r"^(#+) ", l))]
    shift = min(levels) - top if levels else 0
    out = []
    in_code = False
    for l in lines:
        if l.startswith("```"):
            in_code = not in_code
        m = re.match(r"^(#+) (.*)$", l)
        if m and not in_code:
            out.append("#" * (len(m.group(1)) - shift) + " " + m.group(2))
        else:
            out.append(l)
    return "\n".join(out)

def write(variant, name, description, title, intro, parts):
    body = "\n".join(rebase(p) for p in parts)
    text = f"---\nname: {name}\ndescription: {description}\n---\n\n# {title}\n\n{intro}\n\n{body}".rstrip() + "\n"
    path = os.path.join(OUT, variant, name)
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, "SKILL.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(variant, name, len(text.encode()))

# --- csharp-complexity（共通） ---
lowering = """### 7.1.3 下げ方

新しく書くメソッドが 15 を超えそうな場合は、次の順で検討する。

1. **ガード節と早期 `return`** で、正常系のネストを浅くする。
2. **1つの値による分岐は `switch` 式・`switch` 文で書く**（`else if` の連鎖は n 個で +n だが、`switch` は全体で +1）。
3. **ネストしたループの代わりに LINQ で書く**（規約 2.5・3 章）。
4. **複雑な条件式に、名前付きのプロパティ・メソッド・ローカル変数で名前を付ける**（例: `var isShippable = order.IsPaid && !order.IsCancelled;`）。
5. **意味のあるまとまりをメソッドに分ける**。処理内容がわかる名前を付ける。

数値を下げるためだけに、意味のない単位で分割しない（`Step1`・`Part2`・`Helper` のような名前は、分割の単位が誤っている兆候である）。
"""
write("common", "csharp-complexity",
      "C# のメソッドの Cognitive Complexity を数える・15 以下に下げるときに使う。分岐やループが多いメソッドを書いたとき、レビューで複雑さを確認するとき。",
      "Cognitive Complexity の数え方と下げ方",
      "規約の 7.1 では、メソッド・コンストラクター・プロパティのアクセサー・ローカル関数の Cognitive Complexity を 15 以下にする。",
      [section(NEW, "7.1.1"), section(NEW, "7.1.2"), lowering])

# --- csharp-efcore（共通） ---
write("common", "csharp-efcore",
      "EF Core（Microsoft.EntityFrameworkCore）の DbContext・DbSet・IQueryable を使うクエリを書く・直すときに使う。",
      "EF Core のクエリ",
      "絞り込み・射影を `IQueryable<T>` のうちに行い、必要な列だけを SQL で取得する。不具合修正では、既存のクエリのマテリアライズの位置・`Include` を、不具合の原因である場合を除き変えない（発行される SQL や読み込みが変わるため）。",
      [section(NEW, "6.4.4"),
       "## 取得\n\n- `IQueryable<T>` は EF Core の `ToArrayAsync`・`ToListAsync` 等で取得する。\n"])

# --- csharp-linq（新規・不具合修正） ---
for variant, path in (("new", NEW), ("bugfix", BUG)):
    intro = ("規約の本体の 6.4.1〜6.4.3 の詳細と例、6.4.5 の独自のクエリメソッドの書き方。"
             if variant == "new" else
             "規約の本体の 6.4.1〜6.4.3 の詳細と例、6.4.5 の独自のクエリメソッドの書き方。新しく書くコードに適用する。使える構文・API は、プロジェクトのプロファイルに従う。")
    write(variant, "csharp-linq",
          "C# の LINQ を書くとき（クエリ形式とメソッドチェーンの選択、ToArray・ToList の位置、ループの中の探索を ToLookup・ToDictionary・join にする、独自の型をキーにする、LINQ と同じ形の拡張メソッドを書く）に使う。",
          "LINQ の書き方",
          intro,
          [section(path, "3.2"), section(path, "6.4.1"), section(path, "6.4.2"), section(path, "6.4.3"), section(path, "6.4.5")])

# --- csharp-error-logging ---
write("new", "csharp-error-logging",
      "C# でエラー処理・ロギングを書くときに使う（例外の捕捉と再スローの例、ログに出す値を組み立てる処理の例外、ユーザーへのエラーの提示、起動時の最上位の例外ハンドラー、Microsoft.Extensions.Logging の導入、トレースログの出力内容と有効化の方法）。",
      "エラー処理とロギング",
      "規約の本体の 5 章の詳細と例。",
      [section(NEW, "5.1.2"), section(NEW, "5.1.4"), section(NEW, "5.2"), section(NEW, "5.3"),
       section(NEW, "5.4.1"), section(NEW, "5.4.3"), section(NEW, "5.6")])
write("bugfix", "csharp-error-logging",
      "既存の C# コードの不具合修正で、エラー処理・ロギングを書くときに使う（例外の捕捉と再スローの例、ログに出す値を組み立てる処理の例外、既存の例外処理の扱い、ユーザーへのエラーの提示、既存のロギングの仕組みでのログの書き方）。",
      "エラー処理とロギング（不具合修正）",
      "規約の本体の 5 章の詳細と例。ログの出力とユーザーへの提示は、プロジェクトの既存の仕組みで行う。",
      [section(BUG, "5.1.2"), section(BUG, "5.1.4"), section(BUG, "5.1.5"), section(BUG, "5.2"), section(BUG, "5.4")])

# --- csharp-review ---
write("new", "csharp-review",
      "C# のコードを書き終えて出力する前に、規約に従っているかを確認するときに使う。レビューを頼まれたときにも使う。",
      "出力前の確認（新規開発）",
      "生成・変更したコードについて、次を1項目ずつ確認する。違反があれば直してから出力する。Cognitive Complexity は、書いたメソッドごとに `csharp-complexity` の数え方で数える。",
      [section(NEW, "9"), section(NEW, "8.3")])
write("bugfix", "csharp-review",
      "既存の C# コードの不具合修正を書き終えて出力する前に、規約に従っているかを確認するときに使う。修正のレビューを頼まれたときにも使う。",
      "出力前の確認（不具合修正）",
      "生成・変更したコードについて、次を1項目ずつ確認する。違反があれば直してから出力する。Cognitive Complexity は、新しく書いたメソッドと修正したメソッドごとに `csharp-complexity` の数え方で数える。",
      [section(BUG, "9"), section(BUG, "8.3")])

# --- 生成した後の修正（プロファイルに合わせた言い回し） ---
def fix(variant, name, replacements):
    p = os.path.join(OUT, variant, name, "SKILL.md")
    t = open(p, encoding="utf-8").read()
    for a, b in replacements:
        assert a in t, (name, a)
        t = t.replace(a, b)
    open(p, "w", encoding="utf-8").write(t)

fix("bugfix", "csharp-linq", [
    ("`record` が使える場合（6.1）は `record` で定義する。", "`record` が使える場合（プロファイル）は `record` で定義する。"),
    ("// C# 7.3・.NET Framework 4.7 以降の例（タプルには ValueTuple が必要。1.5.2）",
     "// C# 7.0 の例。タプルは、プロファイルでタプルが使えるプロジェクトに限る（System.ValueTuple が必要）"),
])
fix("bugfix", "csharp-review", [
    ("- [ ] 使った構文が `LangVersion` で、使った API が `TargetFramework` で使えるか。型が必要な構文（1.5.2）を、型のないプロジェクトで使っていないか",
     "- [ ] 規約の本体と、編集したファイルのプロジェクトのプロファイルにある構文・API だけを使ったか。複数のプロジェクトでコンパイルされるファイルでは、すべてのプロファイルで使えるものだけを使ったか"),
    ("- [ ] 6.1 の構文・6.4 の API を、言語バージョンと `TargetFramework` で使える範囲で使ったか\n", ""),
    ("（1.5、6.3）", "（本体・プロファイル、6.3）"),
])
