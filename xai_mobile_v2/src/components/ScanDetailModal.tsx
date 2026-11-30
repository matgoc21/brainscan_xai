// import React, {useState} from 'react';
// import { StyleSheet, View, Text, Image, TouchableOpacity, ScrollView, Platform} from 'react-native';
// import { BASE_URL, apiFetch } from '@/services/api';

// export interface PatientData {
//   id: number;
//   identifier: string;
//   first_name: string;
//   last_name: string;
//   age: number | null;
//   gender: string;
// }

// export interface ScanItem {
//     id: number;
//     patient: PatientData;
//     original_image: string;
//     heatmap_image: string | null;
//     predicted_class: string;
//     confidence_percent: number;
//     probabilities: Record<string, number>;
//     created_at: string;
// }

// interface ScanDetailModalProps {
//     scan: ScanItem;
//     onClose: () => void;
//     onDeleted: (id: number) => void;
// }

// const CLASS_LABELS: Record<string, string> = {
//     glioma: 'Glejak (Glioma)',
//     meningioma: 'Oponiak (Meningioma)',
//     notumor: 'Brak guza',
//     pituitary: 'Guz przysadki (Pituitary)',
// };

// export default function ScanDetailModal({scan, onClose, onDeleted}: ScanDetailModalProps) {
//     const [viewMode, setViewMode] = useState<'overlay' | 'original' | 'heatmap'>('overlay');
//     const [opacity, setOpacity] = useState<number>(0.6);
//     const [deleting, setDeleting] = useState(false);

//     const getImageUrl = (url: string | null) => {
//         if (!url) return '';
//         if (url.startsWith('http')) return url;

//         return `${BASE_URL}${url}`
//     };

//     const handleDelete = async () => {
//         const confirmDelete =
//         Platform.OS === 'web' ? window.confirm(`Czy na pewno chcesz usunąć badanie pacjenta ${scan.patient.identifier}?`) : true;

//         if (!confirmDelete) return;

