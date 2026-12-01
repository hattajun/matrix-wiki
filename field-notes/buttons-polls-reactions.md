---
title: "ボタンの代替: リアクションと投票 (実挙動ノート)"
kind: field-notes
verified_on: "Synapse v1.166.0 + Element Web v1.12.36, 2026-12-01"
---

# ボタンの代替: リアクションと投票

## 結論

- **メッセージにボタンを付ける標準の部品はない**。HTML の `<button>` は取り除かれる。→ [message-formatting.md](message-formatting.md)
- 代替は 3 つ: リアクションをボタン代わりにする / 投票 / ウィジェットのボタンパネル ([widgets.md](widgets.md))。

## リアクションをボタン代わりにする (確認済み)

実装: [examples/bot/bot.py](../examples/bot/bot.py) (Python)、[examples/hubot/scripts/matrix-demo.js](../examples/hubot/scripts/matrix-demo.js) (Hubot)。

流れ:

1. ボットが確認メッセージを送る (「production にデプロイしますか? ✅ 実行 / ❌ 中止」)。
2. ボットが自分でそのメッセージに ✅ と ❌ のリアクションを付ける。利用者にはクリックできる絵文字として見える。
3. 利用者がどちらかを押すと、利用者の `m.reaction` イベントがルームに流れる。ボットはそれを同期で受け取る。
4. ボットは本文を編集 (`m.replace`) して結果に書き換え、**自分が付けたリアクション 2 つを取り消す** (redact)。

結果:

- 押されなかった選択肢は画面から消える。押された選択肢は、利用者のリアクション (カウント 1) として残る。
- 本文は「🚀 production へのデプロイを開始しました (承認: alice)」に変わり、**「(編集済)」の表示が付く**。
- 二重実行の防止はボット側で行う (受付済みのイベント ID を記憶し、最初の 1 回だけ処理)。
  ボットを再起動すると記憶が消えるので、本番では永続化するか、履歴から復元する。

注意:

- リアクションは誰でも付けられる。押してよい人の制限はボット側で `sender` を見て判定する。
- 利用者は、ボットが用意していない絵文字も付けられる。対象の `key` 以外は無視する。
- リアクションを付けた本人が後で取り消すこともできる (その場合の処理は未実装・未確認)。

## 投票 (確認済み)

ボットから投票を出せる。Element Web は次の形式を投票として表示した。

```json
PUT .../send/org.matrix.msc3381.poll.start/<txnId>
{
  "org.matrix.msc3381.poll.start": {
    "question": {"org.matrix.msc1767.text": "次のリリース日は?"},
    "kind": "org.matrix.msc3381.poll.disclosed",
    "max_selections": 1,
    "answers": [
      {"id": "a1", "org.matrix.msc1767.text": "今週金曜"},
      {"id": "a2", "org.matrix.msc1767.text": "来週月曜"}
    ]
  },
  "org.matrix.msc1767.text": "次のリリース日は?\n1. 今週金曜\n2. 来週月曜"
}
```

- 選択肢ごとにラジオボタン風の行が出て、クリックで投票できる。票数と棒が表示される。
- 投票すると、次のイベントがルームに流れる。ボットは同期で受け取れる。

  ```json
  type: org.matrix.msc3381.poll.response
  {"m.relates_to": {"rel_type": "m.reference", "event_id": "$投票のイベント"},
   "org.matrix.msc3381.poll.response": {"answers": ["a2"]}}
  ```

- 投票し直すと、新しい回答イベントがもう 1 つ流れる (同じ人から `a2` の後に `a3` が届いた)。集計は利用者ごとに最後の回答を採用する。
- `answers` の `id` をコマンドに対応させれば、「選択肢から 1 つ選ばせる」ボタンの代わりに使える。ただし見た目は投票で、何度でも選び直せる。

## 未確認

- 正式名のイベント種別 (`m.poll.start` など) を Element Web が表示するか。試したのは `org.matrix.msc3381.*` だけ。
- 投票の締め切り (`poll.end`)、非公開投票 (`undisclosed`)、複数選択。
- 利用者がリアクションを取り消した場合の扱い。
- Element 以外のクライアントでの投票の表示。
