---
title: "ウィジェット: ボタンパネル、フォーム、モーダル (実挙動ノート)"
kind: field-notes
verified_on: "Element Web v1.12.36 (Chromium), 2026-12-01"
---

# ウィジェット

ウィジェットは、外部の Web ページを iframe でルームに埋め込む Element の機能。
フォーム、ボタン、ポップアップなど、メッセージでは表現できないものはここで作る。

実装: [examples/widgets/buttons.html](../examples/widgets/buttons.html) (操作パネル)、
[examples/widgets/form.html](../examples/widgets/form.html) (フォーム)、
設置は [examples/scripts/setup-room.sh](../examples/scripts/setup-room.sh)。

## 結論

- **出せる場所はルームの固定枠 (上部・右側など) で、個々のメッセージの中には出せない**。
- 中身は普通の Web ページなので、HTML / CSS / JavaScript で自由に作れる。配信するサーバは自前で用意する。
- ルームとのやり取り (発言の送信・受信) は Widget API (postMessage) を通し、**利用者ごとに権限の承認が必要**。
- ウィジェットからモーダル (ポップアップ) を開ける。ボットやサーバからは開けない。
- 表示の更新はリアルタイムにできる (ルームのイベントがウィジェットに届く)。

## 設置する (確認済み)

ルームの状態イベントを 2 つ送る。送るには状態イベントを送れる権限が要る (ルーム作成者で実施)。

```bash
# 1. ウィジェットの定義 (state_key = ウィジェット ID)
PUT /_matrix/client/v3/rooms/{roomId}/state/im.vector.modular.widgets/actions
{"type":"m.custom","id":"actions","name":"操作パネル",
 "url":"https://<host>/widgets/buttons.html?widgetId=$matrix_widget_id&userId=$matrix_user_id",
 "creatorUserId":"@admin:matrix.test","data":{}}

# 2. レイアウト (state_key は空文字)。上部に固定する
PUT /_matrix/client/v3/rooms/{roomId}/state/io.element.widgets.layout/
{"widgets":{"actions":{"container":"top","index":0,"width":100,"height":30},
            "deployform":{"container":"right"}}}
```

- URL の `$matrix_widget_id` `$matrix_user_id` は、Element が読み込み時に実際の値へ置き換える。
  さらに `parentUrl` などのパラメータが Element によって付け足される。
- `container: "top"` でルーム上部に固定表示される。`width: 100` で横幅いっぱい、`height: 30` でボタン 1 段と承認待ち 2 行ほどが見える高さになった
  (どちらも割合の指定と見ているが、単位は確かめていない)。`container: "right"` は上部に出さない指定として使った。
- タイムラインには「〜ウィジェットが admin によって追加されました」「ルームのレイアウトを更新しました」と表示される。

### つまずいた点 (確認済み)

| 症状 | 原因・対処 |
|---|---|
| ウィジェットの定義 (URL など) を更新したら、上部の固定表示が消えた | 2 回再現した。**定義を更新したらレイアウトのイベントも送り直す**と戻る (内容を少し変えて送った)。仕組みは特定していない |
| ウィジェットの HTML を直しても古い挙動のまま | 開いている画面は読み込み済みのページを使い続ける。Element の再読み込みが必要。確実に切り替えるには URL にバージョンのパラメータを付けて定義を更新する (上の行の注意が付く) |
| `http://` のページを埋め込めない | Element が HTTPS なので混在コンテンツになる。ウィジェットも HTTPS で配信する (同じ Caddy から配信した) |

## 利用者に出る確認 (確認済み)

利用者ごとに、初回は 2 段階の承認が要る。

1. **読み込みの確認**: 枠の中に「ウィジェットの追加者 / このウィジェットを使うと、データが <ホスト> と共有される可能性があります」と出る。「続行」を押すまで iframe は読み込まれない。
2. **権限の承認**: ウィジェットが権限を要求すると、ダイアログが出る。
   例: 「このルームに投稿されたメッセージを表示」「あなたとしてメッセージをこのルームに送信」「あなたとしてイベント（m.reaction）をこのルームに送信」。
   「同意」「全て拒否」と、「このウィジェットに関する選択を記憶」のチェックがある。

- 要求する権限を増やすと、もう一度承認ダイアログが出た。
- 新しくログインし直したセッションでも両方の確認が出たが、その都度ウィジェットの URL や要求する権限も変えていたので、
  「同じウィジェットでも端末ごとに承認が要るのか」は切り分けられていない。「記憶」にチェックした場合の挙動も未確認。

## Widget API の最小実装 (確認済み)

ライブラリ (`matrix-widget-api`) を使わず、`postMessage` だけで動いた。メッセージの形は次の 2 種類。

```js
// ウィジェット → Element (要求)。応答は同じ requestId に response が付いて返ってくる
window.parent.postMessage({ api: 'fromWidget', widgetId, requestId, action, data }, '*');

// Element → ウィジェット (要求)。受け取ったメッセージに response を足して送り返す
window.addEventListener('message', (ev) => {
  const m = ev.data;
  if (m.api === 'toWidget' && m.response === undefined)
    window.parent.postMessage({ ...m, response: { /* 応答 */ } }, '*');
});
```

`widgetId` は URL のパラメータ (`$matrix_widget_id` の置き換え結果) から取る。

### Element から届く要求 (`toWidget`)

