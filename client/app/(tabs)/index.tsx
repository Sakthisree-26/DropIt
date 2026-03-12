import React, { useRef, useState, useEffect } from 'react';
import {
  View,
  Text,
  ScrollView,
  TextInput,
  TouchableOpacity,
  Image,
  Alert,
  ActivityIndicator,
  Platform,
  Animated,
  Dimensions,
  StyleSheet,
} from 'react-native';
import * as ImagePicker from 'expo-image-picker';
import { router } from 'expo-router';
import Constants from 'expo-constants';
import { NeoButton } from '../../components/NeoButton';
import { getEndpoint } from '../../constants/Config';
import { demoPhone } from '../../assets/images';

const { width } = Dimensions.get('window');
const isIosSimulator = Platform.OS === 'ios' && !Constants.isDevice;

// ─── Types ────────────────────────────────────────────────────────────────────
interface EstimateResult {
  classification: string;
  estimatedValue: string;
  currency: string;
  confidence: number;
  explanation: string;
  rationale: string[];
  metalBreakdown: { name: string; amount: number; value: number }[];
}

// ─── Main Screen ──────────────────────────────────────────────────────────────
export default function UserScreen() {
  // form - for simulator, use a placeholder URI or direct require
  const [selectedImage, setSelectedImage] = useState<any>(
    isIosSimulator ? demoPhone : null
  );
  const [brand, setBrand] = useState(isIosSimulator ? 'Samsung' : '');
  const [model, setModel] = useState(isIosSimulator ? 'Galaxy S21' : '');
  const [yearsUsed, setYearsUsed] = useState(isIosSimulator ? '2' : '');

  // state machine
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<EstimateResult | null>(null);

  // animations
  const cardScale   = useRef(new Animated.Value(1)).current;
  const resultOpacity = useRef(new Animated.Value(0)).current;
  const resultSlide   = useRef(new Animated.Value(30)).current;
  const spinValue     = useRef(new Animated.Value(0)).current;

  // ─── helpers ─────────────────────────────────────────────────────────────
  const formValid = brand.trim().length > 0 && model.trim().length > 0 && yearsUsed.trim().length > 0;

  function startSpin() {
    spinValue.setValue(0);
    Animated.loop(
      Animated.timing(spinValue, { toValue: 1, duration: 900, useNativeDriver: true })
    ).start();
  }

  function animateResultIn() {
    resultOpacity.setValue(0);
    resultSlide.setValue(30);
    Animated.parallel([
      Animated.timing(resultOpacity, { toValue: 1, duration: 350, useNativeDriver: true }),
      Animated.spring(resultSlide,  { toValue: 0, tension: 80, friction: 10, useNativeDriver: true }),
    ]).start();
  }

  function pressCard() {
    Animated.sequence([
      Animated.timing(cardScale, { toValue: 0.97, duration: 80, useNativeDriver: true }),
      Animated.timing(cardScale, { toValue: 1,    duration: 120, useNativeDriver: true }),
    ]).start();
  }

  // ─── image picker ────────────────────────────────────────────────────────
  async function pickImage(useCamera: boolean) {
    try {
      // For simulator "demo image", use the direct require approach
      if (isIosSimulator && useCamera) {
        setSelectedImage(demoPhone);
        console.log('Demo image set');
        setResult(null);
        return;
      }

      const perm = useCamera
        ? await ImagePicker.requestCameraPermissionsAsync()
        : await ImagePicker.requestMediaLibraryPermissionsAsync();

      if (!perm.granted) {
        Alert.alert('Permission needed', 'Please allow access to continue.');
        return;
      }

      const res = useCamera
        ? await ImagePicker.launchCameraAsync({ mediaTypes: ImagePicker.MediaTypeOptions.Images, quality: 0.85, allowsEditing: true })
        : await ImagePicker.launchImageLibraryAsync({ mediaTypes: ImagePicker.MediaTypeOptions.Images, quality: 0.85, allowsEditing: true });

      if (!res.canceled && res.assets[0]) {
        setSelectedImage(res.assets[0].uri);
        setResult(null);
      }
    } catch {
      Alert.alert('Error', 'Could not open image picker.');
    }
  }

  // ─── estimate ────────────────────────────────────────────────────────────
  async function getEstimate() {
    if (!formValid) {
      Alert.alert('Almost there', 'Please fill in brand, model, and years used.');
      return;
    }
    pressCard();
    setLoading(true);
    setResult(null);
    startSpin();

    try {
      const formData = new FormData();

      if (selectedImage) {
        if (typeof selectedImage === 'string') {
          // Handle URI string (from camera/gallery)
          const filename = selectedImage.split('/').pop() || 'photo.jpg';
          const match    = /\.(\w+)$/.exec(filename);
          const type     = match ? `image/${match[1]}` : 'image/jpeg';
          formData.append('file', { uri: selectedImage, name: filename, type } as any);
        } else {
          // Handle require object (demo image)
          const resolved = Image.resolveAssetSource(selectedImage);
          formData.append('file', { uri: resolved.uri, name: 'demo.jpg', type: 'image/jpeg' } as any);
        }
      } else {
        // backend requires an image — use the demo image as placeholder
        const resolved = Image.resolveAssetSource(demoPhone);
        formData.append('file', {
          uri: resolved.uri,
          name: 'demo.jpg',
          type: 'image/jpeg',
        } as any);
      }

      formData.append(
        'clarifications',
        JSON.stringify({ brand: brand.trim(), model: model.trim(), years_used: yearsUsed.trim() })
      );

      const response = await fetch(getEndpoint('ESTIMATE_PRICE'), {
        method: 'POST',
        body: formData,
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      const data = await response.json();

      if (!response.ok || !data.estimate) {
        throw new Error(data.MESSAGE || 'Could not get estimate.');
      }

      setResult({
        classification: String(data.category || 'Unknown'),
        estimatedValue: String(data.estimate || '0'),
        currency:       String(data.currency || 'INR'),
        confidence:     Number(data.category_confidence || 0),
        explanation:    data.breakdown?.headline || '',
        rationale:      data.breakdown?.factors || [],
        metalBreakdown: data.breakdown?.metal_breakdown?.items || [],
      });
      animateResultIn();
    } catch (err: any) {
      Alert.alert('Could not estimate', err?.message || 'Please check your internet and try again.');
    } finally {
      setLoading(false);
      spinValue.stopAnimation?.();
    }
  }

  function reset() {
    setResult(null);
    setBrand('');
    setModel('');
    setYearsUsed('');
    setSelectedImage(null);
  }

  const spin = spinValue.interpolate({ inputRange: [0, 1], outputRange: ['0deg', '360deg'] });

  // ─── Render ───────────────────────────────────────────────────────────────
  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.container}
      keyboardShouldPersistTaps="handled"
      showsVerticalScrollIndicator={false}
    >
      {/* ── Header ── */}
      <View style={styles.header}>
        <Text style={styles.headerTitle}>What's my device worth?</Text>
        <Text style={styles.headerSub}>
          {isIosSimulator ? 'Demo ready - tap "Get my estimate" ⚡' : 'Fill in 3 fields — we do the rest.'}
        </Text>
      </View>

      {/* ── Photo (optional) ── */}
      <View style={styles.card}>
        <Text style={styles.label}>Photo  <Text style={styles.optional}>(optional — helps accuracy)</Text></Text>

        {selectedImage ? (
          <TouchableOpacity onPress={() => setSelectedImage(null)} activeOpacity={0.85}>
            <Image 
              source={typeof selectedImage === 'string' ? { uri: selectedImage } : selectedImage} 
              style={styles.photoPreview} 
              resizeMode="cover" 
              onError={(error) => {
                console.log('Image loading failed:', error);
              }}
              onLoad={() => {
                console.log('Image loaded successfully');
              }}
            />
            <Text style={styles.changePhoto}>Tap to remove</Text>
          </TouchableOpacity>
        ) : (
          <View style={styles.photoRow}>
            <NeoButton
              title={isIosSimulator ? 'Use demo image' : 'Take photo'}
              onPress={() => pickImage(true)}
              variant="secondary"
            />
            <View style={{ width: 10 }} />
            <NeoButton
              title="Pick from gallery"
              onPress={() => pickImage(false)}
              variant="secondary"
            />
          </View>
        )}
      </View>

      {/* ── Form ── */}
      <Animated.View style={[styles.card, { transform: [{ scale: cardScale }] }]}>
        <Text style={styles.cardTitle}>Tell us about your device</Text>
        <Text style={styles.cardSub}>That's all we need — AI figures out the rest.</Text>

        <Text style={styles.label}>Brand</Text>
        <TextInput
          style={styles.input}
          placeholder="e.g. Samsung, Apple, Dell"
          placeholderTextColor="#999"
          value={brand}
          onChangeText={setBrand}
          autoCapitalize="words"
          returnKeyType="next"
        />

        <Text style={styles.label}>Model</Text>
        <TextInput
          style={styles.input}
          placeholder="e.g. Galaxy S21, iPhone 12"
          placeholderTextColor="#999"
          value={model}
          onChangeText={setModel}
          returnKeyType="next"
        />

        <Text style={styles.label}>How many years old?</Text>
        <TextInput
          style={styles.input}
          placeholder="e.g. 2"
          placeholderTextColor="#999"
          value={yearsUsed}
          onChangeText={setYearsUsed}
          keyboardType="numeric"
          returnKeyType="done"
          onSubmitEditing={getEstimate}
        />

        {loading ? (
          <View style={styles.loadingRow}>
            <Animated.View style={{ transform: [{ rotate: spin }] }}>
              <View style={styles.spinner} />
            </Animated.View>
            <Text style={styles.loadingText}>Checking market prices…</Text>
          </View>
        ) : (
          <NeoButton
            title="Get my estimate"
            onPress={getEstimate}
            disabled={!formValid}
          />
        )}
      </Animated.View>

      {/* ── Result ── */}
      {result ? (
        <Animated.View
          style={[
            styles.resultCard,
            { opacity: resultOpacity, transform: [{ translateY: resultSlide }] },
          ]}
        >
          {/* Big price */}
          <View style={styles.priceBox}>
            <Text style={styles.priceLabel}>Your device is worth</Text>
            <Text style={styles.priceValue}>{result.currency === 'INR' ? '₹' : result.currency} {result.estimatedValue}</Text>
            <Text style={styles.priceCategory}>{result.classification}  ·  {Math.round(result.confidence * 100)}% match</Text>
          </View>

          {/* Explanation */}
          {!!result.explanation && (
            <View style={styles.explainBox}>
              <Text style={styles.explainTitle}>Why this price?</Text>
              <Text style={styles.explainText}>{result.explanation}</Text>
            </View>
          )}

          {/* Metal Breakdown */}
          {result.metalBreakdown && result.metalBreakdown.length > 0 && (
            <View style={styles.specsBox}>
              <Text style={styles.specsTitle}>Metal Breakdown & Recovery</Text>
              {result.metalBreakdown.map((item, i) => (
                <View key={i} style={styles.specRow}>
                  <Text style={styles.specKey}>{item.name} ({item.amount}g)</Text>
                  <Text style={styles.specVal}>{result.currency === 'INR' ? '₹' : result.currency} {item.value}</Text>
                </View>
              ))}
            </View>
          )}

          {/* How we calculated */}
          {result.rationale.length > 0 && (
            <View style={styles.rationaleBox}>
              <Text style={styles.rationaleTitle}>How it's calculated</Text>
              {result.rationale.map((r, i) => (
                <Text key={i} style={styles.rationaleItem}>• {r}</Text>
              ))}
            </View>
          )}

          {/* Actions */}
          <View style={styles.actionsRow}>
            <NeoButton
              title="Find drop-off centers"
              onPress={() => router.push('/centers' as any)}
            />
          </View>
          <TouchableOpacity onPress={reset} style={styles.startAgain}>
            <Text style={styles.startAgainText}>Start again</Text>
          </TouchableOpacity>
        </Animated.View>
      ) : null}
    </ScrollView>
  );
}

