import { screen } from '@testing-library/react-native';

import EndingsScreen from '../app/endings';
import { api, OfflineError } from '../src/api/client';
import { renderWithQuery } from './test-utils';

jest.mock('../src/api/client', () => ({
  ...jest.requireActual('../src/api/client'),
  api: { endings: jest.fn() },
}));

test('found endings show the date, locked ones show a weather hint', async () => {
  jest.mocked(api.endings).mockResolvedValue([
    { key: 'troll', name: "The Troll's Wish", found_at: '2026-11-20T12:00:00Z' },
    { key: 'gods', name: 'Favor of the Gods', found_at: null },
  ]);
  await renderWithQuery(<EndingsScreen />);

  expect(await screen.findByText("🏆 The Troll's Wish")).toBeTruthy();
  expect(screen.getByText(/^Found /)).toBeTruthy();
  expect(screen.getByText('1 of 2 found')).toBeTruthy();
  expect(screen.getByText('🔒 Locked')).toBeTruthy();
  expect(screen.getByText('The gods only listen when it rains.')).toBeTruthy();
  expect(screen.queryByText(/Favor of the Gods/)).toBeNull(); // locked names stay secret
});

test('offline shows the Master line message with Retry', async () => {
  jest.mocked(api.endings).mockRejectedValue(new OfflineError());
  await renderWithQuery(<EndingsScreen />);
  expect(await screen.findByText("📞 The Master's line is down")).toBeTruthy();
  expect(screen.getByLabelText('Retry')).toBeTruthy();
});
