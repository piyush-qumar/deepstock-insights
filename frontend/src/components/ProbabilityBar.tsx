import React from 'react';
import {StyleSheet, View} from 'react-native';
import {colors, signalColor} from '../theme';
import type {Signal} from '../types';

const ProbabilityBar = ({
  probability,
  signal,
  height = 6,
}: {
  probability: number;
  signal: Signal;
  height?: number;
}) => (
  <View style={[styles.track, {height, borderRadius: height}]}>
    <View
      style={{
        width: `${Math.round(probability * 100)}%`,
        height,
        borderRadius: height,
        backgroundColor: signalColor(signal),
      }}
    />
  </View>
);

const styles = StyleSheet.create({
  track: {backgroundColor: colors.border, overflow: 'hidden'},
});

export default ProbabilityBar;
