import React, {useCallback, useEffect, useState} from 'react';
import {ScrollView, StyleSheet, Text, View} from 'react-native';
import {api} from '../api/client';
import {ErrorState, Loading} from '../components/StateView';
import {colors, pct, signalColor} from '../theme';
import type {ModelCard, Signal} from '../types';

const MODELS = [
  {key: 'gbm', label: 'Gradient boosting', color: colors.accent},
  {key: 'logreg', label: 'Logistic regression', color: '#9b8cff'},
  {key: 'momentum', label: '"Growth continues" rule', color: colors.muted},
] as const;

const AUC_FLOOR = 0.4; // bars start here so differences near 0.5–0.7 are visible

const ModelScreen = () => {
  const [card, setCard] = useState<ModelCard | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    api
      .getModel()
      .then(setCard)
      .catch(e => setError((e as Error).message));
  }, []);
  useEffect(load, [load]);

  if (error) {
    return <ErrorState message={error} onRetry={load} />;
  }
  if (!card) {
    return <Loading />;
  }

  const {backtest} = card;
  const maxImportance = Math.max(
    ...card.feature_importance.map(f => f.importance),
  );

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <Text style={styles.title}>How the model is evaluated</Text>
      <Text style={styles.body}>
        {card.task} Trained on {card.n_training_rows.toLocaleString()}{' '}
        company-years ({card.train_years}) across{' '}
        {card.n_companies.toLocaleString()} NSE companies. Every score below is
        walk-forward: the model for each year only saw earlier years.
      </Text>

      <Text style={styles.section}>
        Do the signals separate winners from losers?
      </Text>
      <View style={styles.card}>
        {(['bullish', 'neutral', 'bearish'] as Signal[]).map(s => {
          const b = backtest.signal_buckets[s];
          return (
            <View key={s} style={styles.bucket}>
              <Text style={[styles.bucketName, {color: signalColor(s)}]}>
                {s}
              </Text>
              <View style={styles.bucketTrack}>
                <View
                  style={[
                    styles.bucketFill,
                    {
                      width: `${(b.actual_growth_rate ?? 0) * 100}%`,
                      backgroundColor: signalColor(s),
                    },
                  ]}
                />
              </View>
              <Text style={styles.bucketValue}>
                {pct(b.actual_growth_rate)}
              </Text>
            </View>
          );
        })}
        <Text style={styles.footnote}>
          Share of companies whose profit actually grew the following year, by
          the signal the model gave. Base rate: {pct(backtest.base_rate)}.
        </Text>
      </View>

      <Text style={styles.section}>Out-of-time AUC by year</Text>
      <View style={styles.card}>
        {backtest.per_year.map(row => (
          <View key={row.test_year} style={styles.yearBlock}>
            <Text style={styles.yearLabel}>
              {row.test_year} · {row.n_test} cos
            </Text>
            {MODELS.map(m => {
              const auc = row[m.key].auc;
              const w = Math.max(
                ((auc - AUC_FLOOR) / (1 - AUC_FLOOR)) * 100,
                2,
              );
              return (
                <View key={m.key} style={styles.aucRow}>
                  <View style={styles.aucTrack}>
                    <View
                      style={[
                        styles.fill,
                        {width: `${w}%`, backgroundColor: m.color},
                      ]}
                    />
                  </View>
                  <Text style={styles.aucValue}>{auc.toFixed(3)}</Text>
                </View>
              );
            })}
          </View>
        ))}
        <View style={styles.legend}>
          {MODELS.map(m => (
            <Text key={m.key} style={[styles.legendItem, {color: m.color}]}>
              ● {m.label} ({backtest.mean_auc_by_year[m.key].toFixed(3)} avg)
            </Text>
          ))}
        </View>
      </View>

      <Text style={styles.section}>What the model relies on</Text>
      <View style={styles.card}>
        {card.feature_importance.slice(0, 10).map(f => (
          <View key={f.feature} style={styles.featRow}>
            <Text style={styles.featLabel} numberOfLines={1}>
              {f.label}
            </Text>
            <View style={styles.featTrack}>
              <View
                style={[
                  styles.fill,
                  styles.accentFill,
                  {
                    width: `${Math.max(
                      (f.importance / maxImportance) * 100,
                      2,
                    )}%`,
                  },
                ]}
              />
            </View>
          </View>
        ))}
        <Text style={styles.footnote}>
          Permutation importance: drop in AUC when a feature is shuffled.
        </Text>
      </View>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: {flex: 1, backgroundColor: colors.bg},
  content: {padding: 16, paddingBottom: 40},
  title: {color: colors.text, fontSize: 20, fontWeight: '800'},
  body: {color: colors.muted, fontSize: 13, lineHeight: 19, marginTop: 6},
  section: {
    color: colors.text,
    fontWeight: '700',
    fontSize: 15,
    marginTop: 22,
    marginBottom: 8,
  },
  card: {
    backgroundColor: colors.card,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: colors.border,
    padding: 14,
  },
  bucket: {flexDirection: 'row', alignItems: 'center', marginBottom: 10},
  bucketName: {width: 70, fontWeight: '700', textTransform: 'capitalize'},
  bucketTrack: {
    flex: 1,
    height: 10,
    backgroundColor: colors.border,
    borderRadius: 5,
  },
  bucketFill: {height: 10, borderRadius: 5},
  fill: {height: 6, borderRadius: 3},
  accentFill: {backgroundColor: colors.accent},
  bucketValue: {
    color: colors.text,
    width: 46,
    textAlign: 'right',
    fontWeight: '700',
  },
  footnote: {color: colors.muted, fontSize: 11, marginTop: 6, lineHeight: 15},
  yearBlock: {marginBottom: 12},
  yearLabel: {color: colors.text, fontSize: 12, marginBottom: 4},
  aucRow: {flexDirection: 'row', alignItems: 'center', marginBottom: 3},
  aucTrack: {
    flex: 1,
    height: 6,
    backgroundColor: colors.border,
    borderRadius: 3,
  },
  aucValue: {color: colors.muted, fontSize: 11, width: 44, textAlign: 'right'},
  legend: {marginTop: 4},
  legendItem: {fontSize: 12, marginTop: 2},
  featRow: {flexDirection: 'row', alignItems: 'center', marginBottom: 8},
  featLabel: {color: colors.text, fontSize: 12, width: 150},
  featTrack: {
    flex: 1,
    height: 6,
    backgroundColor: colors.border,
    borderRadius: 3,
  },
});

export default ModelScreen;
