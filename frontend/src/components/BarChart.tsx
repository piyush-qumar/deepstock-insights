import React from 'react';
import {StyleSheet, Text, View} from 'react-native';
import {colors} from '../theme';

interface Props {
  labels: string[];
  values: (number | null)[];
  format: (v: number | null) => string;
  height?: number;
}

/** Minimal bar chart built from Views; negative values hang below a zero line. */
const BarChart = ({labels, values, format, height = 110}: Props) => {
  const nums = values.map(v => v ?? 0);
  const max = Math.max(...nums.map(v => Math.max(v, 0)), 0);
  const min = Math.min(...nums.map(v => Math.min(v, 0)), 0);
  const span = max - min || 1;
  const zero = (max / span) * height;

  return (
    <View style={styles.row}>
      {values.map((v, i) => {
        const h = (Math.abs(v ?? 0) / span) * height;
        const negative = (v ?? 0) < 0;
        return (
          <View key={labels[i]} style={styles.col}>
            <Text style={styles.value} numberOfLines={1}>
              {format(v)}
            </Text>
            <View style={{height}}>
              <View
                style={[
                  styles.bar,
                  {height: Math.max(h, 2), top: negative ? zero : zero - h},
                  {backgroundColor: negative ? colors.bearish : colors.accent},
                ]}
              />
              <View style={[styles.zero, {top: zero}]} />
            </View>
            <Text style={styles.label}>{labels[i]}</Text>
          </View>
        );
      })}
    </View>
  );
};

const styles = StyleSheet.create({
  row: {flexDirection: 'row', justifyContent: 'space-between'},
  col: {flex: 1, alignItems: 'center', marginHorizontal: 3},
  bar: {position: 'absolute', left: '20%', right: '20%', borderRadius: 4},
  zero: {
    position: 'absolute',
    left: 0,
    right: 0,
    height: 1,
    backgroundColor: colors.border,
  },
  value: {color: colors.muted, fontSize: 9, marginBottom: 4},
  label: {color: colors.muted, fontSize: 10, marginTop: 4},
});

export default BarChart;
