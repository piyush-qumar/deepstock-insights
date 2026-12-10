import React from 'react';
import {StyleSheet, Text, View} from 'react-native';
import {colors, pct, signedPct} from '../theme';
import type {StockSummary} from '../types';
import ProbabilityBar from './ProbabilityBar';
import SignalPill from './SignalPill';

const StockCard = ({stock}: {stock: StockSummary}) => (
  <View style={styles.card}>
    <View style={styles.row}>
      <View style={styles.titleBlock}>
        <Text style={styles.symbol}>{stock.symbol}</Text>
        <Text style={styles.name} numberOfLines={1}>
          {stock.name}
        </Text>
      </View>
      <SignalPill signal={stock.signal} />
    </View>

    <View style={styles.probRow}>
      <Text style={styles.prob}>{pct(stock.probability)}</Text>
      <Text style={styles.probLabel}>
        chance profit grows in {stock.target}
      </Text>
    </View>
    <ProbabilityBar probability={stock.probability} signal={stock.signal} />

    <View style={styles.stats}>
      <Text style={styles.stat}>Sales {signedPct(stock.sales_growth_1y)}</Text>
      <Text style={styles.stat}>
        Profit {signedPct(stock.profit_growth_1y)}
      </Text>
      <Text style={styles.stat}>as of {stock.as_of}</Text>
    </View>
  </View>
);

const styles = StyleSheet.create({
  card: {
    backgroundColor: colors.card,
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: 14,
    padding: 14,
    marginHorizontal: 16,
    marginVertical: 6,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  titleBlock: {flex: 1, marginRight: 12},
  symbol: {color: colors.text, fontSize: 17, fontWeight: '700'},
  name: {color: colors.muted, fontSize: 13, marginTop: 2},
  probRow: {
    flexDirection: 'row',
    alignItems: 'baseline',
    marginTop: 12,
    marginBottom: 6,
  },
  prob: {color: colors.text, fontSize: 22, fontWeight: '700', marginRight: 8},
  probLabel: {color: colors.muted, fontSize: 12},
  stats: {flexDirection: 'row', justifyContent: 'space-between', marginTop: 10},
  stat: {color: colors.muted, fontSize: 12},
});

export default StockCard;
