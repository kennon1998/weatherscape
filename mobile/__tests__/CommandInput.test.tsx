import { fireEvent, render, screen } from '@testing-library/react-native';

import { CommandInput } from '../src/components/CommandInput';
import { HELP_TEXT, UNKNOWN_TEXT } from '../src/lib/commands';

async function type(text: string) {
  const input = screen.getByLabelText('Command');
  await fireEvent.changeText(input, text);
  await fireEvent(input, 'submitEditing');
}

test('a command picks the matching visible choice', async () => {
  const onChoose = jest.fn();
  await render(<CommandInput choiceCount={3} onChoose={onChoose} />);
  await type('/right');
  expect(onChoose).toHaveBeenCalledWith(2);
  expect(screen.getByLabelText('Command').props.value).toBe('');
});

test('unknown input shows the in-character hint and chooses nothing', async () => {
  const onChoose = jest.fn();
  await render(<CommandInput choiceCount={2} onChoose={onChoose} />);
  await type('/right');
  expect(onChoose).not.toHaveBeenCalled();
  expect(screen.getByText(UNKNOWN_TEXT)).toBeTruthy();
});

test('/help explains the commands', async () => {
  await render(<CommandInput choiceCount={2} onChoose={jest.fn()} />);
  await type('/help');
  expect(screen.getByText(HELP_TEXT)).toBeTruthy();
});
