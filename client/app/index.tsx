import React from 'react';
import { View, Text } from 'react-native';
import { Redirect } from 'expo-router';
import { useAppTheme } from '../context/ThemeContext';
import { useRole } from '../context/RoleContext';
import { NeoButton } from '../components/NeoButton';

export default function LoginScreen() {
  const { isDark } = useAppTheme();
  const { role, setRole, isLoggedIn } = useRole();

  if (isLoggedIn) {
    return <Redirect href="/(tabs)" />;
  }

  return (
    <View className={`flex-1 items-center justify-center p-6 ${isDark ? 'bg-[#121212]' : 'bg-white'}`}>
      {/* Logo/Title */}
      <View className="items-center mb-12">
        <Text className="text-6xl mb-4">♻️</Text>
        <Text className={`text-5xl font-black mb-2 ${isDark ? 'text-white' : 'text-black'}`}>
          GARBYCLE
        </Text>
        <Text className={`text-sm font-bold ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
          AI-POWERED E-WASTE MARKETPLACE
        </Text>
      </View>

      {/* Role Selection Cards */}
      <View className="w-full gap-6">
        {/* User Card */}
        <View
          className={`w-full p-8 rounded-lg border-4 border-black ${isDark ? 'bg-zinc-900' : 'bg-white'}`}
          style={{
            shadowColor: '#000',
            shadowOffset: { width: 8, height: 8 },
            shadowOpacity: 1,
            shadowRadius: 0,
            elevation: 8,
          }}
        >
          <Text className={`text-3xl font-black mb-3 ${isDark ? 'text-white' : 'text-black'}`}>
            👤 I'M A USER
          </Text>
          <Text className={`text-sm font-bold mb-6 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            I WANT TO SELL MY E-WASTE
          </Text>
          <NeoButton 
            title="LOGIN AS USER" 
            onPress={() => setRole('USER')}
          />
        </View>

        {/* Recycler Card */}
        <View
          className={`w-full p-8 rounded-lg border-4 border-black ${isDark ? 'bg-zinc-900' : 'bg-white'}`}
          style={{
            shadowColor: '#000',
            shadowOffset: { width: 8, height: 8 },
            shadowOpacity: 1,
            shadowRadius: 0,
            elevation: 8,
          }}
        >
          <Text className={`text-3xl font-black mb-3 ${isDark ? 'text-white' : 'text-black'}`}>
            🚚 I'M A RECYCLER
          </Text>
          <Text className={`text-sm font-bold mb-6 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
            I COLLECT & PROCESS E-WASTE
          </Text>
          <NeoButton 
            title="LOGIN AS RECYCLER" 
            onPress={() => setRole('RECYCLER')}
            variant="secondary"
          />
        </View>
      </View>

      {/* Demo Info */}
      <View className="mt-8">
        <Text className={`text-xs font-bold text-center ${isDark ? 'text-gray-500' : 'text-gray-400'}`}>
          DEMO MODE • v1.0
        </Text>
      </View>
    </View>
  );
}
