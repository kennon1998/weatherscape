import { fireEvent, render, screen } from '@testing-library/react-native';

import { ChoiceList } from '../src/components/ChoiceList';

const choices = [
  { id: 'left', text: 'Go left' },
  { id: 'boat', text: 'Take the boat' },
];

test('numbers each choice and sends its id', async () => {
  const onChoose = jest.fn();
  await render(<ChoiceList choices={choices} onChoose={onChoose} />);
  expect(screen.getByText('1. Go left')).toBeTruthy();
  await fireEvent.press(screen.getByLabelText('Choice 2: Take the boat'));
  expect(onChoose).toHaveBeenCalledWith('boat');
});

test('disabled choices do nothing', async () => {
  const onChoose = jest.fn();
  await render(<ChoiceList choices={choices} onChoose={onChoose} disabled />);
  await fireEvent.press(screen.getByLabelText('Choice 1: Go left'));
  expect(onChoose).not.toHaveBeenCalled();
});