// ─── Styles ───────────────────────────────────────────────────────────────────
const NEO_SHADOW = {
  shadowColor: '#000',
  shadowOffset: { width: 5, height: 5 },
  shadowOpacity: 1,
  shadowRadius: 0,
  elevation: 6,
};

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: '#F5F5F0',
  },
  container: {
    padding: 20,
    paddingBottom: 50,
  },
  header: {
    marginBottom: 20,
  },
  headerTitle: {
    fontSize: 28,
    fontWeight: '900',
    color: '#000',
    letterSpacing: -0.5,
  },
  headerSub: {
    fontSize: 14,
    fontWeight: '600',
    color: '#555',
    marginTop: 4,
  },

  // cards
  card: {
    backgroundColor: '#fff',
    borderWidth: 3,
    borderColor: '#000',
    borderRadius: 14,
    padding: 18,
    marginBottom: 16,
    ...NEO_SHADOW,
  },
  cardTitle: {
    fontSize: 18,
    fontWeight: '900',
    color: '#000',
    marginBottom: 4,
  },
  cardSub: {
    fontSize: 13,
    fontWeight: '600',
    color: '#666',
    marginBottom: 16,
  },

  // photo
  photoPreview: {
    width: '100%',
    height: 180,
    borderRadius: 8,
    borderWidth: 2,
    borderColor: '#000',
  },
  changePhoto: {
    textAlign: 'center',
    fontSize: 12,
    fontWeight: '700',
    color: '#555',
    marginTop: 6,
  },
  photoRow: {
    flexDirection: 'row',
    marginTop: 8,
  },

  // inputs
  label: {
    fontSize: 13,
    fontWeight: '800',
    color: '#000',
    marginBottom: 6,
    textTransform: 'uppercase',
    letterSpacing: 0.5,
  },
  optional: {
    fontWeight: '500',
    color: '#888',
    textTransform: 'none',
  },
  input: {
    backgroundColor: '#F5F5F0',
    borderWidth: 2,
    borderColor: '#000',
    borderRadius: 8,
    padding: 12,
    fontSize: 15,
    fontWeight: '700',
    color: '#000',
    marginBottom: 14,
  },

  // loading
  loadingRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 12,
  },
  spinner: {
    width: 22,
    height: 22,
    borderRadius: 11,
    borderWidth: 3,
    borderColor: '#000',
    borderTopColor: '#transparent',
    marginRight: 10,
  },
  loadingText: {
    fontSize: 14,
    fontWeight: '700',
    color: '#000',
  },

  // result
  resultCard: {
    backgroundColor: '#fff',
    borderWidth: 3,
    borderColor: '#000',
    borderRadius: 14,
    overflow: 'hidden',
    marginBottom: 20,
    ...NEO_SHADOW,
  },
  priceBox: {
    backgroundColor: '#2E5BFF',
    padding: 24,
    alignItems: 'center',
  },
  priceLabel: {
    fontSize: 13,
    fontWeight: '800',
    color: '#fff',
    textTransform: 'uppercase',
    letterSpacing: 1,
    marginBottom: 8,
  },
  priceValue: {
    fontSize: 52,
    fontWeight: '900',
    color: '#fff',
    letterSpacing: -1,
  },
  priceCategory: {
    fontSize: 13,
    fontWeight: '700',
    color: 'rgba(255,255,255,0.8)',
    marginTop: 8,
  },

  specsBox: {
    padding: 16,
    borderBottomWidth: 2,
    borderColor: '#eee',
  },
  specsTitle: {
    fontSize: 13,
    fontWeight: '900',
    color: '#000',
    textTransform: 'uppercase',
    letterSpacing: 0.5,
    marginBottom: 10,
  },
  specRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 6,
  },
  specKey: {
    fontSize: 13,
    fontWeight: '600',
    color: '#555',
    textTransform: 'capitalize',
  },
  specVal: {
    fontSize: 13,
    fontWeight: '800',
    color: '#000',
  },

  explainBox: {
    padding: 16,
    borderBottomWidth: 2,
    borderColor: '#eee',
    backgroundColor: '#FFFBE6',
  },
  explainTitle: {
    fontSize: 13,
    fontWeight: '900',
    color: '#000',
    textTransform: 'uppercase',
    letterSpacing: 0.5,
    marginBottom: 8,
  },
  explainText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#333',
    lineHeight: 20,
  },

  rationaleBox: {
    padding: 16,
    borderBottomWidth: 2,
    borderColor: '#eee',
  },
  rationaleTitle: {
    fontSize: 13,
    fontWeight: '900',
    color: '#000',
    textTransform: 'uppercase',
    letterSpacing: 0.5,
    marginBottom: 8,
  },
  rationaleItem: {
    fontSize: 12,
    fontWeight: '600',
    color: '#444',
    marginBottom: 4,
    lineHeight: 18,
  },

  actionsRow: {
    padding: 16,
    paddingBottom: 8,
  },
  startAgain: {
    alignItems: 'center',
    paddingBottom: 16,
    paddingTop: 4,
  },
  startAgainText: {
    fontSize: 13,
    fontWeight: '700',
    color: '#555',
    textDecorationLine: 'underline',
  },
});
