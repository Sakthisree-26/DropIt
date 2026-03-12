import React from 'react';
import { View, Text } from 'react-native';

const MapView = ({ children, style, ...props }: any) => (
    <View style={[style, { justifyContent: 'center', alignItems: 'center', backgroundColor: '#e0e0e0' }]}>
        <Text>Map is not supported on Web.</Text>
    </View>
);

const Marker = () => null;
const Polyline = () => null;

export { Marker, Polyline };
export default MapView;
