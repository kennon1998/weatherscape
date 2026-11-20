import { parseCommand } from '../src/lib/commands';

test.each([
  ['/left', 3, { kind: 'choose', index: 0 }],
  ['/straight', 3, { kind: 'choose', index: 1 }],
  ['/right', 3, { kind: 'choose', index: 2 }],
  ['  /RIGHT  ', 3, { kind: 'choose', index: 2 }],
  ['left', 2, { kind: 'choose', index: 0 }],
  ['1', 2, { kind: 'choose', index: 0 }],
  ['/2', 2, { kind: 'choose', index: 1 }],
  ['4', 4, { kind: 'choose', index: 3 }],
  ['/help', 2, { kind: 'help' }],
  ['HELP', 2, { kind: 'help' }],
])('%s with %i choices', (input, count, expected) => {
  expect(parseCommand(input, count)).toEqual(expected);
});

test.each([
  ['/right', 2], // only two choices visible
  ['3', 2],
  ['0', 2],
  ['-1', 2],
  ['1.5', 2],
  ['', 2],
  ['/dance', 2],
  ['constructor', 3], // no prototype keys
  ['/left', 0],
])('%s with %i choices is unknown', (input, count) => {
  expect(parseCommand(input, count)).toEqual({ kind: 'unknown' });
});
