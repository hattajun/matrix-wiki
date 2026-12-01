#!/bin/sh
# 検証用のルームを作り、ウィジェット (操作パネルとフォーム) を設置する。
# 前提: ユーザー admin / alice / hubot が登録済み (register_new_matrix_user)。curl と python3 が必要。
# 使い方: MATRIX_BASE=https://<host>:9443 ADMIN_PASSWORD=... ALICE_PASSWORD=... HUBOT_PASSWORD=... sh setup-room.sh
# 自己署名証明書のサーバ向けに curl -k を使っている (検証用)。
set -eu
B="${MATRIX_BASE:-https://192.168.50.153:9443}"
SERVER_NAME="${MATRIX_SERVER_NAME:-matrix.test}"

login() {   # $1=ユーザー名 $2=パスワード → アクセストークン
  curl -sk "$B/_matrix/client/v3/login" \
    -d "{\"type\":\"m.login.password\",\"identifier\":{\"type\":\"m.id.user\",\"user\":\"$1\"},\"password\":\"$2\"}" \
    | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])'
}
enc() { python3 -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1],safe=""))' "$1"; }

TA=$(login admin "$ADMIN_PASSWORD")
ROOM=$(curl -sk -H "Authorization: Bearer $TA" "$B/_matrix/client/v3/createRoom" -d "{
  \"name\":\"表現テスト\",\"room_alias_name\":\"demo\",\"preset\":\"public_chat\",
  \"topic\":\"ボタン・スラッシュコマンド・フォームの検証\",
  \"invite\":[\"@alice:$SERVER_NAME\",\"@hubot:$SERVER_NAME\"]}" \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["room_id"])')
E=$(enc "$ROOM")
echo "room: $ROOM"

for u in alice hubot; do
  pw=$(eval echo "\$$(echo $u | tr a-z A-Z)_PASSWORD")
  curl -sk -H "Authorization: Bearer $(login $u "$pw")" -X POST "$B/_matrix/client/v3/join/$E" -d '{}' -o /dev/null -w "$u join %{http_code}\n"
done

state() {   # $1=イベント種別/state_key $2=内容
  curl -sk -H "Authorization: Bearer $TA" -X PUT "$B/_matrix/client/v3/rooms/$E/state/$1" -d "$2" -o /dev/null -w "$1 %{http_code}\n"
}
# ウィジェットの定義。$matrix_widget_id と $matrix_user_id は Element が実際の値に置き換える
state "im.vector.modular.widgets/actions" "{\"type\":\"m.custom\",\"id\":\"actions\",\"name\":\"操作パネル\",
  \"url\":\"$B/widgets/buttons.html?widgetId=\$matrix_widget_id&userId=\$matrix_user_id\",
  \"creatorUserId\":\"@admin:$SERVER_NAME\",\"data\":{}}"
state "im.vector.modular.widgets/deployform" "{\"type\":\"m.custom\",\"id\":\"deployform\",\"name\":\"デプロイ申請フォーム\",
  \"url\":\"$B/widgets/form.html?widgetId=\$matrix_widget_id\",
  \"creatorUserId\":\"@admin:$SERVER_NAME\",\"data\":{}}"
# レイアウト。ウィジェットの定義を更新したら、これも送り直す (送り直さないと上部の固定表示が外れた)
state "io.element.widgets.layout/" '{"widgets":{"actions":{"container":"top","index":0,"width":100,"height":30},"deployform":{"container":"right"}}}'

echo "MATRIX_ROOM=$ROOM   # bot.py を使う場合は .env に追記する"
