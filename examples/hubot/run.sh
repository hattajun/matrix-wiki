#!/bin/sh
# Hubot を Matrix アダプタで起動する。先に `npm install --legacy-peer-deps` を実行しておく。
# 必要な環境変数: HUBOT_PASSWORD (ボット用ユーザーのパスワード)
cd "$(dirname "$0")" || exit 1
export PATH="$PWD/node_modules/.bin:$PATH"            # bin/hubot が coffee コマンドを要求する
export HUBOT_MATRIX_HOST_SERVER="${MATRIX_BASE:-https://192.168.50.153:9443}"
export HUBOT_MATRIX_USER="${HUBOT_MATRIX_USER:-hubot}"
export HUBOT_MATRIX_PASSWORD="${HUBOT_PASSWORD:?HUBOT_PASSWORD を設定してください}"
export PORT="${PORT:-8098}"                           # Hubot 内蔵の HTTP サーバ (既定 8080 と競合する場合に変える)
# 自己署名証明書のサーバでは、発行元のルート証明書を渡す
[ -n "$MATRIX_CA_CERT" ] && export NODE_EXTRA_CA_CERTS="$MATRIX_CA_CERT"
exec hubot -a matrix -n hubot
