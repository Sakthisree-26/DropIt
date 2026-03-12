import React, { useEffect, useRef, useState } from 'react';
import {
  View,
  Text,
  ScrollView,
  TextInput,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
  Animated,
  StyleSheet,
  Linking,
  Platform,
} from 'react-native';
import * as Location from 'expo-location';
import { NeoButton } from '../components/NeoButton';
import { getEndpoint } from '../constants/Config';

// ─── Types ────────────────────────────────────────────────────────────────────
interface Center {
  id: string;
  name: string;
  address: string;
  distance: number;
  lat: number;
  lon: number;
}

// ─── Centers Screen ───────────────────────────────────────────────────────────
export default function CentersScreen() {
  const [step, setStep]         = useState<'ASK' | 'LOADING' | 'LIST' | 'EMPTY' | 'MANUAL'>('ASK');
  const [centers, setCenters]   = useState<Center[]>([]);
  const [searchText, setSearch] = useState('');
  const [searching, setSearching] = useState(false);
  const [bookedId, setBookedId] = useState<string | null>(null);
  const [booking, setBooking]   = useState(false);

  // fade-in animation for list
  const listOpacity = useRef(new Animated.Value(0)).current;

  function fadeInList() {
    listOpacity.setValue(0);
    Animated.timing(listOpacity, { toValue: 1, duration: 350, useNativeDriver: true }).start();
  }

  // ─── Use current location ─────────────────────────────────────────────────
  async function useMyLocation() {
    setStep('LOADING');
    try {
      const { status } = await Location.requestForegroundPermissionsAsync();
      if (status !== 'granted') {
        Alert.alert(
          'Location access needed',
          'We need your location to find the nearest drop-off centers. You can also type your city below.',
          [
            { text: 'Type city instead', onPress: () => setStep('MANUAL') },
            { text: 'OK' },
          ]
        );
        setStep('MANUAL');
        return;
      }
      const loc = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced });
      await loadCenters(loc.coords.latitude, loc.coords.longitude);
    } catch {
      setStep('MANUAL');
    }
  }

  async function loadCenters(lat: number, lon: number) {
    try {
      const res  = await fetch(`${getEndpoint('NEARBY_CENTERS')}?lat=${lat}&lon=${lon}&radius=15000`);
      const data = await res.json();
      const list: Center[] = (data.DATA || data.centers || data.CENTERS || []).map((c: any) => ({
        id:       c.id || String(Math.random()),
        name:     c.name || 'Recycling Center',
        address:  c.address || c.formatted || 'Address not available',
        distance: Number(c.distance || 0),
        lat:      Number(c.lat || c.latitude  || lat),
        lon:      Number(c.lon || c.longitude || lon),
      }));
      setCenters(list);
      setStep(list.length > 0 ? 'LIST' : 'EMPTY');
      if (list.length > 0) fadeInList();
    } catch {
      setStep('EMPTY');
    }
  }

  // ─── Manual city search ───────────────────────────────────────────────────
  async function searchCity() {
    if (searchText.trim().length < 2) return;
    setSearching(true);
    try {
      const res  = await fetch(`${getEndpoint('LOCATION_SEARCH')}?query=${encodeURIComponent(searchText.trim())}`);
      const data = await res.json();
      const lat  = data.DATA?.lat || data.lat;
      const lon  = data.DATA?.lon || data.lon;
      if (!lat || !lon) {
        Alert.alert('Not found', 'Could not find that city. Try a different name.');
        return;
      }
      setStep('LOADING');
      await loadCenters(lat, lon);
    } catch {
      Alert.alert('Search failed', 'Please check your internet and try again.');
    } finally {
      setSearching(false);
    }
  }

  // ─── Book ─────────────────────────────────────────────────────────────────
  async function book(center: Center) {
    setBooking(true);
    try {
      const res  = await fetch(getEndpoint('BOOKINGS'), {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({
          user_id:   'user_demo_01',
          center_id: center.id,
          items:     { Device: 1 },
        }),
      });
      const data = await res.json();
      if (res.ok && data.BOOKING_ID) {
        setBookedId(center.id);
        Alert.alert('Booking confirmed!', `Your drop-off at ${center.name} is set.\nRef: ${data.BOOKING_ID.slice(0, 8)}…`);
      } else {
        throw new Error(data.MESSAGE || 'Booking failed');
      }
    } catch (err: any) {
      Alert.alert('Could not book', err?.message || 'Please try again.');
    } finally {
      setBooking(false);
    }
  }

  function openMaps(center: Center) {
    const url = Platform.OS === 'ios'
      ? `maps://?daddr=${center.lat},${center.lon}`
      : `geo:${center.lat},${center.lon}?q=${encodeURIComponent(center.name)}`;
    Linking.openURL(url).catch(() =>
      Linking.openURL(`https://maps.google.com/?q=${center.lat},${center.lon}`)
    );
  }

  const distLabel = (m: number) =>
    m < 1000 ? `${Math.round(m)} m away` : `${(m / 1000).toFixed(1)} km away`;

  // ─── Render ───────────────────────────────────────────────────────────────
  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.container}
      showsVerticalScrollIndicator={false}
      keyboardShouldPersistTaps="handled"
    >
      {/* ── Header ── */}
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Drop-off centers</Text>
        <Text style={styles.headerSub}>Find a place to hand in your device safely.</Text>
      </View>

      {/* ── Ask for location ── */}
      {step === 'ASK' && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Where are you?</Text>
          <Text style={styles.cardSub}>
            We'll find the closest centers. Your location is only used to search — it's never stored.
          </Text>
          <NeoButton title="Use my current location" onPress={useMyLocation} />
          <TouchableOpacity onPress={() => setStep('MANUAL')} style={styles.manualLink}>
            <Text style={styles.manualLinkText}>Type city or pincode instead</Text>
          </TouchableOpacity>
        </View>
      )}

      {/* ── Loading ── */}
      {step === 'LOADING' && (
        <View style={[styles.card, styles.centeredCard]}>
          <ActivityIndicator size="large" color="#000" />
          <Text style={styles.loadingText}>Finding centers near you…</Text>
        </View>
      )}

      {/* ── Manual search ── */}
      {(step === 'MANUAL' || step === 'EMPTY') && (
        <View style={styles.card}>
          {step === 'EMPTY' && (
            <Text style={styles.emptyNote}>No centers found at your location. Try a nearby city.</Text>
          )}
          <Text style={styles.label}>City or pincode</Text>
          <TextInput
            style={styles.input}
            placeholder="e.g. Chennai, 600001"
            placeholderTextColor="#999"
            value={searchText}
            onChangeText={setSearch}
            returnKeyType="search"
            onSubmitEditing={searchCity}
          />
          {searching ? (
            <ActivityIndicator size="small" color="#000" style={{ marginTop: 8 }} />
          ) : (
            <NeoButton title="Search" onPress={searchCity} disabled={searchText.trim().length < 2} />
          )}
          <TouchableOpacity onPress={useMyLocation} style={styles.manualLink}>
            <Text style={styles.manualLinkText}>Use my current location instead</Text>
          </TouchableOpacity>
        </View>
      )}

      {/* ── Center list ── */}
      {step === 'LIST' && centers.length > 0 && (
        <Animated.View style={{ opacity: listOpacity }}>
          <Text style={styles.sectionLabel}>{centers.length} centers nearby</Text>
          {centers.map((c, i) => {
            const isBooked = bookedId === c.id;
            return (
              <View key={c.id} style={[styles.centerCard, isBooked && styles.centerCardBooked]}>
                {/* Rank badge */}
                <View style={styles.rankBadge}>
                  <Text style={styles.rankText}>{i + 1}</Text>
                </View>
                <View style={styles.centerInfo}>
                  <Text style={styles.centerName} numberOfLines={1}>{c.name}</Text>
                  <Text style={styles.centerAddress} numberOfLines={2}>{c.address}</Text>
                  <Text style={styles.centerDistance}>{distLabel(c.distance)}</Text>
                </View>
                <View style={styles.centerActions}>
                  <TouchableOpacity style={styles.actionBtn} onPress={() => openMaps(c)}>
                    <Text style={styles.actionBtnText}>Directions</Text>
                  </TouchableOpacity>
                  <TouchableOpacity
                    style={[styles.actionBtn, styles.actionBtnPrimary, isBooked && styles.actionBtnBooked]}
                    onPress={() => !isBooked && !booking && book(c)}
                    disabled={booking || isBooked}
                  >
                    <Text style={[styles.actionBtnText, styles.actionBtnPrimaryText]}>
                      {isBooked ? 'Booked ✓' : booking ? '…' : 'Book slot'}
                    </Text>
                  </TouchableOpacity>
                </View>
              </View>
            );
          })}

          {/* Search again */}
          <TouchableOpacity onPress={() => setStep('MANUAL')} style={styles.searchAgain}>
            <Text style={styles.searchAgainText}>Search a different area</Text>
          </TouchableOpacity>
        </Animated.View>
      )}
    </ScrollView>
  );
}

