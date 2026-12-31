/* The game rules, with no page code, so they can be tested with Node.
   A word is "solved" only if the player finished it without a hint or reveal for it. */
(function (root) {
  const key = (r, c) => r + ',' + c;

  function cellsOf(word) {
    return Array.from({ length: word.length }, (_, i) => word.dir === 'across'
      ? key(word.row, word.col + i) : key(word.row + i, word.col));
  }

  function newState() {
    return { letters: {}, given: {}, helped: {}, closed: {}, seconds: 0 };
  }

  /* Close every word whose letters are all right. Returns the ids that closed just now. */
  function closeWords(puzzle, answers, state) {
    const now = [];
    for (const word of puzzle.words) {
      if (state.closed[word.id]) continue;
      const cells = cellsOf(word);
      if (!cells.every((k, i) => state.letters[k] === answers[word.id][i])) continue;
      const allGiven = cells.every(k => state.given[k]);
      state.closed[word.id] = state.helped[word.id] || allGiven ? 'helped' : 'solved';
      now.push(word.id);
    }
    return now;
  }

  function isLocked(puzzle, state, k) {
    return !!state.given[k] || puzzle.words.some(w => state.closed[w.id] && cellsOf(w).includes(k));
  }

  function type(puzzle, answers, state, k, letter) {
    if (isLocked(puzzle, state, k)) return [];
    if (letter) state.letters[k] = letter; else delete state.letters[k];
    return letter ? closeWords(puzzle, answers, state) : [];
  }

  /* Give one letter: the chosen cell if it is not right yet, else the first cell that is not. */
  function hint(puzzle, answers, state, word, wanted) {
    if (state.closed[word.id]) return { cell: null, closed: [] };
    const cells = cellsOf(word), wrong = cells.filter((k, i) => state.letters[k] !== answers[word.id][i]);
    const cell = wrong.includes(wanted) ? wanted : wrong[0];
    state.letters[cell] = answers[word.id][cells.indexOf(cell)];
    state.given[cell] = true;
    state.helped[word.id] = true;
    return { cell, closed: closeWords(puzzle, answers, state) };
  }

  function reveal(puzzle, answers, state, word) {
    if (state.closed[word.id]) return [];
    cellsOf(word).forEach((k, i) => {
      if (state.letters[k] !== answers[word.id][i]) { state.letters[k] = answers[word.id][i]; state.given[k] = true; }
    });
    state.helped[word.id] = true;
    return closeWords(puzzle, answers, state);
  }

  function wrongCells(puzzle, answers, state) {
    const wrong = new Set();
    for (const w of puzzle.words) cellsOf(w).forEach((k, i) => {
      if (state.letters[k] && state.letters[k] !== answers[w.id][i]) wrong.add(k);
    });
    return [...wrong];
  }

  function clear(puzzle, state) {
    for (const k of Object.keys(state.letters)) if (!isLocked(puzzle, state, k)) delete state.letters[k];
  }

  const solved = state => Object.values(state.closed).filter(x => x === 'solved').length;
  const finished = (puzzle, state) => puzzle.words.every(w => state.closed[w.id]);

  /* What the grid looks like after the first n guesses of an AI reader. */
  function replay(puzzle, answers, attempts, n) {
    const letters = {}, words = Object.fromEntries(puzzle.words.map(w => [w.id, w]));
    let wrong = null;
    attempts.slice(0, n).forEach((a, i) => {
      const cells = cellsOf(words[a.word]), right = a.guess === answers[a.word];
      if (right) cells.forEach((k, j) => { letters[k] = a.guess[j]; });
      if (i === n - 1 && !right && a.guess.length === cells.length)
        wrong = Object.fromEntries(cells.map((k, j) => [k, a.guess[j]]));
    });
    return { letters, wrong, current: n ? attempts[n - 1].word : null };
  }

  const api = { key, cellsOf, newState, closeWords, isLocked, type, hint, reveal, wrongCells, clear, solved, finished, replay };
  if (typeof module !== 'undefined') module.exports = api; else root.Game = api;
})(this);
