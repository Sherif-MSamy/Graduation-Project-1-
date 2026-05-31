import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { useColorScheme } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { LightColors, DarkColors, ThemeColors } from '../constants/theme';

interface ThemeContextValue {
  isDark: boolean;
  colors: ThemeColors;
  setDarkMode: (dark: boolean) => void;
}

const ThemeContext = createContext<ThemeContextValue>({
  isDark: false,
  colors: LightColors,
  setDarkMode: () => {},
});

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const systemScheme = useColorScheme();
  const [manualDark, setManualDark] = useState<boolean | null>(null);

  const isDark = manualDark !== null ? manualDark : systemScheme === 'dark';
  const colors = isDark ? DarkColors : LightColors;

  useEffect(() => {
    AsyncStorage.getItem('theme').then((val) => {
      if (val === 'dark') setManualDark(true);
      else if (val === 'light') setManualDark(false);
      else setManualDark(null);
    });
  }, []);

  const setDarkMode = useCallback((dark: boolean) => {
    setManualDark(dark);
    AsyncStorage.setItem('theme', dark ? 'dark' : 'light');
  }, []);

  return (
    <ThemeContext.Provider value={{ isDark, colors, setDarkMode }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  return useContext(ThemeContext);
}
