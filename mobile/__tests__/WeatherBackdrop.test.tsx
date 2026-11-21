import { render, screen } from '@testing-library/react-native';

import { WeatherBackdrop } from '../src/components/WeatherBackdrop';
import { WEATHER_STATES } from '../src/lib/weather';

test.each(WEATHER_STATES)('%s backdrop renders and is labelled', async (state) => {
  await render(<WeatherBackdrop state={state} />);
  expect(screen.getByRole('image')).toBeTruthy();
});
