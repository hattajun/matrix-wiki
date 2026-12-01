---
title: "Hubot で動かす (実挙動ノート)"
kind: field-notes
verified_on: "Node 22 + hubot 3.5.0 + hubot-matrix 2.0.1 + matrix-js-sdk 9.11.0, Synapse v1.166.0, 2026-12-01"
---

# Hubot で動かす

実装: [examples/hubot/](../examples/hubot/)。

## 結論

- Hubot 3 系 + `hubot-matrix` で接続でき、コマンドへの応答、HTML、リアクション、編集、取り消し、投票のすべてが動いた。
- ただしアダプタが標準で扱うのは**通常の発言の受信と、プレーンテキストの送信だけ**。
  それ以外は、アダプタが内部に持つ matrix-js-sdk のクライアントをスクリプトから直接呼ぶ。
- アダプタも、動かせる Hubot も古い。新規に作るなら、Hubot を経由しない実装も選択肢になる
  (標準ライブラリだけの Python で同じことができた。[examples/bot/bot.py](../examples/bot/bot.py))。

## 動いた組み合わせ (確認済み)

| パッケージ | バージョン | 備考 |
|---|---|---|
| `hubot` | 3.5.0 | npm の最新は 14.1.1 (2026-10)。アダプタが Hubot 3 向けなので旧版を使った |
| `hubot-matrix` | 2.0.1 | 最終リリースは 2020-11。README に「Hubot v3 には v2」とある。MIT |
| `matrix-js-sdk` | 9.11.0 | アダプタの依存指定が `*` で、そのまま入れると最新 (45 系) が入る。**当時の 9 系に固定した** |
| `coffee-script` | 1.12 | `bin/hubot` が `coffee` コマンドを要求する |

```bash
npm install --legacy-peer-deps
export PATH="$PWD/node_modules/.bin:$PATH"
export HUBOT_MATRIX_HOST_SERVER=https://<host>:9443 HUBOT_MATRIX_USER=hubot HUBOT_MATRIX_PASSWORD=...
export NODE_EXTRA_CA_CERTS=/path/to/caddy-root.crt   # 自己署名証明書の場合
export PORT=8098                                      # Hubot の HTTP サーバ (既定 8080) が競合する場合
hubot -a matrix -n hubot
```

- ボットは通常のユーザーとして登録し、事前にルームへ参加させた。アダプタには、招待されたら自動で参加する処理もある (未確認)。
- 起動するとアダプタが表示名をロボット名 (`-n` の値) に設定する。
- カレントディレクトリに `hubot-matrix.localStorage` というディレクトリが作られる。

## アダプタでできること (確認済み)

| 機能 | 方法 | 結果 |
|---|---|---|
| 発言を受ける | `robot.hear(/^[!\/]deploy(?:\s+(.+))?$/i, ...)` | 動く。`res.message.room` はルーム ID、`res.message.user.id` はユーザー ID (`@alice:matrix.test`) |
| テキストを返す | `res.send("...")` | `m.notice` のプレーンテキストで届く。**HTML や Markdown は付かない** |

`res.message` に元のイベント ID は入らない (アダプタが渡していない)。

## SDK を直接使う (確認済み)

`robot.adapter.client` が、ログイン済みの matrix-js-sdk クライアント。

```js
const client = () => robot.adapter.client;

// HTML 付きの発言
client().sendEvent(room, 'm.room.message',
  { msgtype: 'm.text', body, format: 'org.matrix.custom.html', formatted_body: html }, '');

// リアクション (戻り値の event_id を控えておくと、後で取り消せる)
const r = await client().sendEvent(room, 'm.reaction',
  { 'm.relates_to': { rel_type: 'm.annotation', event_id: targetId, key: '✅' } }, '');

// 編集
client().sendEvent(room, 'm.room.message', { ...content, body: '* ' + content.body,
  'm.new_content': content, 'm.relates_to': { rel_type: 'm.replace', event_id: targetId } }, '');

// 取り消し
client().redactEvent(room, r.event_id);

// 投票
client().sendEvent(room, 'org.matrix.msc3381.poll.start', { /* ... */ }, '');
```

**リアクションや投票の回答は Hubot のメッセージとしては届かない**。SDK のイベントを直接聞く。

```js
client().on('Room.timeline', (event, room, toStartOfTimeline) => {
  if (toStartOfTimeline || event.getSender() === client().getUserId()) return;
  if (event.getType() === 'm.reaction') { /* event.getContent()['m.relates_to'] */ }
});
```

## つまずいた点 (確認済み)

| 症状 | 原因 | 対処 |
|---|---|---|
| リアクションを押しても反応しない | `robot.adapter.on('connected', ...)` の中でイベントを登録していた。**スクリプトはアダプタの接続完了後に読み込まれる**ので、`connected` は既に発火済み | 読み込み時に `robot.adapter.client` があればその場で登録する |
| 同じコマンドに 2 回応答する | Python のボットと Hubot を同時に動かしていた | どちらか一方だけ動かす |

## 未確認

- 最新の Hubot (14 系) や最新の matrix-js-sdk との組み合わせ。アダプタが古い API を前提にしているので、そのままでは動かない可能性が高い。
- 暗号化ルーム (アダプタに未知デバイスを承認する処理はある)。
- `res.reply`、`res.emote`、画像 URL を送ったときの自動アップロード (アダプタに実装はある)。
- 長時間の連続稼働、再接続。
