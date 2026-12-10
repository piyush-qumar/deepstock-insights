import React, {useCallback, useEffect, useRef, useState} from 'react';
import {
  FlatList,
  Pressable,
  RefreshControl,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import {useNavigation} from '@react-navigation/native';
import type {NativeStackNavigationProp} from '@react-navigation/native-stack';
import {api} from '../api/client';
import StockCard from '../components/StockCard';
import {ErrorState, Loading} from '../components/StateView';
import type {RootStackParamList} from '../navigation';
import {colors, signalColor} from '../theme';
import type {Signal, StockSummary} from '../types';

const PAGE = 30;
const FILTERS: (Signal | undefined)[] = [
  undefined,
  'bullish',
  'neutral',
  'bearish',
];

const HomeScreen = () => {
  const navigation =
    useNavigation<NativeStackNavigationProp<RootStackParamList, 'Home'>>();
  const [query, setQuery] = useState('');
  const [signal, setSignal] = useState<Signal | undefined>();
  const [items, setItems] = useState<StockSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const requestId = useRef(0);

  const load = useCallback(
    async (offset: number) => {
      const id = ++requestId.current; // ignore stale responses when the user types fast
      try {
        const res = await api.listStocks({
          q: query,
          signal,
          limit: PAGE,
          offset,
        });
        if (id !== requestId.current) {
          return;
        }
        setItems(prev => (offset === 0 ? res.items : [...prev, ...res.items]));
        setTotal(res.total);
        setError(null);
      } catch (e) {
        if (id === requestId.current) {
          setError((e as Error).message);
        }
      } finally {
        if (id === requestId.current) {
          setLoading(false);
          setRefreshing(false);
        }
      }
    },
    [query, signal],
  );

  useEffect(() => {
    const t = setTimeout(() => load(0), 250); // debounce search
    return () => clearTimeout(t);
  }, [load]);

  if (loading && items.length === 0 && !error) {
    return <Loading />;
  }
  if (error && items.length === 0) {
    return (
      <ErrorState
        message={error}
        onRetry={() => {
          setLoading(true);
          load(0);
        }}
      />
    );
  }

  return (
    <View style={styles.container}>
      <Pressable
        style={styles.banner}
        onPress={() => navigation.navigate('Model')}>
        <Text style={styles.bannerTitle}>
          Earnings outlook for {total.toLocaleString()} NSE stocks
        </Text>
        <Text style={styles.bannerBody}>
          Probability that next year's net profit beats this year's, from 30+
          fundamentals. Tap to see how the model was backtested →
        </Text>
      </Pressable>

      <TextInput
        style={styles.search}
        placeholder="Search symbol or company"
        placeholderTextColor={colors.muted}
        value={query}
        onChangeText={setQuery}
        autoCapitalize="characters"
        autoCorrect={false}
      />

      <View style={styles.filters}>
        {FILTERS.map(f => {
          const active = f === signal;
          const tint = f ? signalColor(f) : colors.accent;
          return (
            <Pressable
              key={f ?? 'all'}
              onPress={() => setSignal(f)}
              style={[
                styles.chip,
                active && {backgroundColor: tint, borderColor: tint},
              ]}>
              <Text style={[styles.chipText, active && {color: colors.bg}]}>
                {f ?? 'all'}
              </Text>
            </Pressable>
          );
        })}
      </View>

      <FlatList
        data={items}
        keyExtractor={item => item.symbol}
        renderItem={({item}) => (
          <Pressable
            onPress={() =>
              navigation.navigate('Stock', {
                symbol: item.symbol,
                name: item.name,
              })
            }>
            <StockCard stock={item} />
          </Pressable>
        )}
        onEndReached={() => items.length < total && load(items.length)}
        onEndReachedThreshold={0.5}
        refreshControl={
          <RefreshControl
            tintColor={colors.muted}
            refreshing={refreshing}
            onRefresh={() => {
              setRefreshing(true);
              load(0);
            }}
          />
        }
        ListEmptyComponent={<Text style={styles.empty}>No stocks match.</Text>}
        contentContainerStyle={styles.list}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: {flex: 1, backgroundColor: colors.bg},
  banner: {
    margin: 16,
    marginBottom: 8,
    padding: 14,
    borderRadius: 14,
    backgroundColor: '#1b2340',
    borderWidth: 1,
    borderColor: '#2c3a6b',
  },
  bannerTitle: {color: colors.text, fontWeight: '700', fontSize: 15},
  bannerBody: {color: '#b4c0e6', fontSize: 12, marginTop: 4, lineHeight: 17},
  search: {
    marginHorizontal: 16,
    marginTop: 8,
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: 10,
    backgroundColor: colors.card,
    borderWidth: 1,
    borderColor: colors.border,
    color: colors.text,
  },
  filters: {flexDirection: 'row', marginHorizontal: 16, marginVertical: 10},
  chip: {
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: 999,
    paddingHorizontal: 12,
    paddingVertical: 5,
    marginRight: 8,
  },
  chipText: {
    color: colors.text,
    fontSize: 12,
    fontWeight: '600',
    textTransform: 'capitalize',
  },
  list: {paddingBottom: 24},
  empty: {color: colors.muted, textAlign: 'center', marginTop: 40},
});

export default HomeScreen;
