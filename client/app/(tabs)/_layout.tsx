import React from 'react';
import { SymbolView } from 'expo-symbols';
import { Link, Tabs } from 'expo-router';
import { Platform, Pressable, Text } from 'react-native';

import Colors from '@/constants/Colors';
import { useColorScheme } from '@/components/useColorScheme';
import { useClientOnlyValue } from '@/components/useClientOnlyValue';
import { useAppTheme } from '../../context/ThemeContext';
import { useRole } from '../../context/RoleContext';

export default function TabLayout() {
  const colorScheme = useColorScheme();
  const { isDark } = useAppTheme();
  const { logout } = useRole();

  return (
    <Tabs
      screenOptions={{
        tabBarActiveTintColor: '#2E5BFF', // Electric Blue
        tabBarStyle: {
          backgroundColor: isDark ? '#121212' : '#ffffff',
          borderTopWidth: 2,
          borderTopColor: '#000',
        },
        headerStyle: {
          backgroundColor: isDark ? '#121212' : '#ffffff',
          borderBottomWidth: 2,
          borderBottomColor: '#000',
          shadowColor: '#000',
          shadowOffset: { width: 0, height: 4 },
          shadowOpacity: 1,
          shadowRadius: 0,
          elevation: 4
        },
        headerTintColor: isDark ? '#ffffff' : '#000000',
        headerTitleStyle: {
          fontWeight: '900',
        },
        headerShown: useClientOnlyValue(false, true),
        headerRight: () => (
          <Pressable 
            onPress={logout} 
            style={{ 
              marginRight: 16, 
              padding: 8,
              borderRadius: 4,
              backgroundColor: isDark ? '#1a1a1a' : '#f0f0f0',
            }}
          >
            <Text style={{ fontSize: 20 }}>🚪</Text>
          </Pressable>
        ),
      }}>
      <Tabs.Screen
        name="index"
        options={{
          title: 'User',
          tabBarIcon: ({ color }) => (
            <SymbolView
              name={{ ios: 'person.fill', android: 'person', web: 'person' }}
              tintColor={color}
              size={28}
            />
          ),
        }}
      />
      <Tabs.Screen
        name="recycler"
        options={{
          title: 'Recycler',
          tabBarIcon: ({ color }) => (
            <SymbolView
              name={{ ios: 'list.bullet', android: 'list', web: 'list' }}
              tintColor={color}
              size={28}
            />
          ),
        }}
      />
    </Tabs>
  );
}