//         setDeleting(true);
//         try {
//             const response = await apiFetch(`/api/scans/${scan.id}/`, {
//                 method: 'DELETE',
//         });
//         if (response.ok) {
//             onDeleted(scan.id);
//         }
//         } catch (error) {
//             console.error('Błąd usuwania badania: ', error);
//         } finally {
//             setDeleting(false);
//         }
//     };
//     const patientName = `${scan.patient.first_name} ${scan.patient.last_name}`.trim();
  //   return (
  //       <View style={styles.overlay}>
  //           <View style={styles.card}>
  //               <ScrollView contentContainerStyle={styles.scrollContent}>
  //               <View style={styles.headerRow}>
  //                   <Text style={styles.title}>Pacjent: {scan.patient.identifier}</Text>
  //                   <TouchableOpacity onPress={onClose} style={styles.closeBtn}>
  //                   <Text style={styles.closeBtnText}>✕ Zamknij</Text>
  //                   </TouchableOpacity>
  //               </View>

  //               <Text style={styles.subtitle}>
  //                 {patientName ? `${patientName}` : ''}
  //                 {scan.patient.age ? `(${scan.patient.age} lat) ` : ''}
  //                 {scan.patient.gender}
                  
  //               </Text>

  //               <Text style={styles.dateText}>
  //                   Data badania: {new Date(scan.created_at).toLocaleString('pl-PL')}
  //               </Text>

  //               {/* Karta z wynikiem diagnozy */}
  //               <View style={styles.diagnosisBox}>
  //                   <View>
  //                   <Text style={styles.diagLabel}>Rozpoznanie modelu:</Text>
  //                   <Text style={styles.diagValue}>
  //                       {CLASS_LABELS[scan.predicted_class] || scan.predicted_class.toUpperCase()}
  //                   </Text>
  //                   </View>
  //                   <View style={styles.confidenceBadge}>
  //                   <Text style={styles.confLabel}>Pewność</Text>
  //                   <Text style={styles.confValue}>{scan.confidence_percent}%</Text>
  //                   </View>
  //               </View>

  //               {/* Słupki prawdopodobieństw */}

  //               {scan.probabilities && Object.keys(scan.probabilities).length > 0 && (
  //                 <View style={styles.probsContainer}>
  //                   <Text style = {styles.sectionLabel}>Rozkład prawdopodobieństw (4 klasy): </Text>
  //                   {Object.keys(CLASS_LABELS).map((classKey) => {
  //                     const probValue = scan.probabilities[classKey] || 0;
  //                     const isWinner = classKey === scan.predicted_class;
  //                     return (
  //                       <View key={classKey} style={styles.probRow}>
  //                         <Text style={[styles.probName, isWinner && styles.probNameWinner]}>
  //                           {CLASS_LABELS[classKey]}
  //                         </Text>
  //                         <View style={styles.probBarBackground}>
  //                           <View
  //                             style={[
  //                               styles.probBarFill,
  //                               {width: `${probValue}%`, backgroundColor:  isWinner ? '#27ae60' : '#3498db' }
  //                             ]}
  //                           />
  //                         </View>
  //                         <Text style={[styles.probValueText, isWinner && styles.probValueTextWinner]}>
  //                           {probValue}%
  //                         </Text>
  //                       </View>
  //                     );
  //                   })}
  //                 </View>
  //               )}

  //               {/* Wizualizacja skanu i mapy ciepła */}
  //               <View style={styles.imageWrapper}>
  //                   <Image
  //                   source={{ uri: getImageUrl(scan.original_image) }}
  //                   style={styles.scanImage}
  //                   resizeMode="contain"
  //                   />
  //                   {scan.heatmap_image && viewMode !== 'original' && (
  //                   <Image
  //                       source={{ uri: getImageUrl(scan.heatmap_image) }}
  //                       style={[
  //                       styles.scanImage,
  //                       styles.heatmapOverlay,
  //                       { opacity: viewMode === 'heatmap' ? 1 : opacity },
  //                       ]}
  //                       resizeMode="contain"
  //                   />
  //                   )}
  //               </View>

  //               {/* Przełącznik trybu widoku */}
  //               <Text style={styles.sectionLabel}>Tryb wizualizacji XAI (Layer Grad-CAM):</Text>
  //               <View style={styles.modeRow}>
  //                   <TouchableOpacity
  //                   style={[styles.modeBtn, viewMode === 'original' && styles.modeBtnActive]}
  //                   onPress={() => setViewMode('original')}
  //                   >
  //                   <Text style={[styles.modeBtnText, viewMode === 'original' && styles.modeBtnTextActive]}>
  //                       Oryginał MRI
  //                   </Text>
  //                   </TouchableOpacity>

  //                   <TouchableOpacity
  //                   style={[styles.modeBtn, viewMode === 'overlay' && styles.modeBtnActive]}
  //                   onPress={() => setViewMode('overlay')}
  //                   >
  //                   <Text style={[styles.modeBtnText, viewMode === 'overlay' && styles.modeBtnTextActive]}>
  //                       Przenikanie
  //                   </Text>
  //                   </TouchableOpacity>

  //                   <TouchableOpacity
  //                   style={[styles.modeBtn, viewMode === 'heatmap' && styles.modeBtnActive]}
  //                   onPress={() => setViewMode('heatmap')}
  //                   >
  //                   <Text style={[styles.modeBtnText, viewMode === 'heatmap' && styles.modeBtnTextActive]}>
  //                       Pełny Grad-CAM
  //                   </Text>
  //                   </TouchableOpacity>
  //               </View>

  //               {/* Sterowanie intensywnością nakładki w trybie Przenikania */}
  //               {viewMode === 'overlay' && (
  //                   <View style={styles.opacityContainer}>
  //                   <Text style={styles.opacityLabel}>
  //                       Intensywność warstwy Grad-CAM: {Math.round(opacity * 100)}%
  //                   </Text>
  //                   <View style={styles.opacityButtons}>
  //                       {[0.25, 0.5, 0.75, 1.0].map((val) => (
  //                       <TouchableOpacity
  //                           key={val}
  //                           style={[styles.opBtn, opacity === val && styles.opBtnActive]}
  //                           onPress={() => setOpacity(val)}
  //                       >
  //                           <Text style={[styles.opBtnText, opacity === val && styles.opBtnTextActive]}>
  //                           {val * 100}%
  //                           </Text>
  //                       </TouchableOpacity>
  //                       ))}
  //                   </View>
  //                   </View>
  //               )}

  //               {/* Przycisk usunięcia badania */}
  //               <TouchableOpacity
  //                   style={styles.deleteBtn}
  //                   onPress={handleDelete}
  //                   disabled={deleting}
  //               >
  //                   <Text style={styles.deleteBtnText}>
  //                   {deleting ? 'Usuwanie...' : 'Usuń badanie z bazy'}
  //                   </Text>
  //               </TouchableOpacity>
  //               </ScrollView>
  //           </View>
  //   </View>
  // );
