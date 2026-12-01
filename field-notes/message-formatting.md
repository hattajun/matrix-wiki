---
title: "メッセージの書式 (実挙動ノート)"
kind: field-notes
verified_on: "Element Web v1.12.36, 2026-12-01"
---

# メッセージの書式

Matrix のメッセージは、プレーンテキスト (`body`) と、任意の HTML (`formatted_body`) の 2 本立て。
HTML を表示するかどうか、どのタグを許すかはクライアント次第。以下は Element Web での結果。

```json
{"msgtype":"m.text","body":"デプロイ結果: production 成功",
 "format":"org.matrix.custom.html",
 "formatted_body":"<h4>✅ デプロイ成功</h4><table>...</table>"}
```

- `body` は必須。通知や、HTML に対応しないクライアントで使われるので、意味の通る代替テキストを入れる。
- 人が Element で入力する場合は Markdown で書け、Element が HTML に変換して送る。ボットは HTML を自分で組み立てる。

## 表示されたもの (確認済み)

1 つのメッセージに次をまとめて送り、すべて表示された (`!card` コマンド。[examples/bot/bot.py](../examples/bot/bot.py))。

| 要素 | 書き方 | 結果 |
|---|---|---|
| 見出し | `<h4>` | 表示される |
| 太字、取り消し線、コード | `<b>` `<del>` `<code>` `<pre><code>` | 表示される |
| 表 | `<table><tr><th>/<td>` | 罫線付きで表示される |
| 引用 | `<blockquote>` | 左に線の付いた引用として表示される |
| 色付き文字 | `<font data-mx-color="#008000">` | 色が付く |
| 折りたたみ | `<details><summary>ログを表示</summary>...</details>` | **閉じた状態で届き**、クリックで開く |
| ネタバレ | `<span data-mx-spoiler>` | 隠されて届き、クリックで表示 |
| リンク | `<a href="https://...">` | クリックできる |
| 箇条書き | `<ul><li>` | 表示される |
| 改行 | `<br>` | 表示される |

Rocket.Chat の attachment に近い「通知カード」は、`<blockquote>` の中に見出し・表・折りたたみを入れて組み立てた。
色付きの帯や背景色を付ける専用の部品はない。

## 取り除かれたもの (確認済み)

`formatted_body` に入れて送ったところ、Element が次を取り除いた。

| 要素 | 結果 |
|---|---|
| `<button>` | タグが消え、中の文字だけ残る |
| `<input>` | 消える |
| `<iframe>` | 消える |

**メッセージの中に、押せるボタンや入力欄、埋め込みページを置く方法はない**。
代替は [buttons-polls-reactions.md](buttons-polls-reactions.md) と [widgets.md](widgets.md)。

## msgtype の違い (確認済み)

- `m.text`: 通常の発言。
- `m.notice`: ボットの自動応答向け。Hubot の `res.send` はこれで送られ、HTML は付かない。→ [hubot.md](hubot.md)
  Element での見た目の違いは確かめていない (API で届いたことだけ確認)。

## 未確認

- `<details open>` で開いた状態にできるか。
- 背景色 (`data-mx-bg-color`)、画像 (`<img>` と `mxc://`)、数式。
- 許可されるタグ・属性の全体。上の表は実際に送ったものだけ。
- 編集 (`m.replace`) で HTML を差し替えたときの細かい見え方。「(編集済)」の表示が付くことは確認した。
- Element 以外のクライアントでの表示。
