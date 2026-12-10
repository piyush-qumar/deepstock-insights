import type {Signal} from './types';

export const colors = {
  bg: '#0f1115',
  card: '#181b22',
  border: '#262a33',
  text: '#e8eaed',
  muted: '#8b919c',
  accent: '#7aa2ff',
  bullish: '#2fbf71',
  bearish: '#f05d5e',
  neutral: '#c9a227',
};

export const signalColor = (s: Signal) => colors[s];

export const pct = (v: number | null | undefined, digits = 0) =>
  v === null || v === undefined || Number.isNaN(v)
    ? '—'
    : `${(v * 100).toFixed(digits)}%`;

export const signedPct = (v: number | null | undefined) =>
  v === null || v === undefined
    ? '—'
    : `${v > 0 ? '+' : ''}${(v * 100).toFixed(0)}%`;

/** Screener reports values in ₹ crore. */
export const crore = (v: number | null | undefined) => {
  if (v === null || v === undefined) {
    return '—';
  }
  const abs = Math.abs(v);
  const text =
    abs >= 1e5
      ? `${(v / 1e5).toFixed(1)}L`
      : abs >= 1e3
      ? `${(v / 1e3).toFixed(1)}K`
      : v.toFixed(0);
  return `₹${text} Cr`;
};
