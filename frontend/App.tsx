import React from 'react';
import {StatusBar} from 'react-native';
import {DarkTheme, NavigationContainer} from '@react-navigation/native';
import {createNativeStackNavigator} from '@react-navigation/native-stack';
import type {RootStackParamList} from './src/navigation';
import HomeScreen from './src/screens/HomeScreen';
import ModelScreen from './src/screens/ModelScreen';
import StockDetailScreen from './src/screens/StockDetailScreen';
import {colors} from './src/theme';

const Stack = createNativeStackNavigator<RootStackParamList>();

const theme = {
  ...DarkTheme,
  colors: {
    ...DarkTheme.colors,
    background: colors.bg,
    card: colors.bg,
    text: colors.text,
    primary: colors.accent,
  },
};

const App = () => (
  <NavigationContainer theme={theme}>
    <StatusBar barStyle="light-content" />
    <Stack.Navigator initialRouteName="Home">
      <Stack.Screen
        name="Home"
        component={HomeScreen}
        options={{title: 'DeepStock Insights'}}
      />
      <Stack.Screen name="Stock" component={StockDetailScreen} />
      <Stack.Screen
        name="Model"
        component={ModelScreen}
        options={{title: 'Model performance'}}
      />
    </Stack.Navigator>
  </NavigationContainer>
);

export default App;
