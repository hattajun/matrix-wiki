---
title: "Client-Server API の基本 (実挙動ノート)"
kind: field-notes
verified_on: "Synapse v1.166.0, 2026-12-01"
---

# Client-Server API の基本

ボットも人も同じ API を使う。「ボット専用のアカウント種別」は使っておらず、普通のユーザーとして登録した。
リクエストもレスポンスも JSON。実装例: [examples/bot/bot.py](../examples/bot/bot.py)、[examples/scripts/setup-room.sh](../examples/scripts/setup-room.sh)。

以下 `$B` はサーバの URL、`$T` はアクセストークン、`$R` は URL エンコードしたルーム ID。

## ログイン (確認済み)

```bash
curl -s $B/_matrix/client/v3/login -d '{
  "type":"m.login.password",
  "identifier":{"type":"m.id.user","user":"alice"},
  "password":"..."}'
# → {"access_token":"...","user_id":"@alice:matrix.test","device_id":"..."}
```

- 以後は `Authorization: Bearer <access_token>`。
- **ログインのたびに新しいデバイス (セッション) が作られ、回数制限もある** (`M_LIMIT_EXCEEDED`)。
  トークンは保存して使い回す。→ [deployment-docker.md](deployment-docker.md)

## ルーム (確認済み)

```bash
# 作成。room_alias_name を付けると #demo:matrix.test で参照できる
curl -s -H "Authorization: Bearer $T" $B/_matrix/client/v3/createRoom -d '{
  "name":"表現テスト","room_alias_name":"demo","preset":"public_chat",
  "topic":"...","invite":["@alice:matrix.test"]}'
# → {"room_id":"!xxxx"}

# 参加 (招待された側、または公開ルーム)
curl -s -H "Authorization: Bearer $T" -X POST $B/_matrix/client/v3/join/$R -d '{}'
```

- ルーム ID は `!` で始まる文字列。この環境ではサーバ名の付かない形式 (`!C81m0jei...`) だった。URL に入れるときはエンコードする。
- `preset: public_chat` のルームは暗号化なし。作成者は権限レベル 100 になり、状態イベント (ウィジェットの設置など) を送れる。

## イベントを送る (確認済み)

すべて `PUT /_matrix/client/v3/rooms/{roomId}/send/{イベント種別}/{txnId}`。`txnId` はクライアントが決める一意な文字列 (再送時の重複防止)。
レスポンスは `{"event_id":"$..."}`。

| 目的 | イベント種別 | content |
|---|---|---|
| テキスト | `m.room.message` | `{"msgtype":"m.text","body":"..."}` |
| HTML 付き | `m.room.message` | 上に加えて `"format":"org.matrix.custom.html","formatted_body":"<b>...</b>"` |
| 通知 (ボットの発言向け) | `m.room.message` | `"msgtype":"m.notice"` |
| リアクション | `m.reaction` | `{"m.relates_to":{"rel_type":"m.annotation","event_id":"$対象","key":"✅"}}` |
| 編集 | `m.room.message` | 新しい内容を `m.new_content` に入れ、`"m.relates_to":{"rel_type":"m.replace","event_id":"$対象"}`。外側の `body` は `"* 新しい本文"` (編集に対応しないクライアント向け) |
| 投票 | `org.matrix.msc3381.poll.start` | → [buttons-polls-reactions.md](buttons-polls-reactions.md) |

取り消し (削除) は別のエンドポイント:

```bash
curl -s -H "Authorization: Bearer $T" -X PUT $B/_matrix/client/v3/rooms/$R/redact/<event_id>/<txnId> -d '{"reason":"..."}'
```

- 自分のイベントは取り消せる。**他人のイベントも、権限レベルが足りれば取り消せる** (ルーム作成者の admin で、ボットの発言を取り消せた)。
- 取り消されたイベントは消えず、中身が空になって残る (`content: {}`)。取り消し自体も `m.room.redaction` イベントとして流れる。
- リアクションを取り消すと、そのリアクションの表示が消える。

## 状態イベント (確認済み)

`PUT /_matrix/client/v3/rooms/{roomId}/state/{種別}/{state_key}`。ルームの設定に相当し、同じ `種別 + state_key` は上書きになる。
ウィジェットの設置に使った。→ [widgets.md](widgets.md)

## 受信 (確認済み)

- **同期**: `GET /_matrix/client/v3/sync?since=<前回の next_batch>&timeout=30000` のロングポーリング。
  最初に `timeout=0` で呼んで `next_batch` だけ取り、過去分を読み飛ばした。
  `filter` に JSON (`{"room":{"rooms":["!id"],"timeline":{"limit":1}}}`) を渡すと対象を絞れる。
  新着は `rooms.join.<roomId>.timeline.events` に入る。
- **履歴**: `GET /_matrix/client/v3/rooms/{roomId}/messages?dir=b&limit=20` (新しい順)。
- リアクション、編集、投票への回答も、通常のイベントとしてタイムラインに流れてくる。
  編集は元のイベントを書き換えず、`m.replace` の関係を持つ別イベントとして届く。
- Synapse を再起動すると同期が一時的に 502 になる。再試行すれば復帰した。

## 未確認

- アプリケーションサービス (ブリッジ用の仕組み) を使ったボット。
- 暗号化ルームでの送受信 (ボット側に暗号化の実装が必要になる)。
- ファイルのアップロードと添付 (`/_matrix/media/...`)。
- スレッド、返信 (`m.in_reply_to`)、入力中表示、既読。
- ユーザー作成などの管理 API (`/_synapse/admin/...`)。バージョン取得だけ確認した。
