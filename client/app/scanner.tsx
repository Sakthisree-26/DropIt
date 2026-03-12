import React, { useState } from 'react';
import { View, Text, StyleSheet, Alert, ActivityIndicator, Platform } from 'react-native';
import { Camera, CameraView, useCameraPermissions } from 'expo-camera';
import { router } from 'expo-router';
import Constants from 'expo-constants';
import { useAppTheme } from '../context/ThemeContext';
import { NeoButton } from '../components/NeoButton';
import { getEndpoint } from '../constants/Config';

export default function ScannerScreen() {
  const { isDark } = useAppTheme();
  const [permission, requestPermission] = useCameraPermissions();
  const [scanned, setScanned] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState<any>(null);
  const isIosSimulator = Platform.OS === 'ios' && !Constants.isDevice;

  if (!permission) {
    return <View />;
  }

  if (!permission.granted) {
    return (
      <View className={`flex-1 items-center justify-center p-6 ${isDark ? 'bg-[#121212]' : 'bg-gray-100'}`}>
        <Text className={`text-xl font-black mb-6 text-center ${isDark ? 'text-white' : 'text-black'}`}>
          WE NEED CAMERA ACCESS TO SCAN QR CODES
        </Text>
        <NeoButton title="GRANT PERMISSION" onPress={requestPermission} />
      </View>
    );
  }

  const handleBarCodeScanned = async ({ type, data }: { type: string; data: string }) => {
    setScanned(true);
    setProcessing(true);
    
    // Assume data is a booking ID like "EWASTE-BOOKING-xyz"
    const bookingId = data.replace('EWASTE-BOOKING-', '').replace('EWASTE-MOCK-', '');
    
    try {
      const response = await fetch(getEndpoint('NEARBY_CENTERS').replace('/centers/nearby', `/bookings/${bookingId}/scan`), {
        method: 'POST',
      });
      
      const resultData = await response.json();
      setResult(resultData);
    } catch (e) {
      Alert.alert('ERROR', 'FAILED TO SCAN BOOKING. BACKEND UNREACHABLE?');
      setResult({
        BOOKING_ID: bookingId,
        STATUS: 'COMPLETED (MOCK fallback)',
        ITEMS_ASSESSED: true
      });
    } finally {
      setProcessing(false);
    }
  };

  const runDemoScan = async () => {
    setScanned(true);
    setProcessing(true);

    try {
      const demoBookingId = 'GARBYCLE-DEMO-BOOKING';
      const response = await fetch(getEndpoint('NEARBY_CENTERS').replace('/centers/nearby', `/bookings/${demoBookingId}/scan`), {
        method: 'POST',
      });

      if (response.ok) {
        const resultData = await response.json();
        setResult(resultData);
      } else {
        setResult({
          BOOKING_ID: demoBookingId,
          STATUS: 'COMPLETED (SIMULATOR DEMO)',
          ITEMS_ASSESSED: true,
        });
      }
    } catch {
      setResult({
        BOOKING_ID: 'GARBYCLE-DEMO-BOOKING',
        STATUS: 'COMPLETED (SIMULATOR DEMO)',
        ITEMS_ASSESSED: true,
      });
    } finally {
      setProcessing(false);
    }
  };

  if (result) {
    return (
      <View className={`flex-1 p-6 justify-center ${isDark ? 'bg-[#121212]' : 'bg-gray-100'}`}>
        <View className="w-full p-6 bg-[#2E5BFF] border-4 border-black rounded-lg"
              style={{ shadowColor: '#000', shadowOffset: { width: 8, height: 8 }, shadowOpacity: 1, shadowRadius: 0, elevation: 8 }}>
          <Text className="text-3xl font-black text-white mb-4">✅ SCANNED!</Text>
          
          <View className="bg-white border-3 border-black rounded p-4 mb-4">
            <Text className="text-sm font-bold text-gray-600 mb-1">BOOKING ID:</Text>
            <Text className="text-lg font-black text-black" numberOfLines={1} ellipsizeMode="middle">{result.BOOKING_ID}</Text>
          </View>
          
          <View className="bg-white border-3 border-black rounded p-4 mb-4">
            <Text className="text-sm font-bold text-gray-600 mb-1">STATUS:</Text>
            <Text className="text-xl font-black text-black">{result.STATUS}</Text>
          </View>
          
          <NeoButton 
            title="CONFIRM & PAY" 
            variant="secondary"
            onPress={() => {
              Alert.alert('PAYMENT', 'PAYMENT INTEGRATION PLACEHOLDER 💸');
              router.back();
            }}
          />
        </View>
      </View>
    );
  }

  if (isIosSimulator) {
    return (
      <View className={`flex-1 p-6 justify-center ${isDark ? 'bg-[#121212]' : 'bg-gray-100'}`}>
        <View
          className={`w-full p-6 rounded-lg border-4 border-black ${isDark ? 'bg-zinc-900' : 'bg-white'}`}
          style={{
            shadowColor: '#000',
            shadowOffset: { width: 8, height: 8 },
            shadowOpacity: 1,
            shadowRadius: 0,
            elevation: 8,
          }}
        >
          <Text className={`text-2xl font-black mb-3 text-center ${isDark ? 'text-white' : 'text-black'}`}>
            IOS SIMULATOR DEMO MODE
          </Text>
          <Text className={`text-sm font-bold mb-6 text-center ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            CAMERA IS NOT AVAILABLE. TAP BELOW TO SIMULATE A QR SCAN.
          </Text>
          {processing ? (
            <ActivityIndicator size="large" color="#2E5BFF" />
          ) : (
            <NeoButton title="SELECT DEMO QR" onPress={runDemoScan} />
          )}
        </View>
      </View>
    );
  }

  return (
    <View className="flex-1 bg-black">
      <CameraView
        style={StyleSheet.absoluteFillObject}
        barcodeScannerSettings={{
          barcodeTypes: ["qr"],
        }}
        onBarcodeScanned={scanned ? undefined : handleBarCodeScanned}
      >
        <View className="flex-1 bg-transparent flex-row justify-center items-center">
          <View className="w-64 h-64 border-4 border-[#2E5BFF] bg-transparent" />
        </View>
        <View className="absolute bottom-10 left-0 right-0 p-6 flex-row justify-center">
          {processing ? (
            <ActivityIndicator size="large" color="#2E5BFF" />
          ) : (
            <NeoButton 
              title="CANCEL SCAN" 
              variant="primary"
              onPress={() => router.back()} 
            />
          )}
        </View>
      </CameraView>
    </View>
  );
}
