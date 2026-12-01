---
title: "Docker での起動 (実挙動ノート)"
kind: field-notes
verified_on: "Synapse v1.166.0 + Element Web v1.12.36 + Caddy 2 + PostgreSQL 16, 2026-12-01"
---

# Docker での起動

動いた設定の実物: [examples/docker/](../examples/docker/)。

Synapse の README は Element Server Suite (Kubernetes 向け) を公式の導入手段とし、Docker 単体は「スタンドアロン導入」の扱い。
以下は検証用の最小構成で、本番向けの構成ではない。

## 構成 (確認済み)

```
ブラウザ ──HTTPS──> Caddy :9443 ──┬─ /_matrix/*  /_synapse/* ──> synapse:8008
                                  ├─ /widgets/*               ──> 静的ファイル (自作ウィジェット)
                                  └─ それ以外                 ──> element:80
                     synapse ──> db (PostgreSQL)
```

- **Element と Synapse の API を同じオリジンで出す**。自己署名証明書の承認が 1 回で済む。
  別ポートに分けると、利用者が API 側の URL も一度開いて証明書を承認しないと Element が接続できない。
- **HTTPS は必須と考える**。Element Web は暗号化機能のためにセキュアコンテキストを要求する (HTTP + LAN の IP では試していない)。
- サーバ名 (`server_name`) はユーザー ID の `@user:<ここ>` になる値で、接続先 URL と一致している必要はない。
  連合を使わないなら名前解決できなくてよい (`matrix.test` で動いた)。**後から変更できない**ので本番では最初に決める。

## 手順 (確認済み)

```bash
# 1. 設定ファイルを生成 (homeserver.yaml、署名鍵、ログ設定が ./synapse にできる)
docker run --rm -v "$PWD/synapse:/data" \
  -e SYNAPSE_SERVER_NAME=matrix.test -e SYNAPSE_REPORT_STATS=no -e UID=$(id -u) -e GID=$(id -g) \
  ghcr.io/element-hq/synapse:v1.166.0 generate

# 2. homeserver.yaml を編集 (examples/docker/homeserver-additions.yaml の内容)
# 3. .env に POSTGRES_PASSWORD を書いて起動
docker compose up -d

# 4. ユーザーを作る (自己登録は無効のまま。-a で管理者)
docker compose exec synapse register_new_matrix_user -c /data/homeserver.yaml \
  -u admin -p '<パスワード>' -a http://localhost:8008
docker compose exec synapse register_new_matrix_user -c /data/homeserver.yaml \
  -u alice -p '<パスワード>' --no-admin http://localhost:8008
```

確認用のエンドポイント (認証不要):

```bash
curl -sk https://<host>:9443/_matrix/client/versions      # 対応する API バージョン
curl -sk https://<host>:9443/_synapse/admin/v1/server_version
```

## 設定の要点 (確認済み)

- **PostgreSQL は C ロケールで初期化する**: `POSTGRES_INITDB_ARGS: "--encoding=UTF8 --lc-collate=C --lc-ctype=C"`。
  `homeserver.yaml` の `database` を `psycopg2` に書き換える (生成直後は sqlite3)。
- **連合を使わない場合**: `trusted_key_servers: []` と `federation_domain_whitelist: []`。
  生成直後は `trusted_key_servers` に `matrix.org` が入っている。
- **Element の接続先**: `element-config.json` の `default_server_config` で固定し、`disable_custom_urls: true` にした。
  Element Web のイメージは `/app/config.json` を読む。コンテナ内のポートは 80。
- Caddy の `tls internal` は IP アドレス宛ての証明書も発行する。`default_sni` に IP を指定した。

## つまずいた点 (すべて確認済み)

| 症状 | 原因 | 対処 |
|---|---|---|
| ログイン API が `M_LIMIT_EXCEEDED` (`Too Many Requests`, `retry_after_ms`)。Element のログイン画面にも同じエラー | 同じ IP・同じアカウントからの短時間のログインが回数制限に掛かった (スクリプトで毎回ログインしていた) | 検証環境では `rc_login` を緩めた。本来はアクセストークンを保存して使い回す |
| Caddy の設定変更直後に API が失敗する (`curl` が HTTP 000、スクリプトが JSON を読めない) | `docker compose up -d caddy` の再作成直後で、まだ待ち受けていなかった | 200 が返るまで待ってから続ける |
| Element にログインすると「Failed to load service worker」の警告 | 自己署名証明書ではブラウザが service worker を登録できない (と見ている) | 警告を閉じれば使える。添付画像などが表示されない可能性がある (未確認)。発行元のルート証明書を閲覧側に信頼させれば解消する見込み |
| ログインのたびに「このセッションを認証」の通知 | 暗号化用のセッション確認 | 「後で」で閉じられる |
| Synapse 起動ログに `Failed to listen on 0.0.0.0 ... continuing because listening on [::]` | IPv6 側で待ち受けできているための警告 | 無視してよかった |

Caddy のルート証明書は次で取り出せる (Node のボットに `NODE_EXTRA_CA_CERTS` で渡すのにも使う):

```bash
docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt ./caddy-root.crt
```

## 未確認

- 正式な証明書とドメイン名での構成、`.well-known` による委任、連合。
- Element Server Suite (Helm) での導入、Matrix Authentication Service、SSO。
- バックアップ、アップグレード、ワーカー構成、メディアの保存先。
- service worker の警告が実際に添付ファイルの表示へ与える影響。