// }
// const styles = StyleSheet.create({
//   overlay: {
//     position: 'absolute',
//     top: 0,
//     bottom: 0,
//     left: 0,
//     right: 0,
//     backgroundColor: 'rgba(0,0,0,0.65)',
//     justifyContent: 'center',
//     alignItems: 'center',
//     padding: 16,
//     zIndex: 1000,
//   },
//   card: {
//     width: '100%',
//     maxWidth: 520,
//     maxHeight: '92%',
//     backgroundColor: '#fff',
//     borderRadius: 12,
//     padding: 20,
//   },
//   scrollContent: {
//     paddingBottom: 10,
//   },
//   headerRow: {
//     flexDirection: 'row',
//     justifyContent: 'space-between',
//     alignItems: 'center',
//     marginBottom: 4,
//   },
//   title: {
//     fontSize: 20,
//     fontWeight: 'bold',
//     color: '#2c3e50',
//   },
//   subtitle: {
//     fontSize: 14, 
//     color: '#34495e',
//     marginBottom: 4,
//     fontStyle: 'italic' 
//   },
//   closeBtn: {
//     paddingVertical: 6,
//     paddingHorizontal: 12,
//     backgroundColor: '#ecf0f1',
//     borderRadius: 6,
//   },
//   closeBtnText: {
//     color: '#2c3e50',
//     fontWeight: 'bold',
//     fontSize: 13,
//   },
//   dateText: {
//     fontSize: 12,
//     color: '#7f8c8d',
//     marginBottom: 14,
//   },
//   diagnosisBox: {
//     flexDirection: 'row',
//     justifyContent: 'space-between',
//     alignItems: 'center',
//     backgroundColor: '#f8f9fa',
//     padding: 14,
//     borderRadius: 8,
//     borderLeftWidth: 4,
//     borderLeftColor: '#2980b9',
//     marginBottom: 16,
//   },
//   diagLabel: {
//     fontSize: 12,
//     color: '#7f8c8d',
//   },
//   diagValue: {
//     fontSize: 17,
//     fontWeight: 'bold',
//     color: '#2c3e50',
//     marginTop: 2,
//   },
//   confidenceBadge: {
//     alignItems: 'flex-end',
//   },
//   confLabel: {
//     fontSize: 11,
//     color: '#7f8c8d',
//   },
//   confValue: {
//     fontSize: 18,
//     fontWeight: 'bold',
//     color: '#27ae60',
//   },

//   probsContainer: { 
//     marginBottom: 16,
//     padding: 12,
//     backgroundColor: '#fff', 
//     borderWidth: 1, 
//     borderColor: '#ecf0f1', 
//     borderRadius: 8 
//   },
//   probRow: { 
//     flexDirection: 'row', 
//     alignItems: 'center', 
//     marginBottom: 8 
//   },
//   probName: { 
//     width: 110, 
//     fontSize: 11, 
//     color: '#34495e' 
//   },
//   probNameWinner: { 
//     fontWeight: 'bold', 
//     color: '#2c3e50' 
//   },
//   probBarBackground: { 
//     flex: 1, 
//     height: 10, 
//     backgroundColor: '#ecf0f1', 
//     borderRadius: 5, 
//     overflow: 'hidden', 
//     marginRight: 10 
//   },
//   probBarFill: { 
//     height: '100%', 
//     borderRadius: 5 
//   },
//   probValueText: 
//   { width: 45, 
//     fontSize: 11, 
//     textAlign: 'right', 
//     color: '#7f8c8d' 
//   },
//   probValueTextWinner: 
//   { fontWeight: 'bold', 
//     color: '#27ae60' 
//   },
//   imageWrapper: {
//     width: 280,
//     height: 280,
//     alignSelf: 'center',
//     backgroundColor: '#000',
//     borderRadius: 10,
//     overflow: 'hidden',
//     marginBottom: 16,
//     position: 'relative',
//   },
//   scanImage: {
//     width: '100%',
//     height: '100%',
//   },
//   heatmapOverlay: {
//     position: 'absolute',
//     top: 0,
//     left: 0,
//   },
//   sectionLabel: {
//     fontSize: 13,
//     fontWeight: '600',
//     color: '#34495e',
//     marginBottom: 8,
//   },
//   modeRow: {
//     flexDirection: 'row',
//     gap: 8,
//     marginBottom: 14,
//   },
//   modeBtn: {
//     flex: 1,
//     paddingVertical: 9,
//     borderRadius: 6,
//     backgroundColor: '#ecf0f1',
//     alignItems: 'center',
//   },
//   modeBtnActive: {
//     backgroundColor: '#2980b9',
//   },
//   modeBtnText: {
//     fontSize: 12,
//     fontWeight: '600',
//     color: '#2c3e50',
//   },
//   modeBtnTextActive: {
//     color: '#fff',
//   },
//   opacityContainer: {
//     marginBottom: 16,
//   },
//   opacityLabel: {
//     fontSize: 12,
//     color: '#7f8c8d',
//     marginBottom: 6,
//   },
//   opacityButtons: {
//     flexDirection: 'row',
//     gap: 8,
//   },
//   opBtn: {
//     flex: 1,
//     paddingVertical: 7,
//     backgroundColor: '#f1f2f6',
//     borderRadius: 6,
//     alignItems: 'center',
//   },
//   opBtnActive: {
//     backgroundColor: '#34495e',
//   },
//   opBtnText: {
//     fontSize: 12,
//     color: '#2c3e50',
//     fontWeight: '600',
//   },
//   opBtnTextActive: {
//     color: '#fff',
//   },
//   deleteBtn: {
//     marginTop: 8,
//     paddingVertical: 11,
//     borderRadius: 6,
//     backgroundColor: '#fdecea',
//     alignItems: 'center',
//   },
//   deleteBtnText: {
//     color: '#e74c3c',
//     fontWeight: 'bold',
//     fontSize: 13,
//   },
// });
import React, { useMemo, useState } from 'react';
import {
  StyleSheet,
  View,
  Text,
  Image,
  TouchableOpacity,
  ScrollView,
  Platform,
  Alert,
  GestureResponderEvent,
} from 'react-native';
import { BASE_URL, apiFetch } from '@/services/api';
import { useAppTheme, AppTheme } from '@/constants/appTheme';

