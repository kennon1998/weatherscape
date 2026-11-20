import { fireEvent, render, screen } from '@testing-library/react-native';

import type { ChooseResult } from '../src/api/client';
import { OutcomeSheet } from '../src/components/OutcomeSheet';

const base: ChooseResult = {
  outcome: 'move',
  message: null,
  run: {
    id: 'r1',
    status: 'active',
    current_room: 1,
    moves: 4,
    deaths: 1,
    weather_state: 'clear',
    weather_source: 'practice',
    tremor: false,
    location_name: null,
    visited_rooms: [1],
    created_at: '2026-11-20T00:00:00Z',
  },
  room: {
    id: 1,
    name: 'Starting Room',
    region: 'hub',
    region_name: 'The Entrance',
    description: 'A room.',
    choices: [],
    weather_state: 'clear',
  },
};

const handlers = () => ({ onClose: jest.fn(), onSeeEndings: jest.fn(), onPlayAgain: jest.fn() });

test('death shows an icon and the word, not just red', async () => {
  const h = handlers();
  await render(<OutcomeSheet result={{ ...base, outcome: 'death', message: 'Splash.' }} {...h} />);
  expect(screen.getByRole('header')).toHaveTextContent('☠️ You died');
  expect(screen.getByText('Splash.')).toBeTruthy();
  await fireEvent.press(screen.getByText('Try again'));
  expect(h.onClose).toHaveBeenCalled();
});

test('win shows the ending name, moves and both buttons', async () => {
  const h = handlers();
  const win: ChooseResult = { ...base, outcome: 'win', message: 'A troll.', ending: 'troll' };
  await render(<OutcomeSheet result={win} endingName="The Troll's Wish" {...h} />);
  expect(screen.getByRole('header')).toHaveTextContent('🏆 You won!');
  expect(screen.getByText("The Troll's Wish")).toBeTruthy();
  expect(screen.getByText('4 moves · 1 deaths')).toBeTruthy();
  await fireEvent.press(screen.getByText('See endings'));
  expect(h.onSeeEndings).toHaveBeenCalled();
  await fireEvent.press(screen.getByText('Play again'));
  expect(h.onPlayAgain).toHaveBeenCalled();
});

test('restart is neutral and continues', async () => {
  const h = handlers();
  await render(<OutcomeSheet result={{ ...base, outcome: 'restart' }} {...h} />);
  expect(screen.getByRole('header')).toHaveTextContent(/Back to the start/);
  await fireEvent.press(screen.getByText('Continue'));
  expect(h.onClose).toHaveBeenCalled();
});

test.each(['move', 'nothing', 'blocked'] as const)('%s gets a toast, not a sheet', async (o) => {
  await render(<OutcomeSheet result={{ ...base, outcome: o }} {...handlers()} />);
  expect(screen.queryByRole('header')).toBeNull();
});
