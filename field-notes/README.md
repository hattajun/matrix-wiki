---
title: "実挙動ノート 索引"
kind: field-notes
verified_on: "Synapse v1.166.0 + Element Web v1.12.36, 2026-12-01"
---

# 実挙動ノート

Matrix (Synapse + Element Web) を実際に動かして確かめたことの記録。公式ドキュメントの写しではない。

## 検証環境

| 項目 | 値 |
|---|---|
| サーバ | Synapse v1.166.0 (`ghcr.io/element-hq/synapse:v1.166.0`) + PostgreSQL 16。Client-Server API は v1.17 まで対応と応答 |
| クライアント | Element Web v1.12.36 (`ghcr.io/element-hq/element-web:v1.12.36`)、Chromium、日本語表示 |
| 構成 | Docker Compose。Caddy で自己署名 HTTPS、IP 直指定 (`https://192.168.50.153:9443`)、サーバ名 `matrix.test` |
| 連合 | 無効 (他の Matrix サーバとは接続していない) |
| 暗号化 | 検証したルームはすべて暗号化なし (`public_chat`) |
| ボット | Python (標準ライブラリ) と Hubot 3.5.0 + hubot-matrix 2.0.1 + matrix-js-sdk 9.11.0 (Node 22) |
| 検証日 | 2026-12-01 |

## 読み方

- 「確認済み」は上の環境で実際に操作して結果を見たもの。「未確認」は試していないこと、または記憶・推測。
- 確認したクライアントは Element Web だけ。モバイルアプリ (Element X など)、デスクトップ版、他のクライアントは未確認。
  ウィジェットやモーダルは Element の機能で、Matrix の標準仕様ではないものを含む。
- 暗号化 (E2EE) を有効にしたルームでのボット・ウィジェットの動作は未確認。

## ページ一覧

| ページ | 内容 |
|---|---|
| [deployment-docker.md](deployment-docker.md) | Docker での起動、単一オリジン構成、ユーザー作成、つまずいた点 |
| [client-server-api.md](client-server-api.md) | ログイン、ルーム作成、送信、リアクション、編集、取り消し、同期 |
| [message-formatting.md](message-formatting.md) | メッセージに使える HTML、取り除かれる要素、通知カード風の表現 |
| [buttons-polls-reactions.md](buttons-polls-reactions.md) | ボタンの代替 (リアクション)、押した後の無効化、投票 |
| [slash-commands.md](slash-commands.md) | 組み込みコマンド、未登録コマンドの扱い、`!` コマンド |
| [widgets.md](widgets.md) | ウィジェット (iframe 埋め込み)、Widget API、ボタンパネル、フォーム、モーダル |
| [hubot.md](hubot.md) | Hubot での接続、アダプタでできること・できないこと |
| [licensing.md](licensing.md) | 各コンポーネントのライセンス、再配布、有償版との違い |

## Rocket.Chat / Zulip との対応 (調査の出発点)

| やりたいこと | Matrix (Element Web) | 参考: Zulip 13.3 |
|---|---|---|
| メッセージ内のボタン | なし。リアクションで代用 | zform (公式ドキュメントにない) |
| 押した後の無効化 | 本文を編集 + ボットのリアクションを取り消す。「編集済」が付く | ウィジェットは編集不可。削除して投稿し直す |
| 投票 | 標準 (`poll.start` イベント) | `/poll` |
| 独自スラッシュコマンド | 登録不可。未登録の `/xxx` は確認ダイアログ | 登録不可。未登録の `/xxx` はそのまま投稿 |
| フォーム | ウィジェット (自作の Web ページを埋め込む) | なし |
| ポップアップ | ウィジェットからモーダルを開ける。ボットからは開けない | なし |
| 色付き・折りたたみの表現 | HTML の表、色付き文字、`<details>`、ネタバレ | Markdown の表、スポイラー |
| Hubot | `hubot-matrix` (2020 年で更新停止)。Hubot 3 系で動作 | `hubot-zulip` (2020 年で更新停止)。Hubot 3 系で動作 |
| ライセンス | Synapse / Element は AGPL v3 (または商用) | Apache 2.0 |

Zulip 側の詳細は別リポジトリ `zulip-wiki` にある。
