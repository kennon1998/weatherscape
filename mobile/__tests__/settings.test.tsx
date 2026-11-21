import { screen } from '@testing-library/react-native';

import SettingsScreen from '../app/settings';
import { api } from '../src/api/client';
import { renderWithQuery } from './test-utils';

jest.mock('../src/api/client', () => ({
  ...jest.requireActual('../src/api/client'),
  api: { meta: jest.fn() },
}));

const meta = (features: { stats: boolean; narrator: boolean; notifications: boolean }) => ({
  regions: {},
  endings: {},
  weather_states: [],
  features,
});

test('extras only appear when the server turns them on', async () => {
  jest
    .mocked(api.meta)
    .mockResolvedValue(meta({ stats: true, narrator: false, notifications: false }));
  await renderWithQuery(<SettingsScreen />);
  expect(await screen.findByLabelText('Delete my data')).toBeTruthy();
  expect(screen.queryByLabelText('AI narrator')).toBeNull();
  expect(screen.queryByLabelText('Weather alerts')).toBeNull();
});

test('narrator and alerts toggles show when enabled', async () => {
  jest
    .mocked(api.meta)
    .mockResolvedValue(meta({ stats: true, narrator: true, notifications: true }));
  await renderWithQuery(<SettingsScreen />);
  expect(await screen.findByLabelText('AI narrator')).toBeTruthy();
  expect(screen.getByLabelText('Weather alerts')).toBeTruthy();
  expect(screen.getByText(/This repository is a 2026 ground up rebuild/)).toBeTruthy();
});
