import { fireEvent, screen } from '@testing-library/react-native';

import StartScreen from '../app/index';
import { renderWithQuery } from './test-utils';

jest.mock('expo-router', () => ({ useRouter: () => ({ push: jest.fn() }) }));
jest.mock('../src/lib/location', () => ({
  ...jest.requireActual('../src/lib/location'),
  hasLocationPermission: jest.fn().mockResolvedValue(false),
}));

test('start screen shows the title and the three ways to play', async () => {
  await renderWithQuery(<StartScreen />);
  expect(screen.getByRole('header')).toHaveTextContent('WEATHERSCAPE');
  expect(screen.getByLabelText('Use my location')).toBeTruthy();
  expect(screen.getByLabelText('Pick a city')).toBeTruthy();
  expect(screen.getByLabelText('Practice mode')).toBeTruthy();
});

test('practice mode offers all 8 weathers and a tremor toggle', async () => {
  await renderWithQuery(<StartScreen />);
  await fireEvent.press(screen.getByLabelText('Practice mode'));
  for (const label of [
    'Clear',
    'Cloudy',
    'Rain',
    'Snow',
    'Thunderstorm',
    'Wind',
    'Fog',
    'Extreme heat',
  ]) {
    expect(screen.getByText(new RegExp(`${label}$`))).toBeTruthy();
  }
  expect(screen.getByLabelText('Tremor')).toBeTruthy();
});

test('starting a run while offline shows the Master line screen', async () => {
  const { api, OfflineError } = jest.requireActual('../src/api/client');
  jest.spyOn(api, 'createRun').mockRejectedValue(new OfflineError());
  await renderWithQuery(<StartScreen />);
  await fireEvent.press(screen.getByLabelText('Practice mode'));
  await fireEvent.press(screen.getByLabelText('Start practice'));
  expect(await screen.findByText("📞 The Master's line is down")).toBeTruthy();
  await fireEvent.press(screen.getByLabelText('Retry'));
  expect(await screen.findByText('WEATHERSCAPE')).toBeTruthy();
});
