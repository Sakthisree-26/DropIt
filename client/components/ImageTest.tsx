import React from 'react';
import { View, Text, Image, StyleSheet } from 'react-native';

// Simple test component to check image loading
export default function ImageTest() {
  const demoImage = require('../../assets/images/demo-phone.jpg');
  
  return (
    <View style={styles.container}>
      <Text>Testing Image Loading:</Text>
      
      {/* Method 1: Direct require */}
      <Image source={demoImage} style={styles.image} />
      
      {/* Method 2: Resolved URI */}
      <Image 
        source={{ uri: Image.resolveAssetSource(demoImage).uri }} 
        style={styles.image} 
        onError={() => console.log('Method 2 failed')}
        onLoad={() => console.log('Method 2 success')}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  image: {
    width: 100,
    height: 100,
    margin: 10,
    backgroundColor: '#f0f0f0',
  },
});