export interface PatientData {
  id: number;
  identifier: string;
  first_name: string;
  last_name: string;
  age: number | null;
  gender: string;
}

export interface ScanItem {
  id: number;
  patient: PatientData;
  original_image: string;
  heatmap_image: string | null;
  predicted_class: string;
  confidence_percent: number;
  probabilities: Record<string, number>;
  created_at: string;
}

interface ScanDetailModalProps {
  scan: ScanItem;
  onClose: () => void;
  onDeleted: (id: number) => void;
}

const CLASS_LABELS: Record<string, string> = {
  glioma: 'Glejak (Glioma)',
  meningioma: 'Oponiak (Meningioma)',
  notumor: 'Brak guza',
  pituitary: 'Guz przysadki (Pituitary)',
};

export default function ScanDetailModal({ scan, onClose, onDeleted }: ScanDetailModalProps) {
  const theme = useAppTheme();
  const styles = useMemo(() => createStyles(theme), [theme]);

  const [viewMode, setViewMode] = useState<'overlay' | 'original' | 'heatmap'>('overlay');
  const [opacity, setOpacity] = useState<number>(0.55);
  const [sliderWidth, setSliderWidth] = useState<number>(1);
  const [deleting, setDeleting] = useState(false);

  const getImageUrl = (url: string | null) => {
    if (!url) return '';
    if (url.startsWith('http')) return url;
    return `${BASE_URL}${url}`;
  };

  const updateOpacityFromTouch = (event: GestureResponderEvent) => {
    const x = event.nativeEvent.locationX;
    const clamped = Math.max(0, Math.min(1, x / sliderWidth));
    setOpacity(Math.round(clamped * 100) / 100);
  };

  const executeDelete = async () => {
    setDeleting(true);
    try {
      const response = await apiFetch(`/api/scans/${scan.id}/`, {
        method: 'DELETE',
      });
      if (response.ok) {
        onDeleted(scan.id);
      }
    } catch (error) {
      console.error('Błąd usuwania badania: ', error);
    } finally {
      setDeleting(false);
    }
  };

  const handleDelete = () => {
    const message = `Czy na pewno chcesz usunąć badanie pacjenta ${scan.patient.identifier}?`;
    if (Platform.OS === 'web') {
      if (window.confirm(message)) {
        executeDelete();
      }
      return;
    }

    Alert.alert('Potwierdzenie usunięcia', message, [
      { text: 'Anuluj', style: 'cancel' },
      { text: 'Usuń', style: 'destructive', onPress: executeDelete },
    ]);
  };

  const patientName = `${scan.patient.first_name} ${scan.patient.last_name}`.trim();
  const patientDetails = [
    patientName,
    scan.patient.age !== null && scan.patient.age !== undefined ? `(${scan.patient.age} lat)` : '',
    scan.patient.gender,
  ]
    .filter(Boolean)
    .join(' ');

    return (
        <View style={styles.overlay}>
            <View style={styles.card}>
                <ScrollView contentContainerStyle={styles.scrollContent}>
                <View style={styles.headerRow}>
                    <Text style={styles.title}>Pacjent: {scan.patient.identifier}</Text>
                    <TouchableOpacity onPress={onClose} style={styles.closeBtn}>
                    <Text style={styles.closeBtnText}>✕ Zamknij</Text>
                    </TouchableOpacity>
                </View>

                <Text style={styles.subtitle}>
                  {patientName ? `${patientName}` : ''}
                  {scan.patient.age ? `(${scan.patient.age} lat) ` : ''}
                  {scan.patient.gender}
                  
                </Text>

                <Text style={styles.dateText}>
                    Data badania: {new Date(scan.created_at).toLocaleString('pl-PL')}
                </Text>

                {/* Karta z wynikiem diagnozy */}
                <View style={styles.diagnosisBox}>
                    <View>
                    <Text style={styles.diagLabel}>Rozpoznanie modelu:</Text>
                    <Text style={styles.diagValue}>
                        {CLASS_LABELS[scan.predicted_class] || scan.predicted_class.toUpperCase()}
                    </Text>
                    </View>
                    <View style={styles.confidenceBadge}>
                    <Text style={styles.confLabel}>Pewność</Text>
                    <Text style={styles.confValue}>{scan.confidence_percent}%</Text>
                    </View>
                </View>

                {/* Słupki prawdopodobieństw */}

                {scan.probabilities && Object.keys(scan.probabilities).length > 0 && (
                  <View style={styles.probsContainer}>
                    <Text style = {styles.sectionLabel}>Rozkład prawdopodobieństw (4 klasy): </Text>
                    {Object.keys(CLASS_LABELS).map((classKey) => {
                      const probValue = scan.probabilities[classKey] || 0;
                      const isWinner = classKey === scan.predicted_class;
                      return (
                        <View key={classKey} style={styles.probRow}>
                          <Text style={[styles.probName, isWinner && styles.probNameWinner]}>
                            {CLASS_LABELS[classKey]}
                          </Text>
                          <View style={styles.probBarBackground}>
                            <View
                              style={[
                                styles.probBarFill,
                                {width: `${probValue}%`, backgroundColor:  isWinner ? '#27ae60' : '#3498db' }
                              ]}
                            />
                          </View>
                          <Text style={[styles.probValueText, isWinner && styles.probValueTextWinner]}>
                            {probValue}%
                          </Text>
                        </View>
                      );
                    })}
                  </View>
                )}

                {/* Wizualizacja skanu i mapy ciepła */}
                <View style={styles.imageWrapper}>
                    <Image
                    source={{ uri: getImageUrl(scan.original_image) }}
                    style={styles.scanImage}
                    resizeMode="contain"
                    />
                    {scan.heatmap_image && viewMode !== 'original' && (
                    <Image
                        source={{ uri: getImageUrl(scan.heatmap_image) }}
                        style={[
                        styles.scanImage,
                        styles.heatmapOverlay,
                        { opacity: viewMode === 'heatmap' ? 1 : opacity },
                        ]}
                        resizeMode="contain"
                    />
                    )}
                </View>

                {/* Przełącznik trybu widoku */}
                <Text style={styles.sectionLabel}>Tryb wizualizacji XAI (Layer Grad-CAM):</Text>
                <View style={styles.modeRow}>
                    <TouchableOpacity
                    style={[styles.modeBtn, viewMode === 'original' && styles.modeBtnActive]}
                    onPress={() => setViewMode('original')}
                    >
                    <Text style={[styles.modeBtnText, viewMode === 'original' && styles.modeBtnTextActive]}>
                        Oryginał MRI
                    </Text>
                    </TouchableOpacity>

                    <TouchableOpacity
                    style={[styles.modeBtn, viewMode === 'overlay' && styles.modeBtnActive]}
                    onPress={() => setViewMode('overlay')}
                    >
                    <Text style={[styles.modeBtnText, viewMode === 'overlay' && styles.modeBtnTextActive]}>
                        Przenikanie
                    </Text>
                    </TouchableOpacity>

                    <TouchableOpacity
                    style={[styles.modeBtn, viewMode === 'heatmap' && styles.modeBtnActive]}
                    onPress={() => setViewMode('heatmap')}
                    >
                    <Text style={[styles.modeBtnText, viewMode === 'heatmap' && styles.modeBtnTextActive]}>
                        Pełny Grad-CAM
                    </Text>
                    </TouchableOpacity>
                </View>

                {/* Sterowanie intensywnością nakładki w trybie Przenikania */}
                {viewMode === 'overlay' && (
                    <View style={styles.opacityContainer}>
                    <Text style={styles.opacityLabel}>
                        Intensywność warstwy Grad-CAM: {Math.round(opacity * 100)}%
                    </Text>
                    <View style={styles.opacityButtons}>
                        {[0.25, 0.5, 0.75, 1.0].map((val) => (
                        <TouchableOpacity
                            key={val}
                            style={[styles.opBtn, opacity === val && styles.opBtnActive]}
                            onPress={() => setOpacity(val)}
                        >
                            <Text style={[styles.opBtnText, opacity === val && styles.opBtnTextActive]}>
                            {val * 100}%
                            </Text>
                        </TouchableOpacity>
                        ))}
                    </View>
                    </View>
                )}

                {/* Przycisk usunięcia badania */}
                <TouchableOpacity
                    style={styles.deleteBtn}
                    onPress={handleDelete}
                    disabled={deleting}
                >
                    <Text style={styles.deleteBtnText}>
                    {deleting ? 'Usuwanie...' : 'Usuń badanie z bazy'}
                    </Text>
                </TouchableOpacity>
                </ScrollView>
            </View>
    </View>
  );
}

  // return (
  //   <View style={styles.overlay}>
  //     <View style={styles.card}>
  //       <ScrollView contentContainerStyle={styles.scrollContent}>
  //         <View style={styles.headerRow}>
  //           <Text style={styles.title}>Pacjent: {scan.patient.identifier}</Text>
  //           <TouchableOpacity onPress={onClose} style={styles.closeBtn}>
  //             <Text style={styles.closeBtnText}>✕ Zamknij</Text>
  //           </TouchableOpacity>
  //         </View>

  //         {patientDetails ? <Text style={styles.subtitle}>{patientDetails}</Text> : null}

  //         <Text style={styles.dateText}>
  //           Data badania: {new Date(scan.created_at).toLocaleString('pl-PL')}
  //         </Text>

  //         {/* Karta z wynikiem diagnozy */}
  //         <View style={styles.diagnosisBox}>
  //           <View style={{ flex: 1, paddingRight: 10 }}>
  //             <Text style={styles.diagLabel}>Rozpoznanie modelu:</Text>
  //             <Text style={styles.diagValue}>
  //               {CLASS_LABELS[scan.predicted_class] || scan.predicted_class.toUpperCase()}
  //             </Text>
  //           </View>
  //           <View style={styles.confidenceBadge}>
  //             <Text style={styles.confLabel}>Pewność</Text>
  //             <Text style={styles.confValue}>{scan.confidence_percent}%</Text>
  //           </View>
  //         </View>

  //         {/* Słupki prawdopodobieństw */}
  //         {scan.probabilities && Object.keys(scan.probabilities).length > 0 && (
  //           <View style={styles.probsContainer}>
  //             <Text style={styles.sectionLabel}>Rozkład prawdopodobieństw (4 klasy):</Text>
  //             {Object.keys(CLASS_LABELS).map((classKey) => {
  //               const probValue = scan.probabilities[classKey] ?? 0;
  //               const isWinner = classKey === scan.predicted_class;
  //               return (
  //                 <View key={classKey} style={styles.probRow}>
  //                   <Text style={[styles.probName, isWinner && styles.probNameWinner]}>
  //                     {CLASS_LABELS[classKey]}
  //                   </Text>
  //                   <View style={styles.probBarBackground}>
  //                     <View
  //                       style={[
  //                         styles.probBarFill,
  //                         {
  //                           width: `${Math.min(100, Math.max(0, probValue))}%`,
  //                           backgroundColor: isWinner ? theme.success : theme.primary,
  //                         },
  //                       ]}
  //                     />
  //                   </View>
  //                   <Text style={[styles.probValueText, isWinner && styles.probValueTextWinner]}>
  //                     {probValue}%
  //                   </Text>
  //                 </View>
  //               );
  //             })}
  //           </View>
  //         )}

  //         {/* Wizualizacja skanu i mapy ciepła */}
  //         <View style={styles.imageWrapper}>
  //           <Image
  //             source={{ uri: getImageUrl(scan.original_image) }}
  //             style={styles.scanImage}
  //             resizeMode="contain"
  //           />
  //           {scan.heatmap_image && viewMode !== 'original' && (
  //             <Image
  //               source={{ uri: getImageUrl(scan.heatmap_image) }}
  //               style={[
  //                 styles.scanImage,
  //                 styles.heatmapOverlay,
  //                 { opacity: viewMode === 'heatmap' ? 1 : opacity },
  //               ]}
  //               resizeMode="contain"
  //             />
  //           )}
  //         </View>

  //         {/* Przełącznik trybu widoku */}
  //         <Text style={styles.sectionLabel}>Tryb wizualizacji XAI (Layer Grad-CAM):</Text>
  //         <View style={styles.modeRow}>
  //           <TouchableOpacity
  //             style={[styles.modeBtn, viewMode === 'original' && styles.modeBtnActive]}
  //             onPress={() => setViewMode('original')}
  //           >
  //             <Text style={[styles.modeBtnText, viewMode === 'original' && styles.modeBtnTextActive]}>
  //               Oryginał MRI
  //             </Text>
  //           </TouchableOpacity>

  //           <TouchableOpacity
  //             style={[styles.modeBtn, viewMode === 'overlay' && styles.modeBtnActive]}
  //             onPress={() => setViewMode('overlay')}
  //           >
  //             <Text style={[styles.modeBtnText, viewMode === 'overlay' && styles.modeBtnTextActive]}>
  //               Przenikanie
  //             </Text>
  //           </TouchableOpacity>

  //           <TouchableOpacity
  //             style={[styles.modeBtn, viewMode === 'heatmap' && styles.modeBtnActive]}
  //             onPress={() => setViewMode('heatmap')}
  //           >
  //             <Text style={[styles.modeBtnText, viewMode === 'heatmap' && styles.modeBtnTextActive]}>
  //               Pełny Grad-CAM
  //             </Text>
  //           </TouchableOpacity>
  //         </View>

  //         {/* Płynny suwak + szybkie presety intensywności w trybie Przenikania */}
  //         {viewMode === 'overlay' && (
  //           <View style={styles.opacityContainer}>
  //             <Text style={styles.opacityLabel}>
  //               Przezroczystość warstwy Grad-CAM: {Math.round(opacity * 100)}%
  //             </Text>

  //             {Platform.OS === 'web' ? (
  //               <View style={styles.webSliderWrapper}>
  //                 {React.createElement('input', {
  //                   type: 'range',
  //                   min: 0,
  //                   max: 100,
  //                   step: 1,
  //                   value: Math.round(opacity * 100),
  //                   onChange: (e: any) => setOpacity(Number(e.target.value) / 100),
  //                   style: {
  //                     width: '100%',
  //                     cursor: 'pointer',
  //                     accentColor: theme.primary,
  //                   },
  //                 })}
  //               </View>
  //             ) : (
  //               <View
  //                 style={styles.sliderTouchArea}
  //                 onLayout={(e) => setSliderWidth(Math.max(1, e.nativeEvent.layout.width))}
  //                 onStartShouldSetResponder={() => true}
  //                 onMoveShouldSetResponder={() => true}
  //                 onResponderGrant={updateOpacityFromTouch}
  //                 onResponderMove={updateOpacityFromTouch}
  //               >
  //                 <View style={styles.sliderTrack} pointerEvents="none">
  //                   <View style={[styles.sliderFill, { width: `${opacity * 100}%` }]} />
  //                 </View>
  //                 <View
  //                   style={[styles.sliderThumb, { left: `${opacity * 100}%` }]}
  //                   pointerEvents="none"
  //                 />
  //               </View>
  //             )}

  //             <View style={styles.opacityButtons}>
  //               {[0.25, 0.5, 0.75, 1.0].map((val) => {
  //                 const isActive = Math.abs(opacity - val) < 0.02;
  //                 return (
  //                   <TouchableOpacity
  //                     key={val}
  //                     style={[styles.opBtn, isActive && styles.opBtnActive]}
  //                     onPress={() => setOpacity(val)}
  //                   >
  //                     <Text style={[styles.opBtnText, isActive && styles.opBtnTextActive]}>
  //                       {Math.round(val * 100)}%
  //                     </Text>
  //                   </TouchableOpacity>
  //                 );
  //               })}
  //             </View>
  //           </View>
  //         )}

