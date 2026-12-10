import {Platform} from 'react-native';
import type {ModelCard, Signal, StockDetail, StockSummary} from '../types';

// The Android emulator reaches the host machine at 10.0.2.2; iOS simulator uses localhost.
// For a physical device, set this to your machine's LAN IP.
export const API_URL =
  Platform.OS === 'android' ? 'http://10.0.2.2:8000' : 'http://localhost:8000';

async function get<T>(
  path: string,
  params: Record<string, string | number | undefined> = {},
): Promise<T> {
  const query = Object.entries(params)
    .filter(([, v]) => v !== undefined && v !== '')
    .map(
      ([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`,
    )
    .join('&');
  const res = await fetch(`${API_URL}${path}${query ? `?${query}` : ''}`);
  if (!res.ok) {
    throw new Error(`${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  listStocks: (opts: {
    q?: string;
    signal?: Signal;
    limit?: number;
    offset?: number;
  }) => get<{total: number; items: StockSummary[]}>('/stocks', opts),
  getStock: (symbol: string) =>
    get<StockDetail>(`/stocks/${encodeURIComponent(symbol)}`),
  getModel: () => get<ModelCard>('/model'),
};
