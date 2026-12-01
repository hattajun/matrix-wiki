# 動作確認に使ったソース

Synapse v1.166.0 + Element Web v1.12.36 で実際に動かしたもの。パスワード類は含まず、環境変数から読む。
説明は [../field-notes/](../field-notes/README.md) の各ページにある。
IP アドレス (`192.168.50.153`) とサーバ名 (`matrix.test`) は検証環境の値のままなので、使うときは置き換えること。

## docker/

| ファイル | 内容 |
|---|---|
| `compose.yaml` | Synapse + PostgreSQL + Element Web + Caddy。入口は `https://<host>:9443` の 1 つ |
| `Caddyfile` | 自己署名の HTTPS。`/_matrix` `/_synapse` を Synapse へ、`/widgets` を静的ファイルへ、残りを Element へ |
| `element-config.json` | Element Web の設定 (接続先のサーバを固定、日本語) |
| `homeserver-additions.yaml` | 生成された `homeserver.yaml` に対する変更点の抜粋 |
| `.env.example` | 必要な環境変数の一覧 |

手順は [../field-notes/deployment-docker.md](../field-notes/deployment-docker.md)。

## scripts/

| ファイル | 内容 |
|---|---|
| `setup-room.sh` | 検証用ルームの作成、参加、ウィジェット 2 つとレイアウトの設置 (curl) |

## widgets/

Element のウィジェットとして埋め込む HTML。ライブラリなしで Widget API (postMessage) を実装している。
`compose.yaml` の `./widgets` に置くと `https://<host>:9443/widgets/` で配信される。

| ファイル | 内容 |
|---|---|
| `buttons.html` | 操作パネル。コマンドを投稿するボタン、ボットの確認メッセージに連動する承認ボタン、`!popup` でモーダルを開く |
| `form.html` | 入力フォーム。そのまま埋め込むと送信内容をルームに投稿する。`?modal=1` 付きではモーダル用 (値を呼び出し元へ返す) |

## bot/

| ファイル | 内容 |
|---|---|
| `bot.py` | 標準ライブラリだけの Python ボット。`!help` `!deploy <環境>` `!poll` `!card`。リアクションをボタン代わりにする |

環境変数: `MATRIX_BASE`, `MATRIX_USER`, `MATRIX_PASSWORD`, `MATRIX_ROOM` (ルーム ID)。

## hubot/

`bot.py` と同じコマンドを Hubot 3.5.0 + hubot-matrix 2.0.1 に載せたもの。`bot.py` と同時には動かさない (両方が応答する)。

| ファイル | 内容 |
|---|---|
| `package.json` | 動作を確認した組み合わせ (`matrix-js-sdk` は 9.11.0 に固定) |
| `scripts/matrix-demo.js` | `!help` `!ping` `!deploy <環境>` `!poll` `!card` |
| `run.sh` | 起動スクリプト。`npm install --legacy-peer-deps` の後に `HUBOT_PASSWORD=... ./run.sh` |
