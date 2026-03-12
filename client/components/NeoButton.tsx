import React from 'react';
import { TouchableOpacity, Text, TouchableOpacityProps, View } from 'react-native';

interface ButtonProps extends TouchableOpacityProps {
    title: string;
    variant?: 'primary' | 'secondary';
}

export const NeoButton: React.FC<ButtonProps> = ({ title, variant = 'primary', style, ...props }) => {
    const bgClass = variant === 'primary' ? 'bg-[#2E5BFF]' : 'bg-white';
    const textClass = 'text-black';

    return (
        <TouchableOpacity
            activeOpacity={0.8}
            className={`px-6 py-4 rounded-md border-2 border-black ${bgClass} active:translate-y-1 active:shadow-none`}
            style={[{
                shadowColor: '#000',
                shadowOffset: { width: 4, height: 6 },
                shadowOpacity: 1,
                shadowRadius: 0,
                elevation: 6
            }, style]}
            {...props}
        >
            <Text className={`text-center font-bold text-lg uppercase ${textClass}`}>
                {title}
            </Text>
        </TouchableOpacity>
    );
};
