import React from 'react';
import {StyleSheet, Text, View} from 'react-native';
import {signalColor} from '../theme';
import type {Signal} from '../types';

const SignalPill = ({signal}: {signal: Signal}) => (
  <View style={[styles.pill, {borderColor: signalColor(signal)}]}>
    <Text style={[styles.text, {color: signalColor(signal)}]}>
      {signal.toUpperCase()}
    </Text>
  </View>
);

const styles = StyleSheet.create({
  pill: {
    borderWidth: 1,
    borderRadius: 999,
    paddingHorizontal: 10,
    paddingVertical: 3,
  },
  text: {fontSize: 11, fontWeight: '700', letterSpacing: 0.8},
});

export default SignalPill;