| action | 意味 | 応答 |
|---|---|---|
| `supported_api_versions` | 対応バージョンの問い合わせ | `{supported_versions: [...]}` |
| `capabilities` | 欲しい権限の問い合わせ。読み込み後に届く | `{capabilities: ["org.matrix.msc2762.send.event:m.room.message", ...]}` |
| `notify_capabilities` | 承認結果の通知。`data.approved` に承認された権限 | `{}` |
| `send_event` | **ルームに流れたイベント**。`data` にイベント全体 (`type` `sender` `content` `event_id` `origin_server_ts`) | `{}` |
| `button_clicked` | モーダル下部のボタンが押された (モーダル側に届く)。`data.id` | `{}` |
| `close_modal` | 開いたモーダルが閉じた (開いた側に届く)。`data` にモーダルが返した値 | `{}` |

### ウィジェットから送る要求 (`fromWidget`)

| action | data | 必要な権限 |
|---|---|---|
| `send_event` | `{type: "m.room.message", content: {...}}` | `org.matrix.msc2762.send.event:m.room.message` |
| `send_event` | `{type: "m.reaction", content: {"m.relates_to": {...}}}` | `org.matrix.msc2762.send.event:m.reaction` |
| `org.matrix.msc2876.read_events` | `{type: "m.room.message", limit: 50}` → `{events: [...]}` | 受信の権限 (下記) |
| `open_modal` | `{type, url, name, buttons: [{id, label, kind}], data}` | なし (権限の要求なしで開けた) |
| `close_modal` | モーダルから呼び出し元へ返す値 (任意のオブジェクト) | — |

- 受信の権限は `org.matrix.msc2762.receive.event:m.room.message`。承認されると、以後ルームに流れた発言が `send_event` で届く。
- テキストメッセージ用に `...:m.room.message#m.text` も併せて要求した (どちらか片方で足りるかは切り分けていない)。
- **ウィジェットが送ったイベントは、操作した利用者本人の発言になる** (ボットの発言ではない)。
- 編集 (`m.replace`) も `m.room.message` として届くので、`m.relates_to` を見て区別する。

## 作ったもの (確認済み)

### 操作パネル (buttons.html)

- **固定のボタン**: 押すと、本人の発言として `!deploy staging` などを投稿する。ボットがそれに応答する。
- **承認待ちの一覧**: ボットの確認メッセージ (「〜にデプロイしますか?」) が流れてくると、「✅ 実行」「❌ 中止」ボタン付きの行を追加する。
  押すとボタンを無効化し、本人の `m.reaction` を送る。ボットが本文を編集すると (`m.replace` が届くと) 行を消す。
- **開き直したときの復元**: 読み込み時に `read_events` で直近 50 件を取り、編集されていない確認メッセージだけを並べ直す。
- **`!popup` で開くモーダル**: 自分が打った `!popup` (または `!form`) を見つけるとモーダルを開く。

### フォーム (form.html)

プルダウン、テキスト欄、日付、ラジオボタン、チェックボックス、複数行テキストを置き、送信すると内容を HTML の表にして本人の発言として投稿する。

### モーダル

- `open_modal` を送ると、画面中央にダイアログが開き、指定した URL が iframe で表示される。
  タイトルの下に「このスクリーンのデータは <ホスト> と共有されます」と出る。
- `buttons` で指定したボタン (`kind: "m.primary"` / `"m.secondary"`) は Element がダイアログ下部に描く。
  押されるとモーダル側に `button_clicked` が届く。
- モーダル側が `close_modal` に値を付けて送ると閉じ、開いた側のウィジェットに `close_modal` として値が届く。
  開いた側がその値をルームに投稿した (モーダル側には送信の権限を要求していない)。
- モーダルの URL でも `$matrix_widget_id` は置き換えられ、`modal_<元の ID>` になった。

## 設計上の注意

- **「自分の発言か」の判定に時刻を使わない**。利用者の PC とサーバの時計がずれると反応しなくなる。イベント ID で重複を防ぐ。
- **URL で受け取るユーザー ID は利用者が書き換えられる**。表示の出し分けには使えるが、権限の判定には使わない。
- **反応するのは、ウィジェットを表示している利用者の画面だけ**。最小化している人、別のルームを見ている人では動かない。
  状態はルームのイベントから作り直せるようにしておく。
- **見た目は自由に変えられる**。背景色を付けてチャット領域と区別した (`buttons.html`)。
  ウィジェット名が出る上の枠と周囲の余白は Element 側の表示で、変えられない。
  Element のテーマ (ダークなど) には自動では追従しない。
- 発言を読む権限を承認させると、そのウィジェットはルームの全発言を読める。信頼できるページだけを設置する。

## iframe の制限 (Element のプログラムから読み取った内容)

稼働中の Element Web のバンドルに次の指定があった。

- 許可する機能: `microphone; camera; encrypted-media; autoplay; display-capture; clipboard-write; clipboard-read;`、全画面表示。
- sandbox: `allow-forms allow-popups allow-popups-to-escape-sandbox ...` (後半は読み取れていない。スクリプトとフォームが動くことは実機で確認)。

一般的な iframe の性質として、Element 本体の画面を書き換える、枠の大きさを自分で変える、といったことはできない (個別には試していない)。

## 未確認

- 最小化したウィジェットを利用者が戻す操作 (「ルームの情報」→「拡張機能」→ ピン留め、のはず)。
- ボットが独自のイベント種別を送り、ウィジェットだけがそれを受けて表示を変える構成 (発言を汚さない更新)。
- ウィジェットが自前のサーバと WebSocket などで通信する構成。
- 身元証明トークン (OpenID) をウィジェットが取得し、サーバ側で本人確認する方法。
- 状態イベントの読み書き、他ルームへの送信、`matrix-widget-api` ライブラリを使った実装。
- モバイルアプリ、デスクトップ版、Element 以外のクライアントでのウィジェットとモーダル。
- 暗号化ルームでのウィジェット。
- 権限レベルの低い利用者がウィジェットを設置・変更できるか。