// ─── Styles ───────────────────────────────────────────────────────────────────
const NEO = {
  shadowColor: '#000',
  shadowOffset: { width: 5, height: 5 },
  shadowOpacity: 1,
  shadowRadius: 0,
  elevation: 6,
};

const styles = StyleSheet.create({
  screen:    { flex: 1, backgroundColor: '#F5F5F0' },
  container: { padding: 20, paddingBottom: 50 },

  header:      { marginBottom: 20 },
  headerTitle: { fontSize: 28, fontWeight: '900', color: '#000', letterSpacing: -0.5 },
  headerSub:   { fontSize: 14, fontWeight: '600', color: '#555', marginTop: 4 },

  card: {
    backgroundColor: '#fff', borderWidth: 3, borderColor: '#000',
    borderRadius: 14, padding: 18, marginBottom: 16, ...NEO,
  },
  centeredCard: { alignItems: 'center', paddingVertical: 32 },
  cardTitle:   { fontSize: 18, fontWeight: '900', color: '#000', marginBottom: 6 },
  cardSub:     { fontSize: 14, fontWeight: '600', color: '#555', marginBottom: 18, lineHeight: 20 },

  emptyNote: {
    fontSize: 13, fontWeight: '700', color: '#C62828',
    marginBottom: 14, backgroundColor: '#FFEBEE',
    padding: 10, borderRadius: 6,
  },

  label: { fontSize: 12, fontWeight: '900', color: '#000', textTransform: 'uppercase', letterSpacing: 0.5, marginBottom: 8 },
  input: {
    backgroundColor: '#F5F5F0', borderWidth: 2, borderColor: '#000',
    borderRadius: 8, padding: 12, fontSize: 15, fontWeight: '700',
    color: '#000', marginBottom: 12,
  },

  manualLink:     { alignItems: 'center', paddingTop: 12 },
  manualLinkText: { fontSize: 13, fontWeight: '700', color: '#555', textDecorationLine: 'underline' },

  loadingText: { fontSize: 14, fontWeight: '700', color: '#000', marginTop: 12 },

  sectionLabel: {
    fontSize: 13, fontWeight: '900', color: '#000',
    textTransform: 'uppercase', letterSpacing: 0.5,
    marginBottom: 12,
  },

  centerCard: {
    backgroundColor: '#fff', borderWidth: 3, borderColor: '#000',
    borderRadius: 14, marginBottom: 14, flexDirection: 'row',
    alignItems: 'stretch', overflow: 'hidden', ...NEO,
  },
  centerCardBooked: { borderColor: '#00C853', backgroundColor: '#F0FFF4' },

  rankBadge: {
    width: 44, backgroundColor: '#000',
    alignItems: 'center', justifyContent: 'center',
  },
  rankText: { fontSize: 18, fontWeight: '900', color: '#fff' },

  centerInfo:     { flex: 1, padding: 12 },
  centerName:     { fontSize: 15, fontWeight: '900', color: '#000', marginBottom: 3 },
  centerAddress:  { fontSize: 12, fontWeight: '600', color: '#555', marginBottom: 4, lineHeight: 16 },
  centerDistance: { fontSize: 12, fontWeight: '800', color: '#2E5BFF' },

  centerActions: {
    padding: 10, justifyContent: 'space-between', gap: 8,
  },
  actionBtn: {
    borderWidth: 2, borderColor: '#000', borderRadius: 8,
    paddingHorizontal: 10, paddingVertical: 7, alignItems: 'center',
  },
  actionBtnPrimary: { backgroundColor: '#000' },
  actionBtnBooked:  { backgroundColor: '#00C853', borderColor: '#00C853' },
  actionBtnText:        { fontSize: 12, fontWeight: '800', color: '#000' },
  actionBtnPrimaryText: { color: '#fff' },

  searchAgain: { alignItems: 'center', paddingVertical: 16 },
  searchAgainText: { fontSize: 13, fontWeight: '700', color: '#555', textDecorationLine: 'underline' },
});
