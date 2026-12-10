export type Signal = 'bullish' | 'neutral' | 'bearish';

export interface StockSummary {
  symbol: string;
  name: string;
  as_of: string;
  target: string;
  probability: number;
  signal: Signal;
  sales_growth_1y: number | null;
  profit_growth_1y: number | null;
}

export interface Driver {
  feature: string;
  label: string;
  value: number;
  impact: number;
}

export interface StockDetail
  extends Omit<StockSummary, 'sales_growth_1y' | 'profit_growth_1y'> {
  drivers: Driver[];
  metrics: Record<string, number | null>;
  history: {
    years: number[];
    sales: (number | null)[];
    net_profit: (number | null)[];
    opm: (number | null)[];
    roce: (number | null)[];
  };
}

interface Scores {
  auc: number;
  accuracy: number;
  brier: number;
}

export interface ModelCard {
  trained_at: string;
  task: string;
  model: string;
  n_companies: number;
  n_training_rows: number;
  n_features: number;
  train_years: string;
  thresholds: {bullish: number; bearish: number};
  backtest: {
    per_year: ({
      test_year: string;
      n_test: number;
      positive_rate: number;
    } & Record<'gbm' | 'logreg' | 'momentum' | 'base_rate', Scores>)[];
    mean_auc_by_year: Record<string, number>;
    signal_buckets: Record<
      Signal,
      {share_of_stocks: number; actual_growth_rate: number | null}
    >;
    base_rate: number;
  };
  feature_importance: {feature: string; label: string; importance: number}[];
  signal_counts: Partial<Record<Signal, number>>;
}
