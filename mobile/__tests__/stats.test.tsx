import { screen } from '@testing-library/react-native';

import StatsScreen, { deadliestByWeather } from '../app/stats';
import { api } from '../src/api/client';
import { renderWithQuery } from './test-utils';

jest.mock('../src/api/client', () => ({
  ...jest.requireActual('../src/api/client'),
  api: { stats: jest.fn() },
}));

const deaths = [
  { room_id: 2, room_name: 'Lake', weather_state: 'rain', deaths: 5 },
  { room_id: 3, room_name: 'Armory', weather_state: 'rain', deaths: 9 },
  { room_id: 25, room_name: 'Ramparts', weather_state: 'wind', deaths: 3 },
] as const;

test('picks the deadliest room per weather, in weather order', () => {
  expect(deadliestByWeather([...deaths]).map((d) => d.room_name)).toEqual(['Armory', 'Ramparts']);
});

test('shows the stat tiles and one labelled row per weather', async () => {
  jest.mocked(api.stats).mockResolvedValue({
    deaths: [...deaths],
    most_found_ending: { key: 'troll', name: "The Troll's Wish", count: 12 },
    average_moves_to_win: 6.5,
  });
  await renderWithQuery(<StatsScreen />);
  expect(await screen.findByText("The Troll's Wish")).toBeTruthy();
  expect(screen.getByText('6.5')).toBeTruthy();
  expect(screen.getByLabelText('Rain: Armory, 9 deaths')).toBeTruthy();
  expect(screen.getByLabelText('Wind: Ramparts, 3 deaths')).toBeTruthy();
  expect(screen.queryByLabelText(/Lake/)).toBeNull();
});

test('empty stats read sensibly', async () => {
  jest.mocked(api.stats).mockResolvedValue({
    deaths: [],
    most_found_ending: null,
    average_moves_to_win: null,
  });
  await renderWithQuery(<StatsScreen />);
  expect(await screen.findByText('Nobody has died yet. Give it time.')).toBeTruthy();
});
