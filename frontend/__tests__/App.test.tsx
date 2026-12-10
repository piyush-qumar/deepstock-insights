/**
 * @format
 */

import React from 'react';
import ReactTestRenderer from 'react-test-renderer';
import App from '../App';

const page = {
  total: 1,
  items: [
    {
      symbol: 'LUPIN',
      name: 'Lupin Limited',
      as_of: 'FY2025',
      target: 'FY2026',
      probability: 0.72,
      signal: 'bullish',
      sales_growth_1y: 0.13,
      profit_growth_1y: 0.7,
    },
  ],
};

beforeEach(() => {
  jest.useFakeTimers();
  global.fetch = jest.fn(() =>
    Promise.resolve({ok: true, json: () => Promise.resolve(page)}),
  ) as jest.Mock;
});

test('renders stocks from the API', async () => {
  let tree: ReactTestRenderer.ReactTestRenderer;
  await ReactTestRenderer.act(async () => {
    tree = ReactTestRenderer.create(<App />);
  });
  // Flush the search debounce, then let the mocked fetch resolve.
  await ReactTestRenderer.act(async () => {
    jest.runOnlyPendingTimers();
  });
  await ReactTestRenderer.act(async () => {});
  expect(global.fetch).toHaveBeenCalledWith(
    expect.stringContaining('/stocks?'),
  );
  const texts = tree!.root
    .findAll(node => typeof node.props.children === 'string')
    .map(node => node.props.children);
  expect(texts).toContain('LUPIN');
});
