import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  View,
  Text,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
  Animated,
  StyleSheet,
  Dimensions,
} from 'react-native';
import MapView, { Marker, Polyline, PROVIDER_DEFAULT } from 'react-native-maps';
import { NeoButton } from '../../components/NeoButton';
import { getEndpoint } from '../../constants/Config';

const { width } = Dimensions.get('window');

// ─── Types ────────────────────────────────────────────────────────────────────
interface Pickup {
  id: string;
  area: string;
  lat: number;
  lon: number;
  category: string;
  estimated_value: string;
  status: string;
}

interface RouteCompare {
  baselineRoute: { lat: number; lon: number }[];
  optimizedRoute: { lat: number; lon: number }[];
  baselineKm: number;
  optimizedKm: number;
  savedKm: number;
  savingsPct: number;
}

// ─── Recycler Screen ──────────────────────────────────────────────────────────
export default function RecyclerScreen() {
  const [pickups, setPickups]           = useState<Pickup[]>([]);
  const [loadingPickups, setLoadingPickups] = useState(true);
  const [optimizing, setOptimizing]     = useState(false);
  const [routeData, setRouteData]       = useState<RouteCompare | null>(null);
  const [showSavings, setShowSavings]   = useState(false);

  // saved-km bar animation
  const barWidth = useRef(new Animated.Value(0)).current;
  const savingsOpacity = useRef(new Animated.Value(0)).current;
  const mapRef = useRef<MapView>(null);

  // ─── Load today's pickups ─────────────────────────────────────────────────
  const loadPickups = useCallback(async () => {
    setLoadingPickups(true);
    try {
      const res  = await fetch(getEndpoint('PICKUPS_TODAY'));
      const data = await res.json();
      const rows: Pickup[] = (data.DATA || data.PICKUPS || data.pickups || []).map((p: any) => ({
        id:              p.id || p.booking_id || String(Math.random()),
        area:            p.area || p.location || 'Unknown area',
        lat:             Number(p.lat || p.latitude  || 13.0827),
        lon:             Number(p.lon || p.longitude || 80.2707),
        category:        p.category || p.item_category || 'Device',
        estimated_value: p.estimated_value || p.price || '—',
        status:          p.status || 'PENDING',
      }));
      setPickups(rows);
    } catch {
      Alert.alert('Could not load pickups', 'Please check your connection and try again.');
    } finally {
      setLoadingPickups(false);
    }
  }, []);

  useEffect(() => { loadPickups(); }, [loadPickups]);

  // ─── Optimize ─────────────────────────────────────────────────────────────
  async function optimizeRoute() {
    if (pickups.length < 2) {
      Alert.alert('Need more stops', 'Add at least 2 pickups to optimise the route.');
      return;
    }
    setOptimizing(true);
    try {
      const locs = pickups.map(p => ({ lat: p.lat, lon: p.lon }));
      const res  = await fetch(getEndpoint('ROUTE_COMPARE'), {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ locations: locs }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.MESSAGE || 'Optimisation failed');

      const baseline  = (data.BASELINE_ROUTE  || locs) as { lat: number; lon: number }[];
      const optimized = (data.OPTIMIZED_ROUTE || locs) as { lat: number; lon: number }[];

      setRouteData({
        baselineRoute:  baseline,
        optimizedRoute: optimized,
        baselineKm:     Number(data.BASELINE_DISTANCE_KM   || 0),
        optimizedKm:    Number(data.OPTIMIZED_DISTANCE_KM  || 0),
        savedKm:        Number(data.DISTANCE_SAVED_KM      || 0),
        savingsPct:     Number(data.SAVINGS_PERCENT        || 0),
      });
      setShowSavings(true);

      // Animate savings bar in
      barWidth.setValue(0);
      savingsOpacity.setValue(0);
      Animated.parallel([
        Animated.timing(savingsOpacity, { toValue: 1, duration: 400, useNativeDriver: false }),
        Animated.timing(barWidth, { toValue: 1, duration: 800, useNativeDriver: false }),
      ]).start();

      // Fit map to all points
      const allPts = [...baseline, ...optimized];
      mapRef.current?.fitToCoordinates(
        allPts.map(p => ({ latitude: p.lat, longitude: p.lon })),
        { edgePadding: { top: 50, right: 50, bottom: 50, left: 50 }, animated: true }
      );
    } catch (err: any) {
      Alert.alert('Optimisation failed', err?.message || 'Please try again.');
    } finally {
      setOptimizing(false);
    }
  }

  // ─── Map region from pickups ───────────────────────────────────────────────
  const mapRegion = pickups.length > 0
    ? {
        latitude:       pickups[0].lat,
        longitude:      pickups[0].lon,
        latitudeDelta:  0.08,
        longitudeDelta: 0.08,
      }
    : { latitude: 13.0827, longitude: 80.2707, latitudeDelta: 0.1, longitudeDelta: 0.1 };

  const fuelSaved = routeData ? (routeData.savedKm / 12 * 100).toFixed(0) : '0'; // ~12 km/l petrol van

  // ─── Render ───────────────────────────────────────────────────────────────
  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.container}
      showsVerticalScrollIndicator={false}
    >
      {/* ── Header ── */}
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Today's pickups</Text>
        <Text style={styles.headerSub}>
          {loadingPickups ? 'Loading…' : `${pickups.length} stop${pickups.length !== 1 ? 's' : ''} scheduled`}
        </Text>
      </View>

      {/* ── Pickup Table ── */}
      <View style={styles.card}>
        {loadingPickups ? (
          <ActivityIndicator size="large" color="#000" style={{ marginVertical: 20 }} />
        ) : pickups.length === 0 ? (
          <View style={styles.emptyBox}>
            <Text style={styles.emptyText}>No pickups scheduled for today.</Text>
            <TouchableOpacity onPress={loadPickups} style={styles.refreshBtn}>
              <Text style={styles.refreshBtnText}>Refresh</Text>
            </TouchableOpacity>
          </View>
        ) : (
          <>
            {/* Table header */}
            <View style={styles.tableHeader}>
              <Text style={[styles.tableCol, { flex: 2 }]}>Area</Text>
              <Text style={[styles.tableCol, { flex: 1.5 }]}>Item</Text>
              <Text style={[styles.tableCol, { flex: 1 }]}>Value</Text>
              <Text style={[styles.tableCol, { flex: 1 }]}>Status</Text>
            </View>
            {pickups.map((p, i) => (
              <View key={p.id} style={[styles.tableRow, i % 2 === 1 && styles.tableRowAlt]}>
                <Text style={[styles.tableCell, { flex: 2 }]} numberOfLines={1}>{p.area}</Text>
                <Text style={[styles.tableCell, { flex: 1.5 }]} numberOfLines={1}>{p.category}</Text>
                <Text style={[styles.tableCell, { flex: 1 }]} numberOfLines={1}>{p.estimated_value}</Text>
                <View style={[styles.statusBadge, p.status === 'COMPLETED' && styles.statusDone]}>
                  <Text style={styles.statusText} numberOfLines={1}>
                    {p.status === 'COMPLETED' ? 'Done' : 'Pending'}
                  </Text>
                </View>
              </View>
            ))}
          </>
        )}
      </View>

      {/* ── Map ── */}
      {pickups.length > 0 && (
        <View style={styles.mapCard}>
          <MapView
            ref={mapRef}
            provider={PROVIDER_DEFAULT}
            style={styles.map}
            initialRegion={mapRegion}
            showsCompass={false}
          >
            {/* Markers */}
            {pickups.map((p, i) => (
              <Marker
                key={p.id}
                coordinate={{ latitude: p.lat, longitude: p.lon }}
                title={`Stop ${i + 1} – ${p.area}`}
                description={p.category}
              />
            ))}

            {/* Blue = original route (fades when optimised route appears) */}
            {pickups.length >= 2 && (
              <Polyline
                coordinates={
                  (routeData?.baselineRoute || pickups).map(p => ({ latitude: p.lat, longitude: p.lon }))
                }
                strokeColor={routeData ? 'rgba(46,91,255,0.25)' : 'rgba(46,91,255,1)'}
                strokeWidth={4}
                lineDashPattern={routeData ? [6, 4] : undefined}
              />
            )}

            {/* Green = optimised route (only visible after optimise) */}
            {routeData && (
              <Polyline
                coordinates={routeData.optimizedRoute.map(p => ({ latitude: p.lat, longitude: p.lon }))}
                strokeColor="#00C853"
                strokeWidth={5}
              />
            )}
          </MapView>

          {/* Legend */}
          <View style={styles.legend}>
            <View style={styles.legendItem}>
              <View style={[styles.legendDot, { backgroundColor: '#2E5BFF' }]} />
              <Text style={styles.legendText}>Original route</Text>
            </View>
            {routeData && (
              <View style={styles.legendItem}>
                <View style={[styles.legendDot, { backgroundColor: '#00C853' }]} />
                <Text style={styles.legendText}>Optimised route</Text>
              </View>
            )}
          </View>
        </View>
      )}

      {/* ── Optimise Button ── */}
      {pickups.length >= 2 && !showSavings && (
        <View style={styles.optimiseBox}>
          {optimizing ? (
            <View style={styles.loadingRow}>
              <ActivityIndicator size="small" color="#000" />
              <Text style={styles.loadingText}>  Finding the fastest route…</Text>
            </View>
          ) : (
            <NeoButton title="Optimise route" onPress={optimizeRoute} />
          )}
        </View>
      )}

      {/* ── Savings Dashboard ── */}
      {showSavings && routeData && (
        <Animated.View style={[styles.savingsCard, { opacity: savingsOpacity }]}>
          <Text style={styles.savingsTitle}>Route savings</Text>

          {/* Big number */}
          <View style={styles.savingsBig}>
            <Text style={styles.savingsBigKm}>{routeData.savedKm.toFixed(1)} km</Text>
            <Text style={styles.savingsBigLabel}>saved today</Text>
          </View>

          {/* Before / After bars */}
          <View style={styles.barsSection}>
            <Text style={styles.barsLabel}>Before</Text>
            <View style={styles.barTrack}>
              <View style={[styles.barFill, { width: '100%', backgroundColor: '#2E5BFF' }]} />
            </View>
            <Text style={styles.barValue}>{routeData.baselineKm.toFixed(1)} km</Text>

            <Text style={styles.barsLabel}>After</Text>
            <View style={styles.barTrack}>
              <Animated.View
                style={[
                  styles.barFill,
                  {
                    backgroundColor: '#00C853',
                    width: barWidth.interpolate({
                      inputRange: [0, 1],
                      outputRange: [
                        '0%',
                        routeData.baselineKm > 0
                          ? `${Math.round((routeData.optimizedKm / routeData.baselineKm) * 100)}%`
                          : '100%',
                      ],
                    }),
                  },
                ]}
              />
            </View>
            <Text style={styles.barValue}>{routeData.optimizedKm.toFixed(1)} km</Text>
          </View>

          {/* Stats row */}
          <View style={styles.statsRow}>
            <View style={styles.statBox}>
              <Text style={styles.statVal}>{routeData.savingsPct.toFixed(0)}%</Text>
              <Text style={styles.statKey}>Less distance</Text>
            </View>
            <View style={styles.statBox}>
              <Text style={styles.statVal}>₹{fuelSaved}</Text>
              <Text style={styles.statKey}>Fuel saved</Text>
            </View>
            <View style={styles.statBox}>
              <Text style={styles.statVal}>{(Number(fuelSaved) * 2.31).toFixed(1)} kg</Text>
              <Text style={styles.statKey}>CO₂ avoided</Text>
            </View>
          </View>

          <TouchableOpacity onPress={() => { setShowSavings(false); setRouteData(null); }} style={styles.resetBtn}>
            <Text style={styles.resetBtnText}>Reset route</Text>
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

  header:     { marginBottom: 18 },
  headerTitle:{ fontSize: 28, fontWeight: '900', color: '#000', letterSpacing: -0.5 },
  headerSub:  { fontSize: 14, fontWeight: '600', color: '#555', marginTop: 4 },

  card: {
    backgroundColor: '#fff',
    borderWidth: 3, borderColor: '#000', borderRadius: 14,
    marginBottom: 16, overflow: 'hidden', ...NEO,
  },

  emptyBox:       { padding: 24, alignItems: 'center' },
  emptyText:      { fontSize: 14, fontWeight: '600', color: '#666', marginBottom: 12 },
  refreshBtn:     { borderWidth: 2, borderColor: '#000', borderRadius: 8, paddingHorizontal: 16, paddingVertical: 8 },
  refreshBtnText: { fontSize: 13, fontWeight: '800', color: '#000' },

  tableHeader: {
    flexDirection: 'row', backgroundColor: '#000',
    paddingHorizontal: 12, paddingVertical: 8,
  },
  tableCol: { fontSize: 11, fontWeight: '900', color: '#fff', textTransform: 'uppercase', letterSpacing: 0.5 },
  tableRow: { flexDirection: 'row', paddingHorizontal: 12, paddingVertical: 9, alignItems: 'center' },
  tableRowAlt: { backgroundColor: '#F5F5F0' },
  tableCell: { fontSize: 12, fontWeight: '700', color: '#000' },
  statusBadge: {
    flex: 1, backgroundColor: '#FFD600', borderRadius: 4,
    paddingHorizontal: 6, paddingVertical: 2, alignItems: 'center',
  },
  statusDone:  { backgroundColor: '#00C853' },
  statusText:  { fontSize: 10, fontWeight: '900', color: '#000' },

  mapCard: {
    borderWidth: 3, borderColor: '#000', borderRadius: 14,
    overflow: 'hidden', marginBottom: 16, ...NEO,
  },
  map: { width: '100%', height: 280 },
  legend: { flexDirection: 'row', padding: 10, gap: 16, backgroundColor: '#fff' },
  legendItem: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  legendDot:  { width: 12, height: 12, borderRadius: 6, borderWidth: 1, borderColor: '#000' },
  legendText: { fontSize: 12, fontWeight: '700', color: '#000' },

  optimiseBox: { marginBottom: 16 },
  loadingRow:  { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', paddingVertical: 14 },
  loadingText: { fontSize: 14, fontWeight: '700', color: '#000' },

  savingsCard: {
    backgroundColor: '#fff',
    borderWidth: 3, borderColor: '#000', borderRadius: 14,
    overflow: 'hidden', marginBottom: 20, ...NEO,
  },
  savingsTitle: {
    fontSize: 13, fontWeight: '900', color: '#fff',
    backgroundColor: '#00C853', padding: 12,
    textTransform: 'uppercase', letterSpacing: 1,
  },
  savingsBig:      { alignItems: 'center', paddingVertical: 20, borderBottomWidth: 2, borderColor: '#eee' },
  savingsBigKm:    { fontSize: 52, fontWeight: '900', color: '#000', letterSpacing: -1 },
  savingsBigLabel: { fontSize: 14, fontWeight: '600', color: '#666', marginTop: 4 },

  barsSection: { padding: 16, borderBottomWidth: 2, borderColor: '#eee' },
  barsLabel:   { fontSize: 12, fontWeight: '800', color: '#000', marginBottom: 4, marginTop: 8, textTransform: 'uppercase' },
  barTrack:    { height: 18, backgroundColor: '#F5F5F0', borderRadius: 4, overflow: 'hidden', borderWidth: 1, borderColor: '#ddd' },
  barFill:     { height: '100%', borderRadius: 4 },
  barValue:    { fontSize: 12, fontWeight: '700', color: '#555', marginTop: 3 },

  statsRow: {
    flexDirection: 'row', padding: 16, gap: 8,
    borderBottomWidth: 2, borderColor: '#eee',
  },
  statBox: {
    flex: 1, backgroundColor: '#F5F5F0',
    borderRadius: 8, borderWidth: 2, borderColor: '#000',
    padding: 10, alignItems: 'center',
  },
  statVal: { fontSize: 18, fontWeight: '900', color: '#000' },
  statKey: { fontSize: 11, fontWeight: '700', color: '#555', marginTop: 2, textAlign: 'center' },

  resetBtn:     { alignItems: 'center', paddingVertical: 14 },
  resetBtnText: { fontSize: 13, fontWeight: '700', color: '#555', textDecorationLine: 'underline' },
});
