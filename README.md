# Matrix LLM Wiki

Matrix (Synapse + Element) に関する操作や開発を依頼されたエージェントが、最初に読むための入口。
**対象は Synapse v1.166.0 + Element Web v1.12.36 (セルフホスト、Docker)。** 作成日は 2026-12-01。

この Wiki は、**実際に動かして確かめた内容だけ**でできている。公式ドキュメントの写しは含まない。

| 種類 | 場所 | 中身 |
|---|---|---|
| 実挙動ノート | [field-notes/](field-notes/README.md) | 上の環境で操作して観測した事実。「確認済み」「未確認」を区別して書いてある |
| サンプル | [examples/](examples/README.md) | 検証に使った設定、ボット、ウィジェットのソース。そのまま動かせる |

公式の情報源 (この Wiki には取り込んでいない):
Matrix 仕様 <https://spec.matrix.org/> / Synapse <https://element-hq.github.io/synapse/latest/> /
Element Web <https://github.com/element-hq/element-web>

## 最初にやること

1. 相手のサーバの種類とバージョンを確認する。認証は不要。

   ```bash
   curl -s https://<host>/_matrix/client/versions          # 対応する API バージョン
   curl -s https://<host>/_synapse/admin/v1/server_version  # Synapse の場合
   ```

2. クライアントを確認する。**ウィジェット、モーダル、スラッシュコマンドは Element Web で確かめた挙動**で、
   モバイルアプリや他のクライアントには当てはまらない可能性がある。
3. 下の「タスク別の入口」から該当ページを開く。

## タスク別の入口

| やりたいこと | 読むページ | サンプル |
|---|---|---|
| Docker で Synapse と Element を立てる | [deployment-docker](field-notes/deployment-docker.md) | [examples/docker/](examples/docker/) |
| API でログイン・送信・編集・取り消しをする | [client-server-api](field-notes/client-server-api.md) | [bot.py](examples/bot/bot.py), [setup-room.sh](examples/scripts/setup-room.sh) |
| メッセージの見た目を整える (表、色、折りたたみ) | [message-formatting](field-notes/message-formatting.md) | [bot.py](examples/bot/bot.py) の `card` |
| ボタンの代わりを用意する、押した後に無効化する、投票を出す | [buttons-polls-reactions](field-notes/buttons-polls-reactions.md) | [bot.py](examples/bot/bot.py) |
| スラッシュコマンドを作りたい | [slash-commands](field-notes/slash-commands.md) | — |
| ボタンパネル・フォーム・ポップアップを出す | [widgets](field-notes/widgets.md) | [examples/widgets/](examples/widgets/) |
| Hubot で動かす | [hubot](field-notes/hubot.md) | [examples/hubot/](examples/hubot/) |
| ライセンス、再配布、有償版との違いを確認する | [licensing](field-notes/licensing.md) | — |

## 知らないとはまる点 (確認済み)

- **Matrix は規格、Synapse はサーバ、Element はクライアント**。できることの多くはクライアント (Element) 次第。
- **Synapse と Element は AGPL v3** (または有償の商用ライセンス)。SDK と仕様は Apache 2.0。
- **メッセージの中にボタン・入力欄・iframe は置けない**。HTML に入れても Element が取り除く。
- **ボタンの代わりはリアクション**。ボットが自分でリアクションを付け、押されたら本文を編集して自分のリアクションを取り消す。
- **編集すると「(編集済)」が付く**。
- **独自のスラッシュコマンドは登録できない**。未登録の `/xxx` は Element が確認ダイアログで止める。ボット向けは `!xxx` にする。
- **フォームとポップアップはウィジェット (iframe で埋め込む自作の Web ページ) で作る**。出せるのはルームの固定枠で、メッセージの中ではない。
- **ウィジェットは利用者ごとに承認が要る** (読み込みの確認と、発言の送信・閲覧などの権限)。
- **ウィジェットが送った発言は、操作した本人の発言になる**。
- **ポップアップを開けるのはウィジェットだけ**。ボットやサーバからは開けない。「コマンドで開く」は、ウィジェットに発言を監視させる回り道。
- **ウィジェットの定義を更新したら、レイアウトのイベントも送り直す**。送り直さないと上部の固定表示が外れた。
- **ログインには回数制限がある** (`M_LIMIT_EXCEEDED`)。アクセストークンを保存して使い回す。
- **PostgreSQL は C ロケールで初期化する**。サーバ名 (`server_name`) は後から変えられない。
- **`hubot-matrix` は 2020 年で更新が止まっている**。`matrix-js-sdk` を 9 系に固定し、Hubot 3.5 で動かした。
  `res.send` はプレーンテキストだけで、それ以外は SDK を直接呼ぶ。

## ディレクトリ構成

```
README.md                          この入口
field-notes/README.md              実挙動ノートの索引と検証環境
field-notes/<テーマ>.md            テーマごとのノート (8 ページ)
examples/README.md                 サンプルの説明
examples/docker/                   compose.yaml, Caddyfile, element-config.json, homeserver.yaml の変更点
examples/scripts/setup-room.sh     ルーム作成とウィジェット設置 (curl)
examples/widgets/                  buttons.html (操作パネル), form.html (フォーム / モーダル)
examples/bot/bot.py                Python のボット (標準ライブラリのみ)
examples/hubot/                    Hubot 版のボット
```

## エージェントへの注意

- 実挙動ノートの「未確認」に当たる事項を前提にしない。必要なら実際に試して確かめ、結果をノートに追記する。
- 検証は暗号化なしのルーム、連合なし、Element Web だけで行った。条件が違う場合は挙動が変わりうる。
- パスワードやアクセストークンをファイルやログに残さない。サンプルは環境変数から読む作りになっている。
- スクリプトでログインを繰り返さない。回数制限に掛かり、人のログインまで止まる。
- 取り消し (redact) は元に戻せない。権限レベルが高いアカウントは他人の発言も取り消せるので、対象を確認してから行う。
- ウィジェットの定義やレイアウトの変更は、そのルームの全員の画面に影響する。
- Synapse や Element のコードを改造する前に、AGPL の影響を確認する ([licensing](field-notes/licensing.md))。
- サンプルの `curl -k` や証明書検証の無効化は、自己署名証明書の検証環境向け。本番では外す。

## 更新のしかた

バージョンを上げたら、「確認済み」の内容を再検証して各ページ先頭の `verified_on` を更新する。
この README の「対象」と「知らないとはまる点」も合わせて見直す。
