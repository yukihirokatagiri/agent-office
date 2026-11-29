'use strict';
/*
 * Live mode of the office screen. The relay appends this script to
 * prototype/index.html; opened as a file, the prototype stays a simulation.
 *
 * Records from agent-cluster decide: how many desks there are, who is at work,
 * the sticky notes, the numbers and the event list. Walking people, speech
 * bubbles, the cat, cars and breaks are decoration. Developers mutter lines
 * from prototype/dev-mutters.js; they are not about the real job. Records are
 * drawn as dark tags, speech as white bubbles.
 */
(() => {
  const KIND = { workspace: '作業場所の確認', review: 'レビュー', diff_review: '差分レビュー', compose: 'テスト実行', inference: 'ローカル推論', node: 'ノード' };
  const STATUS = { pending: '待ち', running: '作業中', deferred: '延期', succeeded: '完了', failed: '失敗', expired: '時間切れ', cancelled: '取り消し', blocked: '前の工程で停止', waiting: '前の工程待ち', online: '接続', offline: '切断' };
  const COLUMNS = ['待ち', '作業中', '完了', '停止'];
  const COLUMN = { pending: 0, deferred: 0, waiting: 0, running: 1, succeeded: 2, failed: 3, expired: 3, cancelled: 3, blocked: 3 };
  const COLORS = ['#fff3a0', '#bfe0ff', '#c9f0c9', '#ffc7b8'];
  const kindName = k => KIND[k] || `${k}（不明な種類）`;
  const statusName = s => STATUS[s] || `${s}（不明）`;
  const shortId = id => String(id).slice(0, 8);
  const clockText = t => new Date(t).toLocaleTimeString('ja-JP', { hour12: false });
  const NOON = 11 * 60; // the office always shows working hours; real time is in the header

  let lastDesk = '', attention = [], data = null, problem = '接続を待っています', nodes = [], jobs = [], before = new Map(), first = true, shape = '';

  /* ---------- stop the parts of the simulation that would look like records ---------- */
  const simulatedDraw = draw, simulatedReset = reset, showBanner = banner;
  autopilot = () => {};
  valueWork = () => {};
  startStandup = () => {};
  startReview = () => {};
  startSprint = () => {};
  banner = () => {};
  renderEvents = () => {}; // the simulated events panel is hidden
  render = () => {};
  /* departments mutter about their own day in whole sentences */
  const DEPT_LINES = {
    事業責任者: ['来期の話、早めにまとめたいな', '役員会の資料、もう少し短くしよう', '現場の声も聞いておきたいな'],
    営業: ['午後の訪問、資料を確認しておこう', '先方にお礼の連絡をしなきゃ', '見積もり、今日中に出したいな'],
    マーケ: ['次のセミナー、題名を考え直そう', 'この前の記事、よく読まれてたな', '写真、差し替えようかな'],
    サクセス: ['あのお客様、その後どうかな', '定例の議題を整理しておこう', '手順書があると喜ばれそう'],
    サポート: ['返信、もう少しやわらかい言い方にしよう', 'よくある質問に足しておこう', '引き継ぎのメモを書かなきゃ'],
    人事: ['面接の日程、調整しないと', '研修の準備を始めよう', '新しく来る人の席、どこにしよう'],
    経理: ['締め日が近いな', '領収書、まだ出てないのがあるな', 'もう一度、数字を確認しよう'],
    法務: ['この条文、言い回しを確認しよう', '契約書の期限、見ておかないと', '念のため前例を調べよう'],
    運用: ['端末の更新、予定を立てよう', '備品の在庫を確認しておこう', '忘れないうちに記録しておこう'],
  };
  workMutter = w => {
    if (holders.includes(w) && DEPT_LINES[w.role]) return any(DEPT_LINES[w.role]);
    return workers.includes(w) ? any(DEV_MUTTERS) : monologue();
  };
  tickDay = () => { S.min = NOON; S.fast = false; S.standupDay = S.day; S.rain = 0; };
  /* every other desk first, so the labels of neighbouring nodes do not overlap */
  shuffleDesks = () => {
    const apart = i => ((i % 6) + Math.floor(i / 6)) % 2;
    S.deskAt = [...R.desks.keys()].sort((a, b) => apart(a) - apart(b) || a - b).slice(0, PEOPLE + 3);
    S.deskDay = S.day;
  };

  /* one developer per node; the room has three teams, so at least three desks */
  function build(count) {
    const n = Math.max(3, count);
    review = null;
    SIZES = [0, 1, 2].map(t => Math.floor(n / 3) + (t < n % 3 ? 1 : 0));
    PEOPLE = n;
    simulatedReset();
    S.items = []; S.asks = []; S.shelf = []; S.phase = 'work'; S.min = NOON; S.standupDay = S.day;
    for (const w of workers) {
      const [x, y] = seatOf(w.i);
      Object.assign(w, { x, y, hidden: w.i >= count, sit: true, away: false, steps: [], item: null, say: null });
    }
    renderBoard();
  }

  /*
   * A sprint review is staged once all work has ended: nothing is running or
   * pending and no request has steps left. The developers of the finished jobs
   * present one after another. What is announced comes from the records (kind,
   * ID, node); gathering and applause are decoration, nothing is accepted.
   * Deferred jobs are not waited for: they can be hours away.
   */
  let review = null, finished = [], failures = 0;
  // set directly: the prototype's speak() rewords phrases such as いいね into 賛成
  const tell = (who, text) => { who.say = { text, t: Math.max(2, text.length * 0.1), alert: false, mood: true, talk: true }; };
  /* what a listener answers to a completion report, and the presenter's thanks */
  const REPLY = {
    workspace: [['確認、おつかれさまでした', 'ありがとうございます'], ['作業場所が確認できて助かります', 'どういたしまして']],
    review: [['レビュー、おつかれさまでした', 'ありがとうございます'], ['レビュー、助かりました', 'お役に立てて何よりです']],
    diff_review: [['差分の確認、おつかれさまでした', 'ありがとうございます'], ['見てもらえて助かりました', 'どういたしまして']],
    compose: [['テストの実行、おつかれさまでした', 'ありがとうございます'], ['実行ありがとうございます', 'どういたしまして']],
    inference: [['推論の実行、おつかれさまでした', 'ありがとうございます'], ['待っていました、ありがとう', 'お待たせしました']],
  };
  const OTHER_REPLY = [['おつかれさまでした', 'ありがとうございます'], ['完了ですね、ありがとう', 'どういたしまして']];

  /* one listener answers the report, then the presenter thanks them */
  function answer(presenter, kind) {
    const room = [...workers, ...pos].filter(o => o !== presenter && o.reviewing && !o.hidden);
    if (!room.length || !review) return;
    const listener = room.find(o => o.mode !== 'show') || room[0];
    const [reply, thanks] = (REPLY[kind] || OTHER_REPLY)[review.spoken % 2];
    review.reply = { listener, presenter, reply, thanks, at: S.clock + 1.6, thanked: false };
  }
  function talkBack() {
    const r = review && review.reply;
    if (!r) return;
    if (r.at && S.clock >= r.at) { tell(r.listener, r.reply); r.listener.cheer = 1.2; r.at = 0; r.thanksAt = S.clock + 2; }
    else if (r.thanksAt && S.clock >= r.thanksAt) { tell(r.presenter, r.thanks); review.reply = null; }
  }
  const attend = (who, steps) => {
    leave(who);
    who.reviewing = true; who.onBreak = false; who.calling = false; who.say = null;
    // the prototype's breaks pull free people into chats and ping-pong; this
    // placeholder keeps those from replacing the steps of someone in the review
    who.item = { id: '', title: '', state: 'review' };
    who.chat = null;
    // afterwards `assign` sends a developer with a job back to the desk
    who.steps = [...steps, act(o => { o.reviewing = false; o.item = null; leave(o); })];
  };
  const over = () => !review;

  const workLeft = () =>
    jobs.some(j => j.status === 'running' || j.status === 'pending') ||
    runsOf().some(run => !run.finished_at && !Object.values(run.states || {}).includes('deferred'));

  function present(done) {
    const t = R.table, shown = done.slice(0, 5);
    const lines = shown.map(job => ({ job, text: `${kindName(job.kind)} #${shortId(job.id)}（${nodeName(job.node_id)}）が完了しました` }));
    // `spoken` orders the talks however long each walk to the table takes
    review = { until: S.clock + 60, spoken: 0 };
    showBanner(`すべてのジョブが終了（完了 ${done.length} 件${failures ? `・失敗 ${failures} 件` : ''}）→ スプリントレビューを開催中`);
    const presenters = new Map();
    for (const { job, text } of lines) {
      const i = nodes.findIndex(n => n.id === job.node_id);
      const who = workers[i] && !workers[i].hidden ? workers[i] : me;
      presenters.set(who, [...(presenters.get(who) || []), { text, kind: job.kind }]);
    }
    let turn = 0;
    const last = lines.length, exchange = 5.5; // report, reply, thanks
    [...presenters].forEach(([who, texts], k) => {
      const first = turn, myTurn = () => !review || review.spoken >= first;
      turn += texts.length;
      attend(who, [
        walk(t.x - 0.4 + (k % 3) * 0.7, t.y - 0.6), act(o => { o.mode = 'show'; o.away = false; }),
        myTurn,
        ...texts.flatMap(({ text, kind }) => [act(o => { tell(o, text); answer(o, kind); }), wait(exchange), act(() => {
          if (!review) return;
          review.spoken += 1;
          // everyone has spoken: a moment of applause, then back to work
          if (review.spoken === last) review.until = S.clock + 4;
        })]),
        act(o => { o.cheer = 1.6; burst(t.x + t.w / 2, t.y + 0.6, 16); if (first + texts.length === last) confetti(); }), over,
      ]);
    });
    // listeners only gather; they speak when a report is theirs to answer
    [...workers, ...pos].filter(o => !presenters.has(o) && !o.hidden && !o.calling).slice(0, 8).forEach((o, k) => attend(o, [
      walk(t.x + k % 4 * 0.9, t.y + 1.5 + Math.floor(k / 4) * 0.8), act(w => { w.away = true; }), over,
    ]));
  }

  function runReview() {
    talkBack();
    if (review && S.clock > review.until) {
      review = null;
      // also releases anyone whose steps were replaced during the review
      for (const o of [...workers, ...pos]) if (o.reviewing) Object.assign(o, { reviewing: false, item: null, steps: [] });
    }
    if (!review && finished.length && !workLeft()) {
      present(finished);
      finished = [];
      failures = 0;
    }
  }

  /*
   * Developers may take a break while their job runs: it is decoration, the
   * job goes on. The tag above the desk keeps showing the record.
   */
  const backToDesk = w => [walk(...seatOf(w.i)), act(o => { o.sit = true; o.away = false; o.flip = false; o.onBreak = false; })];
  const nextBreak = () => S.clock + 12 + Math.random() * 25;
  const rest = (o, plan) => { leave(o); o.onBreak = true; o.say = null; o.steps = [...plan, act(leave), ...backToDesk(o)]; };
  function takeBreak(w) {
    const kind = any(['coffee', 'nap', 'pong', 'relax']);
    if (kind === 'pong') {
      const playing = workers.some(o => o.mode === 'pong');
      const mate = !playing && workers.find(o => o !== w && !o.hidden && !o.onBreak && !o.reviewing && !o.calling);
      if (mate) {
        const play = (o, k) => [walk(...pongEnd(k)), act(p => { p.mode = 'pong'; p.sit = false; p.away = false; p.flip = k === 1; }), wait(10)];
        rest(w, play(w, 0));
        rest(mate, play(mate, 1));
        return;
      }
    }
    const plan = (kind === 'nap' && lieDown(w)) || (kind === 'relax' && relax(w)) || null;
    if (plan) rest(w, kind === 'nap' ? [...plan, wait(7)] : plan);
    else rest(w, breakSteps(w, 'coffee'));
  }

  /*
   * While a permission is awaited, one developer comes to the front of the
   * project room, where no record tag covers them, and calls you from there
   * until it is answered.
   */
  const callSpot = () => [3.6, R.Wy - 0.9];
  function runCaller() {
    let caller = workers.find(w => w.calling);
    if (!attention.length) {
      if (caller) Object.assign(caller, { calling: false, item: null, steps: [], say: null });
      return;
    }
    if (caller) return;
    const free = workers.filter(w => !w.hidden && !w.gone && !w.reviewing);
    caller = free.find(w => !(nodes[w.i] && nodes[w.i].job)) || free[0];
    if (!caller) return;
    leave(caller);
    // the placeholder keeps the prototype's chats and games from taking them away
    Object.assign(caller, { calling: true, onBreak: false, say: null, chat: null, item: { id: '', title: '', state: 'ask' } });
    caller.steps = [
      walk(...callSpot()), act(o => { o.sit = false; o.away = false; o.moving = false; o.flip = false; }),
      () => false, // wait here until the permission is answered
    ];
  }

  /* the running job of a node puts its developer at the desk */
  assign = () => {
    runReview();
    runCaller();
    for (const w of workers) {
      const node = nodes[w.i];
      if (!node || !node.online) {
        // a lost node ends whatever the developer was staging
        Object.assign(w, { hidden: true, gone: false, reviewing: false, calling: false, onBreak: false, steps: [], item: null, say: null });
        continue;
      }
      if (w.gone) continue; // out on an errand; the outing brings them back
      if (w.hidden) { const [x, y] = seatOf(w.i); Object.assign(w, { x, y, hidden: false, sit: true, steps: [] }); }
      if (w.reviewing || w.calling) continue; // in the review, or waiting at your desk
      if (node.job) {
        if (w.item && w.item.jobId === node.job.id && !w.onBreak && !w.steps.length && S.clock >= w.breakAt) {
          w.breakAt = nextBreak();
          takeBreak(w);
        }
        if (!w.item || w.item.jobId !== node.job.id) {
          w.onBreak = false;
          w.breakAt = nextBreak();
          leave(w);
          w.item = { jobId: node.job.id, id: `#${shortId(node.job.id)}`, title: kindName(node.job.kind), state: 'doing' };
          w.steps = [walk(...seatOf(w.i)), act(o => { o.sit = true; o.away = false; o.flip = false; })];
        }
      } else {
        w.item = null;
        w.onBreak = false;
        if (!w.steps.length) w.steps = breakSteps(w);
      }
    }
  };

  /* ---------- news worth interrupting for: failures, lost nodes, permission waits ---------- */
  const KEEP_ALERT = 10 * 60 * 1000;
  let alerts = [], sound = null, wasOnline = new Map(), asked = new Set();

  function beep() {
    if (!sound) return;
    const tone = sound.createOscillator(), volume = sound.createGain();
    tone.frequency.value = 880;
    volume.gain.value = 0.08;
    tone.connect(volume);
    volume.connect(sound.destination);
    tone.start();
    tone.stop(sound.currentTime + 0.18);
  }
  function notify(text) {
    if (!sound) return; // sound and desktop notices are off until the button is pressed
    beep();
    if (window.Notification && Notification.permission === 'granted') new Notification('agent-office', { body: text });
  }
  function raise(key, text) {
    if (alerts.some(a => a.key === key)) return;
    alerts.unshift({ key, text, at: Date.now() });
    alerts = alerts.slice(0, 6);
    notify(text);
  }
  const liveAlerts = () => (alerts = alerts.filter(a => Date.now() - a.at < KEEP_ALERT));

  /* ---------- today, from the records this screen has received ---------- */
  const TALLY_KEY = 'agent-office:tally';
  const today = () => new Date().toLocaleDateString('ja-JP');
  let tally = { day: today(), jobs: {} };
  try {
    const saved = JSON.parse(localStorage.getItem(TALLY_KEY));
    if (saved && saved.day === tally.day) tally = saved;
  } catch { /* the count simply starts again */ }
  function count(events) {
    if (tally.day !== today()) tally = { day: today(), jobs: {} };
    for (const e of events)
      if (e.job_id && ['succeeded', 'failed', 'expired', 'cancelled'].includes(e.status) && new Date(e.occurred_at).toLocaleDateString('ja-JP') === tally.day)
        tally.jobs[e.job_id] = e.status;
    try { localStorage.setItem(TALLY_KEY, JSON.stringify(tally)); } catch { /* not essential */ }
  }
  const tallyText = () => {
    const values = Object.values(tally.jobs), of = (...s) => values.filter(v => s.includes(v)).length;
    return `完了 ${of('succeeded')} · 失敗と時間切れ ${of('failed', 'expired')} · 取り消し ${of('cancelled')}`;
  };

  /* ---------- requests from tickets ---------- */
  const PROVIDER = { github: 'GitHub', ado: 'Azure DevOps' };
  const MARK = { succeeded: '✓', running: '▶', pending: '…', waiting: '…', deferred: '⏸', failed: '✕', expired: '✕', blocked: '✕', cancelled: '－' };
  const runsOf = () => (data && data.activity && data.activity.issue_runs) || [];
  const STEP = { plan: '計画', review: 'レビュー', workspace: '作業場所の確認', compose: 'テスト実行', test: 'テスト', inference: 'ローカル推論' };
  /* real step names can carry a job UUID, and the same step can repeat many times */
  function stepsText(states) {
    const groups = [];
    for (const [name, status] of Object.entries(states || {})) {
      const plain = name.replace(/-[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i, '');
      const last = groups[groups.length - 1];
      if (last && last.plain === plain && last.status === status) last.count += 1;
      else groups.push({ plain, status, count: 1 });
    }
    return groups.map(g => `${MARK[g.status] || '?'} ${STEP[g.plain] || g.plain}${g.count > 1 ? ` ×${g.count}` : ''} ${statusName(g.status)}`).join(' → ');
  }
  /* one card per ticket: the first listed run is unfinished or newest */
  function tickets(runs) {
    const seen = new Map();
    for (const run of runs) {
      const key = run.number ? `${run.provider}#${run.number}` : run.id;
      if (seen.has(key)) seen.get(key).others += 1;
      else seen.set(key, { run, others: 0 });
    }
    return [...seen.values()];
  }

  const resumes = j => (j.status === 'deferred' && j.retry_at ? ` ${clockText(j.retry_at).slice(0, 5)} に再開` : '');

  /* ---------- records ---------- */
  function buildJobs(activity, events) {
    const found = new Map();
    const put = job => found.set(job.id, { ...(found.get(job.id) || {}), ...job });
    (activity.recent || []).forEach(j => put({ id: j.id, kind: 'workspace', node_id: j.node_id, status: j.status, ended_at: j.finished_at }));
    for (const [section, kind] of [['reviews', 'review'], ['compose', 'compose'], ['inference', 'inference']])
      (activity[section] || []).forEach(j => put({ id: j.id, kind, status: j.status, created_at: j.created_at, ended_at: j.finished_at, retry_at: j.retry_at, reason: j.failure_reason }));
    (activity.node_jobs || []).forEach(j => put({ id: j.id, kind: j.kind, node_id: j.node_id, status: j.status, created_at: j.created_at, ended_at: j.ended_at, retry_at: j.retry_at }));
    const latest = new Map();
    for (const e of events) if (e.job_id && !latest.has(e.job_id)) latest.set(e.job_id, e);
    for (const [id, e] of latest)
      if (!found.has(id) && (e.status === 'pending' || e.status === 'running'))
        put({ id, kind: e.kind, node_id: e.node_id, status: e.status, created_at: e.occurred_at });
    for (const job of found.values()) {
      const started = events.find(e => e.job_id === job.id && e.status === 'running');
      if (started) job.started_at = started.occurred_at;
      const last = latest.get(job.id);
      if (last && last.status === job.status) {
        job.reason = job.reason || last.reason;
        job.retry_at = job.retry_at || last.retry_at;
      }
    }
    return [...found.values()];
  }

  const attentionText = a => `Claude が許可を待っています（${a.project || '不明な場所'}${a.tool ? ` · ${a.tool}` : ''}）`;
  function showAttention() {
    const badge = $('live-attention'), on = attention.length > 0;
    badge.className = on ? 'turn on' : 'turn';
    badge.style.display = on ? '' : 'none';
    badge.textContent = on ? `！あなたの番：${attentionText(attention[0])}${attention.length > 1 ? ` ほか ${attention.length - 1} 件` : ''}` : '';
    document.title = on ? '！許可待ち - agent-office' : 'agent-office live';
  }

  function take(state) {
    problem = state.ok ? '' : `agent-cluster に接続できません（${state.error}）`;
    if (!state.last_ok_at) return;
    data = state;
    jobs = buildJobs(state.activity || {}, state.events || []);
    const running = new Map(jobs.filter(j => j.status === 'running' && j.node_id).map(j => [j.node_id, j]));
    nodes = (state.nodes || []).map(n => ({
      id: n.identity.node_id, name: n.identity.hostname, online: n.online,
      cpu: n.snapshot && n.snapshot.cpu_utilization_percent, job: running.get(n.identity.node_id) || null,
    }));
    const next = nodes.map(n => n.id).join();
    if (next !== shape) { shape = next; build(nodes.length); }
    for (const j of jobs) {
      const old = before.get(j.id), i = nodes.findIndex(n => n.id === j.node_id), w = workers[i];
      // also a job that started and succeeded between two polls
      const justEnded = !old && j.ended_at && Date.now() - Date.parse(j.ended_at) < 30000;
      if (!first && j.status === 'succeeded' && old !== 'succeeded' && (old || justEnded)) finished.push(j);
      if (!first && ['failed', 'expired'].includes(j.status) && old !== j.status && (old || justEnded))
        failures += 1, raise(`job:${j.id}`, `${kindName(j.kind)} #${shortId(j.id)}（${nodeName(j.node_id)}）が${statusName(j.status)}${j.reason ? `：${j.reason}` : ''}`);
      if (!first && old && old !== j.status && w && !w.hidden) {
        if (j.status === 'succeeded') { w.cheer = 1.6; burst(w.x, w.y, 18); pops.push({ x: w.x, y: w.y, text: '完了', color: '#2f8f4e', t: 0 }); }
        else if (COLUMN[j.status] === 3) pops.push({ x: w.x, y: w.y, text: statusName(j.status), color: '#c23b2e', t: 0 });
      }
      before.set(j.id, j.status);
    }
    for (const n of nodes) {
      if (wasOnline.get(n.id) && !n.online) raise(`node:${n.id}:${Date.now()}`, `${n.name} が切断されました`);
      wasOnline.set(n.id, n.online);
    }
    count(state.events || []);
    first = false;
  }

  /* ---------- panels ---------- */
  const nodeName = id => (nodes.find(n => n.id === id) || {}).name || (id ? '未登録のノード' : '担当未定');
  const line = (tag, text) => { const e = el(tag, '', text); e.style.display = 'block'; return e; };

  renderBoard = () => {
    const board = $('board');
    board.style.gridTemplateColumns = 'repeat(4, minmax(0, 1fr))';
    board.replaceChildren(...COLUMNS.map((title, c) => {
      const when = j => Date.parse(j.ended_at || j.started_at || j.created_at || 0);
      const list = jobs.filter(j => (COLUMN[j.status] ?? 3) === c).sort((a, b) => when(b) - when(a));
      const col = el('div', 'win');
      col.append(el('h3', '', `${title} ${list.length}`));
      for (const j of list.slice(0, 5)) {
        const note = el('div', 'note', `${kindName(j.kind)} #${shortId(j.id)} · ${nodeName(j.node_id)}${resumes(j)}`);
        note.style.background = COLORS[c];
        note.title = statusName(j.status);
        col.append(note);
      }
      if (!list.length) col.append(el('small', '', 'ありません'));
      if (list.length > 5) col.append(el('small', '', `ほか ${list.length - 5} 件`));
      return col;
    }));
  };

  function renderPanels() {
    const online = nodes.filter(n => n.online).length;
    $('live-conn').textContent = problem || 'LIVE · agent-cluster';
    $('live-conn').style.background = problem ? '#c23b2e' : '#2f8f4e';
    $('live-count').textContent = data ? `ノード ${online}/${nodes.length} 接続 · 実行中 ${jobs.filter(j => j.status === 'running').length} 件` : '';
    $('live-clock').textContent = new Date().toLocaleTimeString('ja-JP', { hour12: false });
    showAttention();
    const stale = data && problem;
    $('stage').style.opacity = stale ? 0.5 : 1;
    $('board').style.opacity = stale ? 0.5 : 1;

    const desk = attention.map(a => {
      const warn = el('div', 'card');
      warn.style.background = '#ffd0c4';
      warn.append(el('b', '', '！許可待ち'), line('small', attentionText(a)), line('small', `${clockText(a.since)} から`));
      return warn;
    });
    const card = (color, title, ...texts) => {
      const box = el('div', 'card');
      box.style.background = color;
      box.append(el('b', '', title), ...texts.map(t => line('small', t)));
      return box;
    };
    for (const a of liveAlerts()) {
      const box = card('#ffe0c2', '！知らせ', a.text, `${clockText(a.at)} に検知`);
      const done = el('button', 'sub', '確認した');
      done.onclick = () => { alerts = alerts.filter(x => x !== a); renderPanels(); };
      box.append(done);
      desk.push(box);
    }
    for (const n of nodes.filter(n => !n.online)) desk.push(card('#ffd0c4', '切断中のノード', n.name));
    for (const j of jobs.filter(j => j.status === 'deferred'))
      desk.push(card('#e5ddff', '延期中', `${kindName(j.kind)} #${shortId(j.id)}${resumes(j) || ' 再開時刻は記録なし'}${j.reason ? `（${j.reason}）` : ''}`));
    desk.push(line('h2', 'ノード'));
    if (stale) desk.push(line('b', `表示は ${clockText(data.last_ok_at)} 時点のものです`));
    for (const n of nodes) {
      const card = el('div', 'card');
      card.append(el('b', '', n.name), line('small', n.online
        ? `接続 · CPU ${n.cpu == null ? '不明' : `${Math.round(n.cpu)}%`} · ${n.job ? `${kindName(n.job.kind)}を実行中` : '待機'}`
        : '切断'));
      desk.push(card);
    }
    if (data && !nodes.length) desk.push(line('small', '登録されたノードがありません'));
    const shown = desk.map(e => e.textContent).join('|');
    if (shown !== lastDesk) { lastDesk = shown; $('desk').replaceChildren(...desk); }

    const runs = runsOf();
    const shownRuns = tickets(runs);
    $('live-runs').replaceChildren(...(shownRuns.length ? shownRuns.slice(0, 4).map(({ run, others }) => {
      const box = el('div', 'card');
      box.append(el('b', '', `${PROVIDER[run.provider] || '依頼'}${run.number ? ` #${run.number}` : ''}${run.finished_at ? '（終了）' : ''}`),
        line('small', stepsText(run.states)));
      if (others) box.append(line('small', `同じ番号の以前の実行 ${others} 件`));
      return box;
    }) : [line('small', 'ありません')]));
    if (shownRuns.length > 4) $('live-runs').append(line('small', `ほか ${shownRuns.length - 4} 件の依頼`));
    $('live-tally').textContent = tallyText();

    const events = (data && data.events) || [];
    $('live-events').replaceChildren(...(events.length ? events.slice(0, 20).map(e =>
      line('small', `${clockText(e.occurred_at)} ${kindName(e.kind)} ${statusName(e.status)}${e.job_id ? ` #${shortId(e.job_id)}` : ''}${e.node_id ? ` · ${nodeName(e.node_id)}` : ''}${e.reason ? `（${e.reason}）` : ''}`))
      : [line('small', 'まだありません')]));
  }

  /* ---------- who is who (the names are fictional) ---------- */
  const DOING = { eat: '食事', nap: '仮眠', chat: '雑談', read: '読書', coffee: 'コーヒー休憩', phone: '電話', pong: '卓球', massage: 'マッサージ', hammock: 'ハンモックで休憩', bench: '中庭で休憩', show: '発表' };
  const activity = who => {
    if (who.calling) return '部屋の手前で、許可の確認を待っている';
    if (who.reviewing) return who.mode === 'show' ? 'スプリントレビューで発表' : 'スプリントレビューに参加';
    if (who.moving) return '移動中';
    return DOING[who.mode] || (who.sit ? '席にいる' : 'ひと休み');
  };
  function card(who, title, rows, dy) {
    const [x, y] = iso(who.x, who.y);
    const tag = el('div', 'tag', title);
    tag.append(...rows.map(text => el('div', '', text)));
    at(tag, x, y - dy);
  }
  function developerRows(w) {
    const n = nodes[w.i];
    const rows = ['部門: 開発部'];
    if (n) {
      rows.push(`画面上の担当ノード: ${n.name}`);
      rows.push(n.job
        ? `実行中（実データ）: ${kindName(n.job.kind)} #${shortId(n.job.id)}`
        : '実行中のジョブ（実データ）: なし');
    }
    if (!n || !n.job || w.onBreak || w.calling) rows.push(`今: ${activity(w)}（飾り）`);
    return rows;
  }
  const shows = tag => tag && tag.until > S.clock;
  function drawPeopleInfo() {
    if (NAMES_ON)
      for (const o of [...workers, ...pos, ...holders, ...visitors])
        if (!o.hidden && !(o.mode === 'nap' && !o.moving)) {
          const [x, y] = iso(o.x, o.y);
          at(el('div', 'label who', o.name), x, y + 10);
        }
    if (shows(S.tag)) {
      const w = workers[S.tag.i];
      if (w && !w.hidden) card(w, `${w.name}（${TEAMS[teamOf(w.i)].key} チームの開発者）`, developerRows(w), 30);
    }
    if (shows(S.poTag) && !S.poTag.p.hidden) {
      const p = S.poTag.p;
      card(p, `${p.name}（${TEAMS[p.team].key} チームの PO）`, ['部門: プロダクト企画部', `今: ${p.reviewing ? 'スプリントレビューに参加' : p.doing || '仕事中'}（飾り）`], 30);
    }
    if (shows(S.who) && !S.who.h.hidden) {
      const h = S.who.h;
      card(h, `${h.name}（${deptOf(h).title}）`, [`部門: ${deptOf(h).name}`, `仕事: ${deptOf(h).duty}`, `今: ${h.doing || '自分の仕事'}（飾り）`], 30);
    }
    if (shows(S.guestTag) && !S.guestTag.v.hidden) card(S.guestTag.v, `${S.guestTag.v.name}（社外）`, ['今: 来客・配達（飾り）'], 30);
  }
  // the prototype's own click handler picks the person; keep the card up longer
  cv.addEventListener('click', event => {
    const box = cv.getBoundingClientRect();
    const x = (event.clientX - box.left) / box.width * R.W, y = (event.clientY - box.top) / box.height * R.H;
    const guest = visitors.find(v => { const [px, py] = iso(v.x, v.y); return !v.hidden && Math.abs(x - px) < 10 && y > py - 30 && y < py + 4; });
    S.guestTag = guest ? { v: guest, until: S.clock + 8 } : null;
    for (const tag of [S.tag, S.poTag, S.who]) if (tag) tag.until = S.clock + 8;
  });

  /* record tags must stay readable: move one up while it covers another */
  function separate(tags) {
    const placed = [];
    for (const tag of tags) {
      let box = tag.getBoundingClientRect(), lift = 0;
      for (let tries = 0; tries < 12; tries++) {
        const hit = placed.find(o => box.left < o.right + 2 && box.right > o.left - 2 && box.top < o.bottom + 1 && box.bottom > o.top - 1);
        if (!hit) break;
        lift += box.bottom - hit.top + 2;
        tag.style.marginTop = `${-lift}px`;
        box = tag.getBoundingClientRect();
      }
      placed.push(box);
    }
  }

  /* record tags, then the decoration's speech bubbles and the cat */
  draw = () => {
    simulatedDraw();
    layer.replaceChildren();
    const tags = [];
    nodes.forEach((n, i) => {
      const d = R.desks[S.deskAt[i]];
      const [x, y] = iso(d.x + 0.9, d.y + 0.4, 48);
      const seconds = !problem && n.job && n.job.started_at ? ` ${Math.max(0, Math.floor((Date.now() - Date.parse(n.job.started_at)) / 1000))}秒` : '';
      const label = el('div', 'label', n.online ? `${n.name}${n.job ? ` ${kindName(n.job.kind)}${seconds}` : ''}` : `${n.name}（切断）`);
      Object.assign(label.style, { background: n.job ? '#1f5f9e' : n.online ? '#3a2c1c' : '#7a746a', color: '#fff', textShadow: 'none', padding: '0 6px', borderRadius: '4px' });
      at(label, x, y - 6);
      tags.push(label);
    });
    // lowest first, so tags only ever move upwards, away from their desks as little as needed
    separate(tags.sort((a, b) => parseFloat(b.style.top) - parseFloat(a.style.top)));
    // a few bubbles at a time so a busy room stays readable
    let quiet = 0, moods = 0, talking = 0;
    const speaks = (who, dy) => { const [x, y] = iso(who.x, who.y); at(el('div', 'bubble', who.say.text), x, y - dy); };
    for (const w of workers) if (!w.hidden && w.say && (w.say.talk || (w.say.mood ? moods++ < 3 : quiet++ < 4))) speaks(w, 27);
    for (const p of [me, ...pos.slice(1)]) if (!p.hidden && p.say) speaks(p, 30);
    for (const h of [...visitors, ...holders]) if (!h.hidden && h.say && (h.say.talk || talking++ < 4)) speaks(h, 27);
    {
      const c = S.cat, [x, y] = iso(c.x, c.y, c.z);
      at(el('div', 'label who', 'Coco'), x, y + 10);
      // only the cat's voice: its other captions read like a person muttering
      if (c.text && /にゃ|ニャ|ゴロ/.test(c.text)) at(el('div', 'bubble', c.text), x, y - 20);
    }
    drawPeopleInfo();
    // as in the demo, someone calls for you
    const caller = attention.length && workers.find(o => o.calling);
    if (caller) {
      const [x, y] = iso(caller.x, caller.y);
      at(el('div', 'bubble alert', '許可をください！'), x, y - 46);
    }
    for (const p of pops.slice(-8)) {
      const [x, y] = iso(p.x, p.y);
      const mark = el('div', 'pop', p.text); mark.style.color = p.color; mark.style.opacity = p.t > 0.8 ? (1.1 - p.t) / 0.3 : 1;
      at(mark, x + 12, y - 20 - p.t * 18);
    }
  };

  /* ---------- page ---------- */
  function takeOverPage() {
    document.title = 'agent-office live';
    const header = document.querySelector('header');
    const span = id => { const s = el('span', id === 'live-conn' ? 'badge' : 'num'); s.id = id; return s; };
    // the simulation still writes to its own header fields, so they stay, hidden
    for (const child of header.children) child.style.display = 'none';
    const warning = el('span', 'turn'); warning.id = 'live-attention'; warning.style.display = 'none';
    header.append(el('b', '', 'agent-office'), span('live-conn'), span('live-count'), span('live-clock'), warning);
    const nav = document.querySelector('nav');
    for (const child of [...nav.children]) if (!['pause', 'names'].includes(child.id)) child.style.display = 'none';
    nav.append(el('span', '', '付箋・机・数値・記録は agent-cluster の実データです。吹き出しの独り言や会話は演出で、実際のエージェントの発言や進捗報告ではありません。歩く人・名前・猫・車・休憩も飾りです。人を押すと詳しく表示します。'));
    const sections = [...document.querySelectorAll('aside > *')];
    for (const section of sections) if (!section.contains($('desk'))) section.hidden = true;
    const runs = el('section', 'win'), runList = el('div', '');
    runList.id = 'live-runs';
    runs.append(el('b', '', '依頼ごとの進み（Issue / Work Item）'), runList);
    document.querySelector('aside').append(runs);
    const summary = el('section', 'win'), total = line('div', '');
    total.id = 'live-tally';
    summary.append(el('b', '', '今日のまとめ'), total, line('small', 'この画面が受け取った記録の範囲です'));
    document.querySelector('aside').append(summary);
    const bell = el('button', 'sub', '音と通知');
    bell.setAttribute('aria-pressed', 'false');
    bell.onclick = () => {
      if (sound) { sound.close(); sound = null; }
      else {
        sound = new AudioContext();
        if (window.Notification && Notification.permission === 'default') Notification.requestPermission();
        beep();
      }
      bell.setAttribute('aria-pressed', String(!!sound));
    };
    nav.insertBefore(bell, nav.lastChild);
    const events = el('section', 'win');
    const list = el('div', ''); list.id = 'live-events';
    events.append(el('b', '', '記録（agent-cluster）'), list);
    document.querySelector('aside').append(events);
  }

  async function poll() {
    try {
      const response = await fetch('/api/state', { cache: 'no-store' });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const state = await response.json();
      attention = state.attention || [];
      for (const a of attention) {
        const key = `${a.project}|${a.since}`;
        if (!asked.has(key)) { asked.add(key); notify(attentionText(a)); }
      }
      take(state);
    } catch (error) {
      problem = `中継サーバーに接続できません（${error.message}）`;
      attention = [];
    }
    renderBoard();
    renderPanels();
  }

  // for automated checks only; the screen does not use it
  window.agentOfficeLive = { callSpot, nodes: () => nodes, jobs: () => jobs, setAttention: list => { attention = list; } };

  takeOverPage();
  build(0);
  setInterval(poll, 2000);
  setInterval(renderPanels, 1000);
  poll();
})();
