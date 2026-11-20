import { render, screen } from '@testing-library/react-native';

import StartScreen from '../app/index';

test('start screen shows the title', async () => {
  await render(<StartScreen />);
  expect(screen.getByRole('header')).toHaveTextContent('WEATHERSCAPE');
});