//           {/* Przycisk usunięcia badania */}
//           <TouchableOpacity style={styles.deleteBtn} onPress={handleDelete} disabled={deleting}>
//             <Text style={styles.deleteBtnText}>
//               {deleting ? 'Usuwanie...' : 'Usuń badanie z bazy'}
//             </Text>
//           </TouchableOpacity>
//         </ScrollView>
//       </View>
//     </View>
//   );
// }

const createStyles = (theme: AppTheme) =>
  StyleSheet.create({
    overlay: {
      position: 'absolute',
      top: 0,
      bottom: 0,
      left: 0,
      right: 0,
      backgroundColor: theme.overlayBg,
      justifyContent: 'center',
      alignItems: 'center',
      padding: 16,
      zIndex: 1000,
    },
    card: {
      width: '100%',
      maxWidth: 520,
      maxHeight: '92%',
      backgroundColor: theme.surface,
      borderRadius: 12,
      padding: 20,
      borderWidth: theme.isDark ? 1 : 0,
      borderColor: theme.border,
    },
    scrollContent: {
      paddingBottom: 10,
    },
    headerRow: {
      flexDirection: 'row',
      justifyContent: 'space-between',
      alignItems: 'center',
      marginBottom: 4,
    },
    title: {
      fontSize: 20,
      fontWeight: 'bold',
      color: theme.text,
      flexShrink: 1,
      paddingRight: 8,
    },
    subtitle: {
      fontSize: 14,
      color: theme.textSecondary,
      marginBottom: 4,
      fontStyle: 'italic',
    },
    closeBtn: {
      paddingVertical: 6,
      paddingHorizontal: 12,
      backgroundColor: theme.chipBg,
      borderRadius: 6,
    },
    closeBtnText: {
      color: theme.chipText,
      fontWeight: 'bold',
      fontSize: 13,
    },
    dateText: {
      fontSize: 12,
      color: theme.textMuted,
      marginBottom: 14,
    },
    diagnosisBox: {
      flexDirection: 'row',
      justifyContent: 'space-between',
      alignItems: 'center',
      backgroundColor: theme.surfaceSecondary,
      padding: 14,
      borderRadius: 8,
      borderLeftWidth: 4,
      borderLeftColor: theme.primary,
      marginBottom: 16,
    },
    diagLabel: {
      fontSize: 12,
      color: theme.textMuted,
    },
    diagValue: {
      fontSize: 17,
      fontWeight: 'bold',
      color: theme.text,
      marginTop: 2,
    },
    confidenceBadge: {
      alignItems: 'flex-end',
    },
    confLabel: {
      fontSize: 11,
      color: theme.textMuted,
    },
    confValue: {
      fontSize: 18,
      fontWeight: 'bold',
      color: theme.success,
    },
    probsContainer: {
      marginBottom: 16,
      padding: 12,
      backgroundColor: theme.surfaceSecondary,
      borderWidth: 1,
      borderColor: theme.border,
      borderRadius: 8,
    },
    probRow: {
      flexDirection: 'row',
      alignItems: 'center',
      marginBottom: 8,
    },
    probName: {
      width: 118,
      fontSize: 11,
      color: theme.textSecondary,
    },
    probNameWinner: {
      fontWeight: 'bold',
      color: theme.text,
    },
    probBarBackground: {
      flex: 1,
      height: 10,
      backgroundColor: theme.barBg,
      borderRadius: 5,
      overflow: 'hidden',
      marginRight: 10,
    },
    probBarFill: {
      height: '100%',
      borderRadius: 5,
    },
    probValueText: {
      width: 48,
      fontSize: 11,
      textAlign: 'right',
      color: theme.textMuted,
    },
    probValueTextWinner: {
      fontWeight: 'bold',
      color: theme.success,
    },
    imageWrapper: {
      width: 280,
      height: 280,
      alignSelf: 'center',
      backgroundColor: '#000',
      borderRadius: 10,
      overflow: 'hidden',
      marginBottom: 16,
      position: 'relative',
    },
    scanImage: {
      width: '100%',
      height: '100%',
    },
    heatmapOverlay: {
      position: 'absolute',
      top: 0,
      left: 0,
    },
    sectionLabel: {
      fontSize: 13,
      fontWeight: '600',
      color: theme.textSecondary,
      marginBottom: 8,
    },
    modeRow: {
      flexDirection: 'row',
      gap: 8,
      marginBottom: 14,
    },
    modeBtn: {
      flex: 1,
      paddingVertical: 9,
      borderRadius: 6,
      backgroundColor: theme.chipBg,
      alignItems: 'center',
    },
    modeBtnActive: {
      backgroundColor: theme.primary,
    },
    modeBtnText: {
      fontSize: 12,
      fontWeight: '600',
      color: theme.chipText,
    },
    modeBtnTextActive: {
      color: theme.isDark ? '#0f172a' : '#ffffff',
    },
    opacityContainer: {
      marginBottom: 16,
    },
    opacityLabel: {
      fontSize: 12,
      color: theme.textMuted,
      marginBottom: 8,
    },
    webSliderWrapper: {
      marginBottom: 10,
    },
    sliderTouchArea: {
      height: 34,
      justifyContent: 'center',
      marginBottom: 10,
      position: 'relative',
    },
    sliderTrack: {
      height: 6,
      borderRadius: 3,
      backgroundColor: theme.barBg,
      overflow: 'hidden',
    },
    sliderFill: {
      height: '100%',
      backgroundColor: theme.primary,
    },
    sliderThumb: {
      position: 'absolute',
      width: 20,
      height: 20,
      borderRadius: 10,
      backgroundColor: theme.primary,
      borderWidth: 2,
      borderColor: theme.surface,
      marginLeft: -10,
      elevation: 3,
    },
    opacityButtons: {
      flexDirection: 'row',
      gap: 8,
    },
    opBtn: {
      flex: 1,
      paddingVertical: 7,
      backgroundColor: theme.chipBg,
      borderRadius: 6,
      alignItems: 'center',
    },
    opBtnActive: {
      backgroundColor: theme.chipActiveBg,
    },
    opBtnText: {
      fontSize: 12,
      color: theme.chipText,
      fontWeight: '600',
    },
    opBtnTextActive: {
      color: theme.chipActiveText,
    },
    deleteBtn: {
      marginTop: 8,
      paddingVertical: 11,
      borderRadius: 6,
      backgroundColor: theme.dangerBg,
      alignItems: 'center',
    },
    deleteBtnText: {
      color: theme.danger,
      fontWeight: 'bold',
      fontSize: 13,
    },
  });