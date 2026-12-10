import React from 'react';
import {
  ActivityIndicator,
  Pressable,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import {API_URL} from '../api/client';
import {colors} from '../theme';

export const Loading = () => (
  <View style={styles.center}>
    <ActivityIndicator color={colors.accent} />
  </View>
);

export const ErrorState = ({
  message,
  onRetry,
}: {
  message: string;
  onRetry: () => void;
}) => (
  <View style={styles.center}>
    <Text style={styles.title}>Couldn't reach the API</Text>
    <Text style={styles.body}>
      {message}
      {'\n'}Is the backend running at {API_URL}?
    </Text>
    <Pressable style={styles.button} onPress={onRetry}>
      <Text style={styles.buttonText}>Retry</Text>
    </Pressable>
  </View>
);

const styles = StyleSheet.create({
  center: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
    backgroundColor: colors.bg,
  },
  title: {color: colors.text, fontSize: 17, fontWeight: '700', marginBottom: 8},
  body: {color: colors.muted, textAlign: 'center', lineHeight: 20},
  button: {
    marginTop: 16,
    backgroundColor: colors.accent,
    borderRadius: 10,
    paddingHorizontal: 20,
    paddingVertical: 10,
  },
  buttonText: {color: colors.bg, fontWeight: '700'},
});
