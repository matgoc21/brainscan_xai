import { useColorScheme } from 'react-native';

export interface AppTheme {
  isDark: boolean;
  background: string;
  surface: string;
  surfaceSecondary: string;
  text: string;
  textSecondary: string;
  textMuted: string;
  border: string;
  inputBg: string;
  primary: string;
  success: string;
  danger: string;
  dangerBg: string;
  chipBg: string;
  chipActiveBg: string;
  chipText: string;
  chipActiveText: string;
  overlayBg: string;
  barBg: string;
  chevron: string;
}

const LIGHT_THEME: AppTheme = {
  isDark: false,
  background: '#f4f7f6',
  surface: '#ffffff',
  surfaceSecondary: '#f8f9fa',
  text: '#2c3e50',
  textSecondary: '#34495e',
  textMuted: '#7f8c8d',
  border: '#dcdde1',
  inputBg: '#f8f9fa',
  primary: '#2980b9',
  success: '#27ae60',
  danger: '#e74c3c',
  dangerBg: '#fdecea',
  chipBg: '#e1e8ed',
  chipActiveBg: '#2c3e50',
  chipText: '#2c3e50',
  chipActiveText: '#ffffff',
  overlayBg: 'rgba(0, 0, 0, 0.65)',
  barBg: '#ecf0f1',
  chevron: '#bdc3c7',
};

const DARK_THEME: AppTheme = {
  isDark: true,
  background: '#0f172a',
  surface: '#1e293b',
  surfaceSecondary: '#263348',
  text: '#f1f5f9',
  textSecondary: '#cbd5e1',
  textMuted: '#94a3b8',
  border: '#334155',
  inputBg: '#0f172a',
  primary: '#38bdf8',
  success: '#22c55e',
  danger: '#f87171',
  dangerBg: '#3f1d24',
  chipBg: '#334155',
  chipActiveBg: '#38bdf8',
  chipText: '#e2e8f0',
  chipActiveText: '#0f172a',
  overlayBg: 'rgba(0, 0, 0, 0.78)',
  barBg: '#334155',
  chevron: '#64748b',
};

export function useAppTheme(): AppTheme {
  const scheme = useColorScheme();
  return scheme === 'dark' ? DARK_THEME : LIGHT_THEME;
}