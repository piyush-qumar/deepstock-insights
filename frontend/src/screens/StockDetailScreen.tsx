import React, {useCallback, useEffect, useState} from 'react';
import {ScrollView, StyleSheet, Text, View} from 'react-native';
import type {NativeStackScreenProps} from '@react-navigation/native-stack';
import {api} from '../api/client';
import BarChart from '../components/BarChart';
import ProbabilityBar from '../components/ProbabilityBar';
import SignalPill from '../components/SignalPill';
import {ErrorState, Loading} from '../components/StateView';
import type {RootStackParamList} from '../navigation';
import {colors, crore, pct, signalColor, signedPct} from '../theme';
import type {Driver, StockDetail} from '../types';

type Props = NativeStackScreenProps<RootStackParamList, 'Stock'>;

const KEY_METRICS: {
  key: string;
  label: string;
  format: (v: number | null) => string;
}[] = [
  {key: 'sales_growth_1y', label: 'Sales growth', format: signedPct},
  {key: 'profit_growth_1y', label: 'Profit growth', format: signedPct},
  {
    key: 'opm',
    label: 'Operating margin',
    format: v => (v === null ? '—' : `${v.toFixed(0)}%`),
  },
  {
    key: 'roce',
    label: 'ROCE',
    format: v => (v === null ? '—' : `${v.toFixed(0)}%`),
  },
  {
    key: 'debt_to_equity',
    label: 'Debt / equity',
    format: v => (v === null ? '—' : v.toFixed(2)),
  },
  {
    key: 'promoter_pct',
    label: 'Promoter holding',
    format: v => (v === null ? '—' : `${v.toFixed(1)}%`),
  },
];

const DriverRow = ({d, maxImpact}: {d: Driver; maxImpact: number}) => {
  const positive = d.impact > 0;
  const width = `${Math.max(
    (Math.abs(d.impact) / maxImpact) * 100,
    4,
  )}%` as const;
  return (
    <View style={styles.driver}>
      <View style={styles.driverHead}>
        <Text style={styles.driverLabel}>{d.label}</Text>
        <Text
          style={[
            styles.driverImpact,
            {color: positive ? colors.bullish : colors.bearish},
          ]}>
          {positive ? '+' : '−'}
          {Math.abs(d.impact * 100).toFixed(1)} pts
        </Text>
      </View>
      <View style={styles.driverTrack}>
        <View
          style={[
            styles.driverFill,
            {
              width,
              backgroundColor: positive ? colors.bullish : colors.bearish,
            },
          ]}
        />
      </View>
    </View>
  );
};

const StockDetailScreen = ({route, navigation}: Props) => {
  const {symbol, name} = route.params;
  const [stock, setStock] = useState<StockDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    api
      .getStock(symbol)
      .then(setStock)
      .catch(e => setError((e as Error).message));
  }, [symbol]);

  useEffect(() => {
    navigation.setOptions({title: symbol});
    load();
  }, [load, navigation, symbol]);

  if (error) {
    return <ErrorState message={error} onRetry={load} />;
  }
  if (!stock) {
    return <Loading />;
  }

  const years = stock.history.years.map(y => `FY${String(y).slice(2)}`);
  const maxImpact = Math.max(
    ...stock.drivers.map(d => Math.abs(d.impact)),
    0.01,
  );

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <Text style={styles.name}>{name}</Text>

      <View style={styles.card}>
        <View style={styles.headRow}>
          <Text style={[styles.bigProb, {color: signalColor(stock.signal)}]}>
            {pct(stock.probability)}
          </Text>
          <SignalPill signal={stock.signal} />
        </View>
        <Text style={styles.muted}>
          Model-estimated chance that {stock.target} net profit exceeds{' '}
          {stock.as_of}.
        </Text>
        <View style={styles.spacer} />
        <ProbabilityBar
          probability={stock.probability}
          signal={stock.signal}
          height={8}
        />
      </View>

      <Text style={styles.section}>Why the model thinks so</Text>
      <View style={styles.card}>
        {stock.drivers.length === 0 ? (
          <Text style={styles.muted}>
            No single factor stands out; this stock looks close to average.
          </Text>
        ) : (
          stock.drivers.map(d => (
            <DriverRow key={d.feature} d={d} maxImpact={maxImpact} />
          ))
        )}
        <Text style={[styles.muted, styles.footnote]}>
          Impact = how much the probability changes if that factor were reset to
          a typical company's value.
        </Text>
      </View>

      <Text style={styles.section}>Sales (₹ Cr)</Text>
      <View style={styles.card}>
        <BarChart labels={years} values={stock.history.sales} format={crore} />
      </View>

      <Text style={styles.section}>Net profit (₹ Cr)</Text>
      <View style={styles.card}>
        <BarChart
          labels={years}
          values={stock.history.net_profit}
          format={crore}
        />
      </View>

      <Text style={styles.section}>Key metrics · {stock.as_of}</Text>
      <View style={[styles.card, styles.grid]}>
        {KEY_METRICS.map(m => (
          <View key={m.key} style={styles.metric}>
            <Text style={styles.metricValue}>
              {m.format(stock.metrics[m.key] ?? null)}
            </Text>
            <Text style={styles.metricLabel}>{m.label}</Text>
          </View>
        ))}
      </View>

      <Text style={styles.disclaimer}>
        A statistical estimate from historical fundamentals, not investment
        advice.
      </Text>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: {flex: 1, backgroundColor: colors.bg},
  content: {padding: 16, paddingBottom: 40},
  name: {color: colors.muted, fontSize: 14, marginBottom: 10},
  card: {
    backgroundColor: colors.card,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: colors.border,
    padding: 14,
  },
  headRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  bigProb: {fontSize: 40, fontWeight: '800'},
  muted: {color: colors.muted, fontSize: 13, lineHeight: 18},
  spacer: {height: 12},
  section: {
    color: colors.text,
    fontWeight: '700',
    fontSize: 15,
    marginTop: 22,
    marginBottom: 8,
  },
  driver: {marginBottom: 12},
  driverHead: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 5,
  },
  driverLabel: {color: colors.text, fontSize: 13, flex: 1, marginRight: 8},
  driverImpact: {fontSize: 13, fontWeight: '700'},
  driverTrack: {height: 4, backgroundColor: colors.border, borderRadius: 2},
  driverFill: {height: 4, borderRadius: 2},
  footnote: {fontSize: 11, marginTop: 4},
  grid: {flexDirection: 'row', flexWrap: 'wrap'},
  metric: {width: '50%', paddingVertical: 8},
  metricValue: {color: colors.text, fontSize: 18, fontWeight: '700'},
  metricLabel: {color: colors.muted, fontSize: 12, marginTop: 2},
  disclaimer: {
    color: colors.muted,
    fontSize: 11,
    textAlign: 'center',
    marginTop: 24,
  },
});

export default StockDetailScreen;
