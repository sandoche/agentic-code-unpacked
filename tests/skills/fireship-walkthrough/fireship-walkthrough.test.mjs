import test from 'node:test';
import assert from 'node:assert/strict';
import { prepareStoryboard, renderTranscript } from '../../../skills/fireship-walkthrough/scripts/fireship-walkthrough.mjs';

test('video code frames use absolute lines on the cited side of the diff', () => {
  const context = {
    source: { head: 'after' },
    files: [{ id: 'handler', path: 'handler.js', content: 'one\nnew\nthree', baseContent: 'one\nold\nthree' }],
    evidence: [{ id: 'before', fileId: 'handler', startLine: 2, endLine: 3, side: 'base' }],
  };
  const board = {
    schemaVersion: 1,
    title: 'The old branch',
    shots: [{ title: 'Before the change', kind: 'code', lines: [2, 2], evidence: ['before'], cues: ['Look at the old value.'] }],
  };
  const prepared = prepareStoryboard(context, board);
  assert.deepEqual(prepared.shots[0].code, ['old']);
  const transcript = renderTranscript(context, prepared);
  assert.match(transcript, /href="#source-before"/);
  assert.match(transcript, /id="source-before"/);
  assert.match(transcript, /<pre>old\nthree<\/pre>/);
  board.shots[0].lines = [1, 2];
  assert.throws(() => prepareStoryboard(context, board), /inside the first evidence reference/);
});
