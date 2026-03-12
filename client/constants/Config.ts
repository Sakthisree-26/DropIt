import { Platform } from 'react-native';
import Constants from 'expo-constants';

/**
 * API Configuration for Garbycle
 * 
 * AUTOMATIC DETECTION:
 * - Uses localhost for iOS Simulator
 * - Uses 10.0.2.2 for Android Emulator
 * - For REAL DEVICES: Set your computer's IP below
 */

// 🚨 IMPORTANT: Replace with your Mac's local IP for real device testing
// Find it with: ifconfig | grep "inet " | grep -v 127.0.0.1
const LOCAL_IP = '192.168.42.226'; // <-- YOUR MAC'S CURRENT IP

const getBaseUrl = () => {
  if (__DEV__) {
    // Development mode
    if (Platform.OS === 'android') {
      // Check if running on emulator or real device
      const { isDevice } = Constants;
      return isDevice 
        ? `http://${LOCAL_IP}:8000`  // Real Android device
        : 'http://10.0.2.2:8000';     // Android emulator
    }
    
    if (Platform.OS === 'ios') {
      const { isDevice } = Constants;
      return isDevice
        ? `http://${LOCAL_IP}:8000`   // Real iOS device
        : 'http://127.0.0.1:8000';    // iOS simulator
    }
    
    // Web
    return 'http://127.0.0.1:8000';
  }
  
  // Production
  return 'https://your-production-api.com';
};

export const API_CONFIG = {
  BASE_URL: getBaseUrl(),
  
  ENDPOINTS: {
    ESTIMATE_PRICE: '/estimate-price',
    ESTIMATE_QUESTIONS: '/estimate-questions',
    OPTIMIZE_ROUTE: '/optimize-route',
    ROUTE_COMPARE: '/route/compare',
    NEARBY_CENTERS: '/centers/nearby',
    MARKET_FACTORS: '/market-factors',
    LOCATION_SEARCH: '/location/search',
    PICKUPS_TODAY: '/pickups/today',
    BOOKINGS: '/bookings',
  }
};

// Helper function to get full endpoint URL
export const getEndpoint = (endpoint: keyof typeof API_CONFIG.ENDPOINTS): string => {
  return `${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS[endpoint]}`;
};

console.log('🌐 Garbycle API Base URL:', API_CONFIG.BASE_URL);

