import React, { useState, useEffect, useCallback, useMemo } from 'react';
import {
  StyleSheet,
  Text,
  View,
  TouchableOpacity,
  ActivityIndicator,
  Platform,
  FlatList,
  Image,
  TextInput,
} from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { getAccessToken, getRefreshToken, clearTokens } from '@/services/storage';
import { apiFetch, BASE_URL } from '@/services/api';
import { useAppTheme, AppTheme } from '@/constants/appTheme';
import LoginScreen from '@/components/LoginScreen';
import WebUploadModal from '@/components/WebUploadModal';
import ScanDetailModal, { ScanItem } from '@/components/ScanDetailModal';

const FILTERS = [
  { key: '', label: 'Wszystkie' },
  { key: 'glioma', label: 'Glejak' },
  { key: 'meningioma', label: 'Oponiak' },
  { key: 'pituitary', label: 'Guz przysadki' },
  { key: 'notumor', label: 'Brak guza' },
];

export default function HomeScreen() {
  const theme = useAppTheme();
  const styles = useMemo(() => createStyles(theme), [theme]);

  const [isAuthenticated, setIsAuthenticated] = useState<boolean | null>(null);
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [scans, setScans] = useState<ScanItem[]>([]);
  const [loadingScans, setLoadingScans] = useState(false);
  const [selectedFilter, setSelectedFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedScan, setSelectedScan] = useState<ScanItem | null>(null);

  const fetchScans = useCallback(async () => {
    setLoadingScans(true);
    try {
      const params = new URLSearchParams();
      if (selectedFilter) params.append('class', selectedFilter);
      if (searchQuery.trim()) params.append('search', searchQuery.trim());

      const queryString = params.toString() ? `?${params.toString()}` : '';
      const response = await apiFetch(`/api/scans/${queryString}`);

      if (response.ok) {
        const data = await response.json();
        setScans(data);
      } else if (response.status === 401) {
        await clearTokens();
        setIsAuthenticated(false);
      }
    } catch (error) {
      console.error('Błąd pobierania listy badań: ', error);
    } finally {
      setLoadingScans(false);
    }
  }, [selectedFilter, searchQuery]);

  useEffect(() => {
    const checkAuth = async () => {
      const token = await getAccessToken();
      setIsAuthenticated(!!token);
    };
    checkAuth();
  }, []);

  useEffect(() => {
    if (isAuthenticated) {
      fetchScans();
    }
  }, [isAuthenticated, fetchScans]);

  const handleLogout = async () => {
    try {
      const refreshToken = await getRefreshToken();
      if (refreshToken) {
        await fetch(`${BASE_URL}/api/token/blacklist/`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh: refreshToken }),
        });
      }
    } catch (error) {
      console.warn('Nie udało się unieważnić tokenu na serwerze:', error);
    } finally {
      await clearTokens();
      setIsAuthenticated(false);
      setScans([]);
      setSelectedScan(null);
    }
  };

  const getImageUrl = (url: string | null) => {
    if (!url) return '';
    if (url.startsWith('http')) return url;
    return `${BASE_URL}${url}`;
  };

  if (isAuthenticated === null) {
    return (
      <View style={styles.centerContainer}>
        <StatusBar style="auto" />
        <ActivityIndicator size="large" color={theme.primary} />
      </View>
    );
  }

  if (!isAuthenticated) {
    return (
      <>
        <StatusBar style="auto" />
        <LoginScreen onLoginSuccess={() => setIsAuthenticated(true)} />
      </>
    );
  }

  return (
    <View style={styles.container}>
      <StatusBar style="auto" />

      <View style={styles.topBar}>
        <Text style={styles.heading}>Lista dostępnych badań</Text>
        <View style={styles.topBarButtons}>
          {Platform.OS === 'web' && (
            <TouchableOpacity style={styles.addBtn} onPress={() => setShowUploadModal(true)}>
              <Text style={styles.btnText}>+ Dodaj badanie</Text>
            </TouchableOpacity>
          )}
          <TouchableOpacity style={styles.refreshBtn} onPress={fetchScans}>
            <Text style={styles.btnText}>Odśwież</Text>
          </TouchableOpacity>
          <TouchableOpacity style={styles.logoutBtn} onPress={handleLogout}>
            <Text style={styles.btnText}>Wyloguj</Text>
          </TouchableOpacity>
        </View>
      </View>

      <View style={styles.controlsContainer}>
        <TextInput
          style={styles.searchInput}
          placeholder="Szukaj po ID, imieniu lub nazwisku pacjenta..."
          placeholderTextColor={theme.textMuted}
          value={searchQuery}
          onChangeText={setSearchQuery}
        />

        <View style={styles.filterRow}>
          {FILTERS.map((f) => (
            <TouchableOpacity
              key={f.key}
              style={[styles.filterChip, selectedFilter === f.key && styles.filterChipActive]}
              onPress={() => setSelectedFilter(f.key)}
            >
              <Text
                style={[
                  styles.filterChipText,
                  selectedFilter === f.key && styles.filterChipTextActive,
                ]}
              >
                {f.label}
              </Text>
            </TouchableOpacity>
          ))}
        </View>
      </View>

      {loadingScans ? (
        <View style={styles.centerContainer}>
          <ActivityIndicator size="large" color={theme.primary} />
        </View>
      ) : scans.length === 0 ? (
        <View style={styles.centerContainer}>
          <Text style={styles.infoText}>Brak zapisanych badań spełniających kryteria.</Text>
        </View>
      ) : (
        <FlatList
          data={scans}
          keyExtractor={(item) => item.id.toString()}
          contentContainerStyle={styles.listContent}
          renderItem={({ item }) => (
            <TouchableOpacity style={styles.scanCard} onPress={() => setSelectedScan(item)}>
              <Image source={{ uri: getImageUrl(item.original_image) }} style={styles.thumbnail} />
              <View style={styles.cardInfo}>
                <Text style={styles.patientId}>{item.patient.identifier}</Text>
                <Text style={styles.predictionText}>
                  Klasa: <Text style={styles.bold}>{item.predicted_class.toUpperCase()}</Text> (
                  {item.confidence_percent}%)
                </Text>
                <Text style={styles.dateSmall}>
                  {new Date(item.created_at).toLocaleString('pl-PL')}
                </Text>
              </View>
              <Text style={styles.chevron}>›</Text>
            </TouchableOpacity>
          )}
        />
      )}

      {Platform.OS === 'web' && showUploadModal && (
        <WebUploadModal
          onClose={() => setShowUploadModal(false)}
          onSuccess={() => {
            setShowUploadModal(false);
            fetchScans();
          }}
        />
      )}

      {selectedScan && (
        <ScanDetailModal
          scan={selectedScan}
          onClose={() => setSelectedScan(null)}
          onDeleted={(deletedId) => {
            setSelectedScan(null);
            setScans((prev) => prev.filter((s) => s.id !== deletedId));
          }}
        />
      )}
    </View>
  );
}

