/* The pages: front page, play, beat the AI, how it learned. */
(function () {
  const D = window.CROSSGRID, G = window.Game, app = document.getElementById('app');
  const FANS = { sports_fan: 'Sports fan', entertainment_fan: 'Entertainment fan', current_affairs_fan: 'Current affairs fan' };
  const READS = { sports_fan: 'sports', entertainment_fan: 'entertainment', current_affairs_fan: 'current affairs' };
  const LIMIT = { sports_fan: 3, entertainment_fan: 4, current_affairs_fan: 6 };
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  let leave = () => {};  // cleans up the current page

  // ---------- small helpers ----------
  const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  const $ = (q, el = app) => el.querySelector(q), $$ = (q, el = app) => [...el.querySelectorAll(q)];
  const say = text => { document.getElementById('say').textContent = text; };
  const day = (d, opts) => new Date(d + 'T12:00:00').toLocaleDateString('en-GB', opts || { weekday: 'long', day: 'numeric', month: 'long' });
  const clock = s => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
  const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;
  const label = id => `${parseInt(id)} ${id.endsWith('A') ? 'across' : 'down'}`;
  const link = url => /^https?:\/\//.test(url) ? esc(url) : '#';
  const byId = id => D.puzzles.find(p => p.id === id);

  function open(puzzle) {  // answers are scrambled in data.js, so they are not readable at a glance
    if (!puzzle.open) {
      const raw = atob(puzzle.secret), k = 'crossgrid';
      const bytes = Uint8Array.from(raw, (c, i) => c.charCodeAt(0) ^ k.charCodeAt(i % k.length));
      puzzle.open = JSON.parse(new TextDecoder().decode(bytes));
    }
    return puzzle.open;
  }

  // ---------- saved progress ----------
  const STORE = `crossgrid-${D.puzzles[0].date}`;  // new puzzles start with no old progress
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(STORE)) || {}; } catch (e) { /* private window: play without saving */ }
  const stateOf = p => saved[p.id] || (saved[p.id] = G.newState());
  const save = () => { try { localStorage.setItem(STORE, JSON.stringify(saved)); } catch (e) { /* not saved */ } };

  // ---------- grid ----------
  function gridInfo(puzzle) {
    const words = {}, numbers = {};
    for (const w of puzzle.words) G.cellsOf(w).forEach((k, i) => {
      (words[k] = words[k] || []).push(w);
      if (!i) numbers[k] = parseInt(w.id);
    });
    return { words, numbers };
  }

  function gridHtml(info, playable) {
    let html = '';
    for (let r = 1; r <= 9; r++) for (let c = 1; c <= 9; c++) {
      const k = G.key(r, c), n = info.numbers[k], num = n ? `<sup aria-hidden="true">${n}</sup>` : '';
      if (!info.words[k]) html += '<span></span>';
      else if (playable) html += `<button class="cell" data-k="${k}" tabindex="-1" style="--d:${r + c}">${num}<span class="l"></span></button>`;
      else html += `<span class="cell" data-k="${k}">${num}<span class="l"></span></span>`;
    }
    return html;
  }

  // ---------- front page ----------
  function home() {
    app.innerHTML = `<div class="page"><header class="mast"><h1 aria-label="CrossGrid"><span class="cross" aria-hidden="true">CROSS</span></h1>
      <div class="fall"><div class="down" aria-hidden="true"><b>G</b><b>R</b><b>I</b><b>D</b></div>
      <p>Three crosswords made from three real days of news. Eight words each. Three AI readers have already played them. Can you do better?</p></div></header>
      <div class="cards">${D.puzzles.map(card).join('')}</div></div>`;
  }

  function card(p) {
    const s = stateOf(p), info = gridInfo(p), done = G.finished(p, s), n = G.solved(s);
    const helped = Object.keys(s.closed).length - n, started = Object.keys(s.letters).length > 0;
    let mini = '';
    for (let r = 1; r <= 9; r++) for (let c = 1; c <= 9; c++) {
      const words = info.words[G.key(r, c)];
      mini += `<i class="${words ? 'c' : ''} ${words && words.some(w => s.closed[w.id] === 'solved') ? 'f' : ''}"></i>`;
    }
    const topics = {};
    p.words.forEach(w => { topics[w.topic] = (topics[w.topic] || 0) + 1; });
    const list = Object.entries(topics).sort((a, b) => b[1] - a[1]).map(([t, k]) => `${k} ${t.replace('_', ' ')}`).join(', ');
    const teaser = [...p.words].sort((a, b) => a.clue.length - b.clue.length)[0];
    const button = done ? `<a class="btn" href="#/beat/${p.id}">Beat the AI</a>`
      : `<a class="btn go" href="#/play/${p.id}">${started ? 'Continue' : 'Start puzzle'}</a>`;
    return `<section class="card"><h2>${day(p.date)}</h2><div class="two"><div class="mini" aria-hidden="true">${mini}</div>
      <p class="tease"><b>${label(teaser.id)}.</b> ${esc(teaser.clue)}</p></div>
      <p class="meta">${list}. Best AI score: ${p.best} of 8.</p>
      <div class="bar" aria-hidden="true"><i style="width:${n * 12.5}%"></i><i style="width:${helped * 12.5}%"></i></div>
      <div class="act">${button}<span>${n} of 8 solved${helped ? `, ${helped} with help` : ''}</span></div></section>`;
  }

  // ---------- play ----------
  function play(p) {
    const { answers, sources } = open(p), s = stateOf(p), info = gridInfo(p);
    const words = Object.fromEntries(p.words.map(w => [w.id, w]));
    const order = [...p.words].sort((a, b) => (a.dir > b.dir) - (a.dir < b.dir) || parseInt(a.id) - parseInt(b.id));
    let word = order.find(w => !s.closed[w.id]) || order[0], paused = false, wrong = new Set(), clearTimer;
    let at = firstEmpty(word);

    const listHtml = dir => `<h2>${dir === 'across' ? 'Across' : 'Down'}</h2><ol>${order.filter(w => w.dir === dir).map(w =>
      `<li data-w="${w.id}"><button class="clue"><b>${parseInt(w.id)}</b><span>${esc(w.clue)}</span><em></em></button></li>`).join('')}</ol>`;
    app.innerHTML = `<div class="page play"><div class="left">
      <div class="top"><h1>${day(p.date, { weekday: 'short', day: 'numeric', month: 'long' }).replace(',', '')}</h1>
        <span class="clock" role="timer" aria-label="Time">${clock(s.seconds)}</span><button class="small" data-do="pause">Pause</button></div>
      <div class="now"><button data-do="prev" aria-label="Previous clue">‹</button><p></p><button data-do="next" aria-label="Next clue">›</button></div>
      <div class="board"><div class="grid" role="group" aria-label="Crossword grid">${gridHtml(info, true)}</div></div>
      <div class="tools"><button data-do="check">Check</button><button data-do="hint">Hint</button><button data-do="reveal">Reveal word</button><button data-do="clear">Clear</button></div>
      <div class="keys" aria-label="Keyboard">${['QWERTYUIOP', 'ASDFGHJKL', 'ZXCVBNM'].map((row, i) => `<div>${[...row].map(l =>
        `<button data-key="${l}">${l}</button>`).join('')}${i === 2 ? '<button class="del" data-key="Backspace" aria-label="Delete">⌫</button>' : ''}</div>`).join('')}</div>
      </div><div class="clues">${listHtml('across')}${listHtml('down')}</div></div>`;
    const page = $('.play');

    function firstEmpty(w) { const cells = G.cellsOf(w); return cells.find(k => !s.letters[k]) || cells[0]; }

    function draw() {
      const inWord = new Set(G.cellsOf(word)), done = G.finished(p, s);
      for (const el of $$('.cell')) {
        const k = el.dataset.k, letter = s.letters[k] || '', span = $('.l', el);
        if (span.textContent !== letter) { span.textContent = letter; span.classList.remove('pop'); void span.offsetWidth; if (letter) span.classList.add('pop'); }
        el.classList.toggle('in', !done && inWord.has(k));
        el.classList.toggle('at', !done && k === at);
        el.classList.toggle('given', !!s.given[k]);
        el.classList.toggle('wrong', wrong.has(k));
        el.tabIndex = k === at ? 0 : -1;
        el.setAttribute('aria-label', `${info.words[k].map(w => `${label(w.id)}, letter ${G.cellsOf(w).indexOf(k) + 1}`).join('; ')}: ${letter || 'empty'}${wrong.has(k) ? ', wrong' : ''}`);
      }
      for (const li of $$('.clues li')) {
        const w = words[li.dataset.w], shut = s.closed[w.id];
        li.classList.toggle('on', !done && w === word);
        li.classList.toggle('shut', !!shut);
        $('em', li).textContent = shut === 'solved' ? '✓' : shut ? 'help' : w.length;
        if (shut && !$('.src', li)) li.insertAdjacentHTML('beforeend', sourceHtml(w));
      }
      const shut = s.closed[word.id];
      $('.now p').innerHTML = shut
        ? `<span class="short"><b>${answers[word.id]}</b> ${shut === 'solved' ? 'solved' : 'with help'}. <a href="${link(sources[word.id].url)}" target="_blank" rel="noopener">${esc(sources[word.id].title)}</a></span>`
        : `<b>${label(word.id)}</b> ${esc(word.clue)} (${word.length})`;
      $('[data-do=hint]').disabled = $('[data-do=reveal]').disabled = !!shut;
      page.classList.toggle('is-done', done);
    }

    const sourceHtml = w => `<p class="src"><a href="${link(sources[w.id].url)}" target="_blank" rel="noopener">${esc(sources[w.id].title)}</a>
      <small>${esc(new URL(sources[w.id].url).host.replace('www.', ''))}</small></p>`;

    function choose(w, k) { word = w; at = k || firstEmpty(w); draw(); }
    function pick(k) {  // tapping the same square again changes direction
      const here = info.words[k], other = here.find(w => w !== word);
      if (here.includes(word) && !(k === at && other)) choose(word, k);
      else choose(k === at && other ? other : here.find(w => !s.closed[w.id]) || here[0], k);
    }
    function nextWord(step) {
      const i = order.indexOf(word), open = n => order[(i + step * n + order.length * 8) % order.length];
      for (let n = 1; n <= order.length; n++) if (!s.closed[open(n).id]) return choose(open(n));
      choose(open(1));
    }

    function after(closed) {  // something changed in the grid
      wrong.forEach(k => { if (!G.wrongCells(p, answers, s).includes(k)) wrong.delete(k); });
      save(); draw();
      if (closed.length) {
        closed.forEach(id => G.cellsOf(words[id]).forEach(k => {
          const el = $(`[data-k="${k}"]`); el.classList.remove('just'); void el.offsetWidth; el.classList.add('just');
        }));
        say(closed.map(id => `${label(id)}: ${answers[id]}, ${s.closed[id] === 'solved' ? 'solved' : 'with help'}.`).join(' '));
        if (G.finished(p, s)) finish(true);
      }
    }

    function letter(l) {
      if (s.closed[word.id]) return;
      const cells = G.cellsOf(word);
      if (G.isLocked(p, s, at)) at = cells.slice(cells.indexOf(at)).find(k => !G.isLocked(p, s, k)) || cells.find(k => !G.isLocked(p, s, k));
      const had = !!s.letters[at], here = cells.indexOf(at);
      wrong.delete(at);
      const closed = G.type(p, answers, s, at, l);
      const rest = cells.slice(here + 1);
      at = (had ? rest.find(k => !G.isLocked(p, s, k)) : rest.find(k => !s.letters[k]) || rest[0]) || at;
      after(closed);
    }
    function erase() {
      const cells = G.cellsOf(word), here = cells.indexOf(at);
      if (!s.letters[at] || G.isLocked(p, s, at)) at = cells.slice(0, here).reverse().find(k => !G.isLocked(p, s, k)) || at;
      wrong.delete(at);
      G.type(p, answers, s, at, '');
      after([]);
    }
    function move(dr, dc) {
      const dir = dr ? 'down' : 'across', turn = info.words[at].find(w => w.dir === dir);
      if (turn && turn !== word) return choose(turn, at);
      let [r, c] = at.split(',').map(Number);
      do { r += dr; c += dc; } while (r >= 1 && r <= 9 && c >= 1 && c <= 9 && !info.words[G.key(r, c)]);
      const k = G.key(r, c);
      if (info.words[k]) choose(info.words[k].find(w => w.dir === dir) || info.words[k][0], k);
    }

    function setPause(on) {
      if (G.finished(p, s) || paused === on) return;
      paused = on; page.classList.toggle('paused', on);
      $('[data-do=pause]').textContent = on ? 'Resume' : 'Pause';
      $$('.tools button, .keys button, .now button').forEach(b => { b.disabled = on; });
      if (on) $('.board').insertAdjacentHTML('beforeend', '<div class="cover"><h2>Paused</h2><button class="go" data-do="pause">Resume</button></div>');
      else { $('.cover').remove(); draw(); }
      save();
    }

    function finish(party) {
      if (!$('.done')) {
        const n = G.solved(s);
        const html = `<section class="done"><h2>Grid complete</h2><p>You solved ${plural(n, 'word')} in ${clock(s.seconds)}${n < 8 ? `, and used help for ${8 - n}` : ''}.</p>
          <a class="btn go" href="#/beat/${p.id}">See how you did against the AI</a></section>`;
        const phone = matchMedia('(max-width:900px)').matches;
        $(phone ? '.left' : '.clues').insertAdjacentHTML('afterbegin', html);
      }
      $('[data-do=pause]').hidden = true;
      if (!party) return;
      say('Puzzle finished.');
      if (!calm.matches) setTimeout(() => { const g = $('.grid'); if (g) g.classList.add('wave'); }, 500);
      if (matchMedia('(max-width:900px)').matches) scrollTo({ top: 0, behavior: calm.matches ? 'auto' : 'smooth' });
    }

    const actions = {
      pause: () => setPause(!paused), prev: () => nextWord(-1), next: () => nextWord(1),
      check() {
        wrong = new Set(G.wrongCells(p, answers, s)); draw();
        say(wrong.size ? `${plural(wrong.size, 'letter')} wrong.` : 'No wrong letters.');
        const b = $('[data-do=check]'); b.textContent = wrong.size ? `${wrong.size} wrong` : 'No mistakes';
        clearTimeout(clearTimer); clearTimer = setTimeout(() => { b.textContent = 'Check'; }, 1800);
      },
      hint() { const r = G.hint(p, answers, s, word, at); wrong.delete(r.cell); if (!s.closed[word.id]) at = firstEmpty(word); after(r.closed); },
      reveal() { after(G.reveal(p, answers, s, word)); },
      clear() { G.clear(p, s); wrong.clear(); at = firstEmpty(word); after([]); },
    };

    page.addEventListener('click', e => {
      const b = e.target.closest('button');
      if (!b) return;
      if (b.dataset.do) actions[b.dataset.do]();
      else if (paused) return;
      else if (b.dataset.k) pick(b.dataset.k);
      else if (b.dataset.key) b.dataset.key === 'Backspace' ? erase() : letter(b.dataset.key);
      else if (b.classList.contains('clue')) choose(words[b.closest('li').dataset.w]);
    });

    function onKey(e) {
      if (e.ctrlKey || e.metaKey || e.altKey || paused || G.finished(p, s)) return;
      const focus = document.activeElement, onGrid = focus.classList.contains('cell'), free = onGrid || focus === document.body || focus === app;
      const arrows = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] };
      if (/^[a-z]$/i.test(e.key)) letter(e.key.toUpperCase());
      else if (e.key === 'Backspace' || e.key === 'Delete') erase();
      else if (arrows[e.key]) move(...arrows[e.key]);
      else if (e.key === ' ' && free) pick(at);
      else if (e.key === 'Enter' && free) nextWord(e.shiftKey ? -1 : 1);
      else return;
      e.preventDefault();
      if (onGrid) $(`[data-k="${at}"]`).focus();
    }
    const onHide = () => { if (document.hidden) setPause(true); };
    document.addEventListener('keydown', onKey);
    document.addEventListener('visibilitychange', onHide);
    const timer = setInterval(() => {
      if (paused || G.finished(p, s)) return;
      s.seconds++; $('.clock').textContent = clock(s.seconds);
      if (s.seconds % 5 === 0) save();
    }, 1000);
    leave = () => { clearInterval(timer); clearTimeout(clearTimer); save(); document.removeEventListener('keydown', onKey); document.removeEventListener('visibilitychange', onHide); };

    draw();
    if (G.finished(p, s)) finish(false);
  }

  // ---------- beat the AI ----------
  function beat(p) {
    const s = stateOf(p);
    if (!G.finished(p, s)) {
      app.innerHTML = `<div class="page beat"><h1>Finish the puzzle first</h1><p class="intro">The AI guesses contain the answers, so this page opens when all eight words are filled in.</p>
        <p style="margin-top:20px"><a class="btn go" href="#/play/${p.id}">Back to the puzzle</a></p></div>`;
      return;
    }
    const { answers, plays } = open(p), info = gridInfo(p), n = G.solved(s);
    const better = plays.filter(x => x.words_solved > n), equal = plays.filter(x => x.words_solved === n);
    const title = better.length === 3 ? 'All three AI readers beat you' : better.length === 2 ? 'Two AI readers beat you'
      : better.length ? `The ${FANS[better[0].persona].toLowerCase()} beat you`
      : equal.length ? 'You tied with the best AI reader' : 'You beat all three AI readers';
    let who = plays[0], step = 0, timer = null;
    app.innerHTML = `<div class="page beat"><h1>${title}</h1><div class="race"><div><b>${n}</b>You, in ${clock(s.seconds)}${n < 8 ? `, with help on ${plural(8 - n, 'word')}` : ''}</div>
      ${plays.map(x => `<button data-who="${x.persona}"><b>${x.words_solved}</b>${FANS[x.persona]}</button>`).join('')}</div>
      <p class="soft">Not quite a fair race: you could fix your letters, and each AI reader got one guess per word.</p>
      <div class="watch"><div class="grid" aria-hidden="true">${gridHtml(info, false)}</div>
      <div><h2></h2><p class="soft about"></p><ol class="log"></ol>
      <div class="tools replaybar"><button data-do="back">Back</button><button class="go" data-do="step">Next guess</button><button data-do="all"></button></div></div></div>
      <p style="margin-top:34px"><button data-do="again">Clear this puzzle and play again</button></p></div>`;

    const stop = () => { clearInterval(timer); timer = null; };
    function draw() {
      const tries = who.attempts, r = G.replay(p, answers, tries, step), cells = r.current ? G.cellsOf(p.words.find(w => w.id === r.current)) : [];
      $$('.race button').forEach(b => b.setAttribute('aria-pressed', b.dataset.who === who.persona));
      $('.watch h2').textContent = `Watch the ${FANS[who.persona].toLowerCase()} play`;
      $('.about').textContent = `It read full ${READS[who.persona]} stories, and only headlines for the rest.`;
      for (const el of $$('.cell')) {
        const k = el.dataset.k, guess = r.wrong && !r.letters[k] ? r.wrong[k] : '';
        $('.l', el).textContent = r.letters[k] || guess || '';
        el.classList.toggle('guess', !!guess); el.classList.toggle('in', cells.includes(k));
      }
      $('.log').innerHTML = tries.map((a, i) => {
        if (i >= step) return `<li class="next"><b>${a.word}</b></li>`;
        const right = a.guess === answers[a.word];
        return `<li class="${right ? '' : 'miss'} ${i === step - 1 ? 'on' : ''}"><b>${a.word}</b><span class="g">${esc(a.guess) || 'no guess'}</span>
          <span>${right ? 'Correct' : `${a.guess ? 'Wrong. ' : ''}The answer was ${answers[a.word]}`}</span></li>`;
      }).join('') + (step === tries.length ? `<li><b></b><span class="g">${who.words_solved} of 8</span><span>${who.gave_up ? `Gave up after ${LIMIT[who.persona]} misses in a row` : 'Tried every word'}</span></li>` : '');
      $('[data-do=back]').disabled = !step;
      $('[data-do=step]').disabled = step === tries.length;
      $('[data-do=all]').textContent = timer ? 'Stop' : step === tries.length ? 'Start over' : 'Play all';
    }
    $('.beat').addEventListener('click', e => {
      const b = e.target.closest('button');
      if (!b) return;
      if (b.dataset.who) { stop(); who = plays.find(x => x.persona === b.dataset.who); step = 0; }
      if (b.dataset.do === 'back') { stop(); step--; }
      if (b.dataset.do === 'step') { stop(); step++; }
      if (b.dataset.do === 'all') {
        if (timer) stop();
        else if (step === who.attempts.length) step = 0;
        else { step++; timer = setInterval(() => { if (step < who.attempts.length) step++; if (step === who.attempts.length) stop(); draw(); }, 1100); if (step === who.attempts.length) stop(); }
      }
      if (b.dataset.do === 'again') {
        if (!confirm('Clear this puzzle? Your score and time will be lost.')) return;
        stop(); delete saved[p.id]; save(); location.hash = `#/play/${p.id}`; return;
      }
      draw();
    });
    leave = stop;
    draw();
  }

  // ---------- how it learned ----------
  function learned() {
    const F = D.final, y = v => 184 - v * 19, x = i => 38 + i * 66, fans = Object.keys(FANS);
    const panel = f => `<div><h3>${FANS[f]}</h3><svg viewBox="0 0 330 218" width="100%" role="group" aria-label="${FANS[f]}: words solved in 5 rounds">
      <rect x="24" y="${y(6) - 8}" width="296" height="${y(5) - y(6) + 16}" fill="var(--wash)"/>
      ${[0, 8].map(v => `<line x1="24" x2="320" y1="${y(v)}" y2="${y(v)}" stroke="var(--rule)"/><text x="16" y="${y(v) + 4}" text-anchor="end">${v}</text>`).join('')}
      <polyline points="${D.rounds.map((r, i) => `${x(i)},${y(r.scores[f])}`).join(' ')}" fill="none" stroke="var(--ink)" stroke-width="2.5"/>
      ${D.rounds.map((r, i) => `<circle cx="${x(i)}" cy="${y(r.scores[f])}" r="5.5" fill="var(--ink)" stroke="var(--paper)" stroke-width="2"/>
        <text class="v" x="${x(i)}" y="${y(r.scores[f]) + (r.scores[f] < 5 ? 23 : -12)}" text-anchor="middle">${r.scores[f]}</text>
        <text x="${x(i)}" y="208" text-anchor="middle">${i + 1}</text>
        <rect class="hit" x="${x(i) - 28}" y="8" width="56" height="206" tabindex="0" role="img" aria-label="Round ${r.round}: ${r.scores[f]} of 8" data-tip="${FANS[f]}, round ${r.round} (news of ${day(r.date, { day: 'numeric', month: 'long' })}): ${r.scores[f]} of 8 words"/>`).join('')}</svg></div>`;
    const key = '<i></i>Target: 5 or 6 words. The line shows words solved in training rounds 1 to 5, each on a different day of news.';
    const scores = o => fans.map(f => o[f]).join(' / ');
    const value = v => v === null ? 'none' : esc(v);
    const change = c => `<div><dt>${esc(c.name)}${typeof c.new === 'number' ? `: ${value(c.old)} → ${value(c.new)}` : ''}</dt>
      ${typeof c.new === 'string' ? `<dd>“${esc(c.new)}”</dd>` : ''}<dd>${esc(c.reason)}</dd>
      <dd class="soft">It predicted ${c.prediction.low} to ${c.prediction.high} for the ${FANS[c.prediction.persona].toLowerCase()}. ${c.actual === null ? 'This change came after the last round, so training could not test it.' : `The score was ${c.actual}, so the prediction ${c.came_true ? 'came true' : 'was wrong'}.`}</dd></div>`;
    app.innerHTML = `<div class="page learned"><h1>Closer in training, worse in the real test</h1>
      <p class="intro">The puzzle maker wanted every AI reader to solve 5 or 6 of 8 words. After each round it changed its own settings. Here is every score.</p>
      <div class="panels">${fans.map(panel).join('')}</div><p class="legend" aria-live="polite">${key}</p>
      <details><summary>Show the training numbers as a table</summary><div class="scroll"><table><thead><tr><th>Round</th><th>News day</th>${fans.map(f => `<th>${FANS[f]}</th>`).join('')}<th>Distance from target</th></tr></thead>
        <tbody>${D.rounds.map(r => `<tr><td>${r.round}</td><td>${day(r.date, { day: 'numeric', month: 'long' })}</td>${fans.map(f => `<td>${r.scores[f]}</td>`).join('')}<td>${r.distance}</td></tr>`).join('')}</tbody></table></div></details>
      <section class="verdict"><div><h2>The learned settings lost to the starting settings</h2>
        <p>Both made puzzles from the same three unseen days. A lower number is better: it is the average distance from the target of 5 to 6 words. Three days is a small test, but the improvement did not hold up.</p></div>
        <div class="big"><div><b>${F.learned}</b>Learned settings</div><div><b>${F.starting}</b>Starting settings</div></div>
        <div class="scroll"><table><thead><tr><th>News day</th><th>Learned scores</th><th>Distance</th><th>Starting scores</th><th>Distance</th></tr></thead><tbody>
        ${F.days.map(d => `<tr><td>${day(d.date, { day: 'numeric', month: 'long' })}</td><td>${scores(d.learned.scores)}</td><td>${d.learned.distance}</td><td>${scores(d.starting.scores)}</td><td>${d.starting.distance}</td></tr>`).join('')}</tbody>
        <tfoot><tr><td>Average</td><td></td><td>${F.learned}</td><td></td><td>${F.starting}</td></tr></tfoot></table></div>
        <p class="soft" style="grid-column:1/-1">Scores are in the order sports fan / entertainment fan / current affairs fan. The puzzles on this site were made with the learned settings.</p></section>
      <section class="rounds"><h2>What it changed, and why</h2><p class="soft" style="margin-bottom:18px">The reasons are the puzzle maker’s own words.</p>
        ${D.rounds.map(r => `<article class="round"><div><h3>After round ${r.round}</h3><p>Scores: ${scores(r.scores)}</p><p class="soft">News of ${day(r.date, { day: 'numeric', month: 'long' })}</p></div>
        <dl>${r.changes.map(change).join('')}</dl></article>`).join('')}</section></div>`;
    const legend = $('.legend'), tip = e => { const t = e.target.dataset && e.target.dataset.tip; if (t) legend.textContent = t; };
    const chart = $('.panels');
    chart.addEventListener('pointerover', tip); chart.addEventListener('focusin', tip); chart.addEventListener('click', tip);
    chart.addEventListener('pointerleave', () => { legend.innerHTML = key; }); chart.addEventListener('focusout', () => { legend.innerHTML = key; });
  }

  // ---------- moving between pages ----------
  function route(first) {
    leave(); leave = () => {};
    const [, name, id] = location.hash.split('/'), p = byId(id);
    if (name === 'play' && p) play(p); else if (name === 'beat' && p) beat(p); else if (name === 'learned') learned(); else home();
    const isHome = !(name === 'learned' || p);
    document.body.classList.toggle('at-home', isHome);
    document.querySelectorAll('[data-nav]').forEach(a => {
      if ((a.dataset.nav === 'home') === isHome && (isHome || (a.dataset.nav === 'learned' && name === 'learned'))) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
    document.title = (name === 'learned' ? 'How it learned - ' : p ? `${day(p.date, { day: 'numeric', month: 'long' })} - ` : '') + 'CrossGrid';
    if (first !== true) { scrollTo(0, 0); app.focus({ preventScroll: true }); }
  }
  document.getElementById('theme').addEventListener('click', () => {
    const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem('crossgrid-theme', next); } catch (e) { /* not saved */ }
  });
  addEventListener('hashchange', route);
  addEventListener('pagehide', save);
  route(true);
})();
