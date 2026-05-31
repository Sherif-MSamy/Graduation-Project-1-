import { Platform } from 'react-native';

export interface ThemeColors {
  background: string;
  card: string;
  text: string;
  textSecondary: string;
  textTertiary: string;
  accent: string;
  success: string;
  error: string;
  warning: string;
  orange: string;
  border: string;
  borderLight: string;
  divider: string;
  shade: string;
  shadeLight: string;
  inactive: string;
  chipBg: string;
  chipBorder: string;
  meterBar: string;
  deleteBg: string;
  statusBlue: string;
  statusGreen: string;
  statusOrange: string;
}

export const LightColors: ThemeColors = {
  background: '#F8F9FA',
  card: '#FFFFFF',
  text: '#1A1A1A',
  textSecondary: '#8E8E93',
  textTertiary: '#AEAEB2',
  accent: '#007AFF',
  success: '#34C759',
  error: '#FF3B30',
  warning: '#FFCC00',
  orange: '#FF9500',
  border: '#E5E5E5',
  borderLight: '#E5E5EA',
  divider: '#F2F2F7',
  shade: '#F2F2F7',
  shadeLight: '#F8F9FA',
  inactive: '#C7C7CC',
  chipBg: '#FFFFFF',
  chipBorder: '#E5E5E5',
  meterBar: '#E5E5E5',
  deleteBg: '#FFF1F0',
  statusBlue: '#E0EEFF',
  statusGreen: '#E8F5E9',
  statusOrange: '#FFF4E0',
};

export const DarkColors: ThemeColors = {
  background: '#1A1A1A',
  card: '#2C2C2E',
  text: '#F2F2F7',
  textSecondary: '#8E8E93',
  textTertiary: '#636366',
  accent: '#0A84FF',
  success: '#30D158',
  error: '#FF453A',
  warning: '#FFD60A',
  orange: '#FF9F0A',
  border: '#38383A',
  borderLight: '#3A3A3C',
  divider: '#3A3A3C',
  shade: '#3A3A3C',
  shadeLight: '#2C2C2E',
  inactive: '#636366',
  chipBg: '#3A3A3C',
  chipBorder: '#48484A',
  meterBar: '#3A3A3C',
  deleteBg: '#3A1A1A',
  statusBlue: '#1A2E4A',
  statusGreen: '#1A2E1A',
  statusOrange: '#3A2E1A',
};

export const Fonts = Platform.select({
  ios: {
    sans: 'system-ui',
    serif: 'ui-serif',
    rounded: 'ui-rounded',
    mono: 'ui-monospace',
  },
  default: {
    sans: 'normal',
    serif: 'serif',
    rounded: 'normal',
    mono: 'monospace',
  },
  web: {
    sans: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif",
    serif: "Georgia, 'Times New Roman', serif",
    rounded: "'SF Pro Rounded', 'Hiragino Maru Gothic ProN', Meiryo, 'MS PGothic', sans-serif",
    mono: "SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace",
  },
});