const createStyles = (theme: AppTheme) =>
  StyleSheet.create({
    centerContainer: {
      flex: 1,
      justifyContent: 'center',
      alignItems: 'center',
      backgroundColor: theme.background,
    },
    container: {
      flex: 1,
      backgroundColor: theme.background,
      padding: 20,
      paddingTop: 40,
    },
    topBar: {
      flexDirection: 'row',
      justifyContent: 'space-between',
      alignItems: 'center',
      marginBottom: 16,
      flexWrap: 'wrap',
      gap: 10,
    },
    heading: {
      fontSize: 22,
      fontWeight: 'bold',
      color: theme.text,
    },
    topBarButtons: {
      flexDirection: 'row',
      gap: 8,
    },
    addBtn: {
      backgroundColor: theme.success,
      paddingVertical: 8,
      paddingHorizontal: 12,
      borderRadius: 6,
    },
    refreshBtn: {
      backgroundColor: theme.primary,
      paddingVertical: 8,
      paddingHorizontal: 12,
      borderRadius: 6,
    },
    logoutBtn: {
      backgroundColor: theme.danger,
      paddingVertical: 8,
      paddingHorizontal: 12,
      borderRadius: 6,
    },
    btnText: {
      color: '#fff',
      fontWeight: 'bold',
      fontSize: 13,
    },
    controlsContainer: {
      marginBottom: 14,
    },
    searchInput: {
      backgroundColor: theme.surface,
      borderWidth: 1,
      borderColor: theme.border,
      borderRadius: 8,
      paddingHorizontal: 12,
      paddingVertical: 9,
      fontSize: 14,
      marginBottom: 10,
      color: theme.text,
    },
    filterRow: {
      flexDirection: 'row',
      flexWrap: 'wrap',
      gap: 8,
    },
    filterChip: {
      backgroundColor: theme.chipBg,
      paddingVertical: 6,
      paddingHorizontal: 12,
      borderRadius: 16,
    },
    filterChipActive: {
      backgroundColor: theme.chipActiveBg,
    },
    filterChipText: {
      fontSize: 12,
      fontWeight: '600',
      color: theme.chipText,
    },
    filterChipTextActive: {
      color: theme.chipActiveText,
    },
    listContent: {
      paddingBottom: 30,
    },
    scanCard: {
      flexDirection: 'row',
      alignItems: 'center',
      backgroundColor: theme.surface,
      padding: 12,
      borderRadius: 10,
      marginBottom: 10,
      borderWidth: theme.isDark ? 1 : 0,
      borderColor: theme.border,
      shadowColor: '#000',
      shadowOffset: { width: 0, height: 1 },
      shadowOpacity: theme.isDark ? 0.25 : 0.08,
      shadowRadius: 3,
      elevation: 2,
    },
    thumbnail: {
      width: 64,
      height: 64,
      borderRadius: 8,
      backgroundColor: '#000',
      marginRight: 14,
    },
    cardInfo: {
      flex: 1,
    },
    patientId: {
      fontSize: 16,
      fontWeight: 'bold',
      color: theme.text,
      marginBottom: 3,
    },
    predictionText: {
      fontSize: 13,
      color: theme.textSecondary,
      marginBottom: 3,
    },
    bold: {
      fontWeight: 'bold',
      color: theme.primary,
    },
    dateSmall: {
      fontSize: 11,
      color: theme.textMuted,
    },
    chevron: {
      fontSize: 24,
      color: theme.chevron,
      paddingHorizontal: 8,
    },
    infoText: {
      color: theme.textMuted,
      fontSize: 15,
      textAlign: 'center',
    },
  });