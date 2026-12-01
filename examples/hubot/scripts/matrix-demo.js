// Matrix の表現を Hubot (3.5.0 + hubot-matrix 2.0.1) から試す。bot/bot.py と同じコマンド。
// res.send() は m.notice のプレーンテキストしか送れないので、HTML・リアクション・編集・投票は
// アダプタが持つ matrix-js-sdk のクライアント (robot.adapter.client) を直接使う。
const esc = (s) => String(s).replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
const short = (userId) => userId.split(':')[0].replace(/^@/, '');

module.exports = (robot) => {
  const client = () => robot.adapter.client;
  const html = (room, body, formatted) => client().sendEvent(room, 'm.room.message',
    { msgtype: 'm.text', body, format: 'org.matrix.custom.html', formatted_body: formatted }, '');
  const react = (room, eventId, key) => client().sendEvent(room, 'm.reaction',
    { 'm.relates_to': { rel_type: 'm.annotation', event_id: eventId, key } }, '');

  const pending = new Map(); // 質問のイベント ID -> { env, reactions: [ボットが付けたリアクションのイベント ID] }

  robot.hear(/^[!\/]help$/i, (res) => html(res.message.room,
    '使えるコマンド: !deploy <環境> / !poll / !card / !help',
    '<b>Hubot</b> で使えるコマンド:<ul><li><code>!deploy &lt;環境&gt;</code> リアクションをボタン代わりにした確認</li>'
    + '<li><code>!poll</code> 投票</li><li><code>!card</code> 通知カード風の書式</li><li><code>!ping</code> res.send の素の応答</li>'
    + '<li><code>!popup</code> 申請フォームのポップアップを開く (上部のウィジェットが反応する。Hubot は関与しない)</li></ul>'));

  // アダプタ標準の送信。m.notice のプレーンテキストになる
  robot.hear(/^[!\/]ping$/i, (res) => res.send('PONG (res.send は **書式なし** の通知として届く)'));

  robot.hear(/^[!\/]deploy(?:\s+(.+))?$/i, async (res) => {
    const room = res.message.room;
    const env = (res.match[1] || '').trim();
    if (!env) { res.send('使い方: !deploy <環境>'); return; }
    const who = short(res.message.user.id);
    const sent = await html(room, `${env} にデプロイしますか? ✅ 実行 / ❌ 中止 (リアクションを押してください)`,
      `<b>🚀 <code>${esc(env)}</code> にデプロイしますか?</b><br>✅ 実行 / ❌ 中止 — 下のリアクションを押してください (依頼: ${esc(who)})`);
    const r1 = await react(room, sent.event_id, '✅');
    const r2 = await react(room, sent.event_id, '❌');
    pending.set(sent.event_id, { env, reactions: [r1.event_id, r2.event_id] });
  });

  robot.hear(/^[!\/]poll$/i, (res) => {
    const question = '次のリリース日は?';
    const answers = [['a1', '今週金曜'], ['a2', '来週月曜'], ['a3', '延期']];
    client().sendEvent(res.message.room, 'org.matrix.msc3381.poll.start', {
      'org.matrix.msc3381.poll.start': {
        question: { 'org.matrix.msc1767.text': question },
        kind: 'org.matrix.msc3381.poll.disclosed', max_selections: 1,
        answers: answers.map(([id, t]) => ({ id, 'org.matrix.msc1767.text': t })),
      },
      'org.matrix.msc1767.text': question + '\n' + answers.map(([, t], i) => `${i + 1}. ${t}`).join('\n'),
    }, '');
  });

  robot.hear(/^[!\/]card$/i, (res) => html(res.message.room, 'デプロイ結果: production 成功',
    '<blockquote><h4>✅ デプロイ成功 (Hubot)</h4>'
    + '<table><tr><th>環境</th><th>バージョン</th><th>所要時間</th></tr>'
    + '<tr><td>production</td><td><code>v1.2.3</code></td><td>3m 12s</td></tr></table>'
    + '<p><font data-mx-color="#008000">■ build</font> <font data-mx-color="#008000">■ test</font> '
    + '<font data-mx-color="#cc0000">■ lint (警告 2 件)</font></p>'
    + '<details><summary>ログを表示</summary><pre><code>step 1/3 build ... ok\nstep 2/3 test ... ok\nstep 3/3 deploy ... ok</code></pre></details>'
    + '<p><a href="https://example.com/builds/123">ビルド詳細を開く</a> · 秘密の値: <span data-mx-spoiler>hunter2</span></p></blockquote>'));

  // リアクションは Hubot のメッセージとしては届かないので、SDK のイベントを直接聞く
  // スクリプトはアダプタの接続後に読み込まれる ('connected' は既に発火済み) ので、その場で登録する
  const attach = () => {
    const me = client().getUserId();
    client().on('Room.timeline', async (event, room, toStartOfTimeline) => {
      if (toStartOfTimeline) return;
      const sender = event.getSender();
      if (sender === me) return;
      if (event.getType() === 'm.reaction') {
        const rel = (event.getContent() || {})['m.relates_to'] || {};
        const p = pending.get(rel.event_id);
        if (!p || !['✅', '❌'].includes(rel.key)) return;
        pending.delete(rel.event_id);   // 最初の 1 回だけ受け付ける
        const msg = rel.key === '✅'
          ? `🚀 ${p.env} へのデプロイを開始しました (承認: ${short(sender)})`
          : `🛑 ${p.env} へのデプロイは中止されました (中止: ${short(sender)})`;
        const content = { msgtype: 'm.text', body: msg, format: 'org.matrix.custom.html',
          formatted_body: `<b>${esc(msg)}</b><br><del>✅ 実行 / ❌ 中止</del> — 受付済み` };
        await client().sendEvent(room.roomId, 'm.room.message', { ...content, body: '* ' + msg,
          'm.new_content': content, 'm.relates_to': { rel_type: 'm.replace', event_id: rel.event_id } }, '');
        for (const id of p.reactions) await client().redactEvent(room.roomId, id);  // ボットのリアクションを取り消す
        robot.logger.info(`reaction ${rel.key} by ${sender}`);
      } else if (event.getType() === 'org.matrix.msc3381.poll.response') {
        robot.logger.info(`poll response by ${sender}: ${JSON.stringify(event.getContent()['org.matrix.msc3381.poll.response'])}`);
      }
    });
  };
  if (robot.adapter.client) attach(); else robot.adapter.on('connected', attach);
};
