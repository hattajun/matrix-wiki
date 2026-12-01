#!/usr/bin/env python3
"""Matrix の表現を試すための最小ボット (標準ライブラリのみ)。

- `!help` / `!deploy <環境>` / `!poll` / `!card` に応答する ("/deploy" が本文として届いた場合も拾う)
- `!deploy` はリアクション (✅ ❌) をボタン代わりに付け、押されたら本文を編集して、ボットのリアクションを取り消す
環境変数: MATRIX_BASE, MATRIX_USER, MATRIX_PASSWORD, MATRIX_ROOM (ルーム ID)
"""
import html, json, os, ssl, sys, time, urllib.parse, urllib.request

BASE = os.environ["MATRIX_BASE"].rstrip("/")
ROOM = os.environ["MATRIX_ROOM"]
CTX = ssl._create_unverified_context()  # 検証環境は自己署名証明書
TOKEN = None
ME = None


def api(method, path, body=None, timeout=60):
    req = urllib.request.Request(BASE + path, method=method,
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    try:
        with urllib.request.urlopen(req, context=CTX, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        print("API error", method, path.split("?")[0], e.code, e.read().decode()[:300], flush=True)
        return None


def q(s):
    return urllib.parse.quote(s, safe="")


_txn = 0
def send(etype, content):
    global _txn
    _txn += 1
    r = api("PUT", f"/_matrix/client/v3/rooms/{q(ROOM)}/send/{q(etype)}/b{int(time.time()*1000)}-{_txn}", content)
    return r and r["event_id"]


def text(body, html=None):
    c = {"msgtype": "m.text", "body": body}
    if html:
        c.update(format="org.matrix.custom.html", formatted_body=html)
    return send("m.room.message", c)


def edit(event_id, body, html):
    new = {"msgtype": "m.text", "body": body, "format": "org.matrix.custom.html", "formatted_body": html}
    return send("m.room.message", {**new, "body": "* " + body, "m.new_content": new,
                                   "m.relates_to": {"rel_type": "m.replace", "event_id": event_id}})


def react(event_id, key):
    return send("m.reaction", {"m.relates_to": {"rel_type": "m.annotation", "event_id": event_id, "key": key}})


def redact(event_id):
    global _txn
    _txn += 1
    api("PUT", f"/_matrix/client/v3/rooms/{q(ROOM)}/redact/{q(event_id)}/r{int(time.time()*1000)}-{_txn}", {})


pending = {}  # 質問のイベント ID -> {"env":..., "reactions":[ボットが付けたリアクションのイベント ID]}


def on_command(sender, name, arg):
    who = sender.split(":")[0].lstrip("@")
    if name == "help":
        text("使えるコマンド: !deploy <環境> / !poll / !card / !help",
             "使えるコマンド:<ul><li><code>!deploy &lt;環境&gt;</code> リアクションをボタン代わりにした確認</li>"
             "<li><code>!poll</code> 投票</li><li><code>!card</code> 通知カード風の書式</li></ul>"
             "フォームはルーム上部のウィジェット「デプロイ申請フォーム」。")
    elif name == "deploy":
        if not arg:
            text("使い方: !deploy <環境>")
            return
        eid = text(f"{arg} にデプロイしますか? ✅ 実行 / ❌ 中止 (リアクションを押してください)",
                   f"<b>🚀 <code>{html.escape(arg)}</code> にデプロイしますか?</b><br>✅ 実行 / ❌ 中止 — 下のリアクションを押してください (依頼: {who})")
        if eid:
            pending[eid] = {"env": arg, "reactions": [react(eid, "✅"), react(eid, "❌")]}
    elif name == "poll":
        answers = [("a1", "今週金曜"), ("a2", "来週月曜"), ("a3", "延期")]
        question = "次のリリース日は?"
        send("org.matrix.msc3381.poll.start", {
            "org.matrix.msc3381.poll.start": {
                "question": {"org.matrix.msc1767.text": question},
                "kind": "org.matrix.msc3381.poll.disclosed", "max_selections": 1,
                "answers": [{"id": i, "org.matrix.msc1767.text": t} for i, t in answers]},
            "org.matrix.msc1767.text": question + "\n" + "\n".join(f"{n+1}. {t}" for n, (_, t) in enumerate(answers))})
    elif name == "card":
        text("デプロイ結果: production 成功",
             "<blockquote><h4>✅ デプロイ成功</h4>"
             "<table><tr><th>環境</th><th>バージョン</th><th>所要時間</th></tr>"
             "<tr><td>production</td><td><code>v1.2.3</code></td><td>3m 12s</td></tr></table>"
             "<p><font data-mx-color=\"#008000\">■ build</font> <font data-mx-color=\"#008000\">■ test</font> "
             "<font data-mx-color=\"#cc0000\">■ lint (警告 2 件)</font></p>"
             "<details><summary>ログを表示</summary><pre><code>step 1/3 build ... ok\nstep 2/3 test ... ok\nstep 3/3 deploy ... ok</code></pre></details>"
             "<p><a href=\"https://example.com/builds/123\">ビルド詳細を開く</a> · 秘密の値: <span data-mx-spoiler>hunter2</span></p></blockquote>")


def on_event(ev):
    sender, etype, c = ev.get("sender"), ev.get("type"), ev.get("content", {})
    if sender == ME:
        return
    if etype == "m.room.message" and "m.new_content" not in c:
        body = (c.get("body") or "").strip()
        if body[:1] in "!/" and len(body) > 1:
            name, _, arg = body[1:].partition(" ")
            print("command", sender, name, arg, flush=True)
            on_command(sender, name.lower(), arg.strip())
    elif etype == "m.reaction":
        rel = c.get("m.relates_to", {})
        p = pending.get(rel.get("event_id"))
        if p and rel.get("key") in ("✅", "❌"):
            del pending[rel["event_id"]]
            who = sender.split(":")[0].lstrip("@")
            ok = rel["key"] == "✅"
            msg = (f"🚀 {p['env']} へのデプロイを開始しました (承認: {who})" if ok
                   else f"🛑 {p['env']} へのデプロイは中止されました (中止: {who})")
            edit(rel["event_id"], msg, f"<b>{html.escape(msg)}</b><br><del>✅ 実行 / ❌ 中止</del> — 受付済み")
            for r in p["reactions"]:      # ボットが付けたリアクションを取り消して「ボタン」を消す
                if r:
                    redact(r)
            print("reaction", sender, rel["key"], flush=True)
    elif etype in ("org.matrix.msc3381.poll.response", "m.poll.response"):
        print("poll response", sender, json.dumps(c, ensure_ascii=False)[:200], flush=True)


def main():
    global TOKEN, ME
    r = api("POST", "/_matrix/client/v3/login", {
        "type": "m.login.password", "password": os.environ["MATRIX_PASSWORD"],
        "identifier": {"type": "m.id.user", "user": os.environ["MATRIX_USER"]}})
    TOKEN, ME = r["access_token"], r["user_id"]
    api("POST", f"/_matrix/client/v3/join/{q(ROOM)}", {})
    filt = q(json.dumps({"room": {"rooms": [ROOM], "timeline": {"limit": 1}}, "presence": {"types": []}}))
    since = api("GET", f"/_matrix/client/v3/sync?filter={filt}&timeout=0")["next_batch"]  # 過去分は読み飛ばす
    print("bot ready as", ME, flush=True)
    while True:
        try:
            s = api("GET", f"/_matrix/client/v3/sync?filter={filt}&since={q(since)}&timeout=30000", timeout=45)
            if not s:
                time.sleep(3)
                continue
            since = s["next_batch"]
            for ev in s.get("rooms", {}).get("join", {}).get(ROOM, {}).get("timeline", {}).get("events", []):
                on_event(ev)
        except Exception as e:  # noqa: BLE001
            print("sync error", e, flush=True)
            time.sleep(3)


if __name__ == "__main__":
    sys.exit(main())
