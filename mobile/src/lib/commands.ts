// The 2020 prototype's command line: /left, /straight, /right, a choice number, or /help.

export type Command = { kind: 'choose'; index: number } | { kind: 'help' } | { kind: 'unknown' };

const WORDS = new Map([
  ['left', 0],
  ['straight', 1],
  ['right', 2],
]);

export const HELP_TEXT =
  'Type /left, /straight or /right for the first, second or third choice, or type a choice number.';
export const UNKNOWN_TEXT = "The Master doesn't understand that. Try /left, /straight or /right.";

export function parseCommand(input: string, choiceCount: number): Command {
  const word = input.trim().toLowerCase().replace(/^\//, '');
  if (word === 'help') return { kind: 'help' };
  const index = WORDS.get(word) ?? (/^\d+$/.test(word) ? Number(word) - 1 : -1);
  return index >= 0 && index < choiceCount ? { kind: 'choose', index } : { kind: 'unknown' };
}
