import { Platform } from 'react-native';
import { getAccessToken, getRefreshToken, saveTokens, clearTokens } from './storage';

const LAN_URL = process.env.EXPO_PUBLIC_API_URL || 'http://192.168.0.108:8000';

export const BASE_URL = Platform.select({
  web: process.env.EXPO_PUBLIC_API_URL || 'http://localhost:8000',
  android: LAN_URL,
  ios: LAN_URL,
  default: 'http://localhost:8000',
});

export async function apiFetch(endpoint: string, options: RequestInit = {}): Promise<Response> {
  const token = await getAccessToken();

  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  let response = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    const refreshToken = await getRefreshToken();

    if (!refreshToken) {
      await clearTokens();
      return response;
    }

    try {
      const refreshResponse = await fetch(`${BASE_URL}/api/token/refresh/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh: refreshToken }),
      });

      if (refreshResponse.ok) {
        const data = await refreshResponse.json();
        const nextRefreshToken = data.refresh || refreshToken;
        await saveTokens(data.access, nextRefreshToken);

        headers['Authorization'] = `Bearer ${data.access}`;
        response = await fetch(`${BASE_URL}${endpoint}`, {
          ...options,
          headers,
        });
      } else {
        await clearTokens();
      }
    } catch {
      await clearTokens();
    }
  }

  return response;
}