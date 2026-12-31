// Run: node --test tests/test_game.js
const test = require('node:test'), assert = require('node:assert');
const G = require('../web_src/game.js');
//  CAT across, CUP down, share the C.
const puzzle = { words: [{ id: '1A', dir: 'across', row: 1, col: 1, length: 3 }, { id: '1D', dir: 'down', row: 1, col: 1, length: 3 }] };
const answers = { '1A': 'CAT', '1D': 'CUP' };
const [across, down] = puzzle.words;
const write = (s, word, text) => G.cellsOf(word).flatMap((k, i) => G.type(puzzle, answers, s, k, text[i]));

test('a word you finish yourself is solved and then locked', () => {
  const s = G.newState();
  assert.deepEqual(write(s, across, 'CAT'), ['1A']);
  assert.equal(G.solved(s), 1);
  G.type(puzzle, answers, s, '1,2', 'X');
  assert.equal(s.letters['1,2'], 'A');
});
test('a wrong word does not close, and check finds the wrong letter', () => {
  const s = G.newState();
  assert.deepEqual(write(s, across, 'CAR'), []);
  assert.deepEqual(G.wrongCells(puzzle, answers, s), ['1,3']);
});
test('a hint gives one letter and the word does not count as solved', () => {
  const s = G.newState();
  assert.equal(G.hint(puzzle, answers, s, across, '1,2').cell, '1,2');
  assert.deepEqual(Object.keys(s.letters), ['1,2']);
  write(s, across, 'CAT');
  assert.equal(s.closed['1A'], 'helped');
  assert.equal(G.solved(s), 0);
});
test('hints finish a word one letter at a time', () => {
  const s = G.newState();
  for (let i = 0; i < 3; i++) G.hint(puzzle, answers, s, across, null);
  assert.equal(s.closed['1A'], 'helped');
});
test('a revealed word is not solved, but a crossing word still can be', () => {
  const s = G.newState();
  assert.deepEqual(G.reveal(puzzle, answers, s, across), ['1A']);
  assert.equal(G.solved(s), 0);
  G.type(puzzle, answers, s, '2,1', 'U'); G.type(puzzle, answers, s, '3,1', 'P');
  assert.equal(s.closed['1D'], 'solved');
  assert.equal(G.finished(puzzle, s), true);
});
test('clear keeps finished words and removes the rest', () => {
  const s = G.newState();
  write(s, across, 'CAT'); G.type(puzzle, answers, s, '2,1', 'X');
  G.clear(puzzle, s);
  assert.deepEqual(s.letters, { '1,1': 'C', '1,2': 'A', '1,3': 'T' });
});
test('replay shows right words, and a wrong guess only while it is the current one', () => {
  const tries = [{ word: '1D', guess: 'COP' }, { word: '1A', guess: 'CAT' }];
  assert.deepEqual(G.replay(puzzle, answers, tries, 1), { letters: {}, wrong: { '1,1': 'C', '2,1': 'O', '3,1': 'P' }, current: '1D' });
  const end = G.replay(puzzle, answers, tries, 2);
  assert.equal(end.wrong, null);
  assert.equal(end.letters['1,2'], 'A');
});
