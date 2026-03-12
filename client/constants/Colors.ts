/**
 * NEOBRUTALISM COLOR PALETTE
 * Primary: Electric Blue #2E5BFF
 * Background: Dark #121212 / White #FFFFFF
 * Accent: Black #000000
 */

const electricBlue = '#2E5BFF';
const darkBg = '#121212';
const white = '#FFFFFF';
const black = '#000000';

export default {
  light: {
    text: black,
    background: white,
    tint: electricBlue,
    tabIconDefault: '#999',
    tabIconSelected: electricBlue,
    border: black,
    card: '#f5f5f5',
  },
  dark: {
    text: white,
    background: darkBg,
    tint: electricBlue,
    tabIconDefault: '#666',
    tabIconSelected: electricBlue,
    border: black,
    card: '#1a1a1a',
  },
  neobrutalism: {
    electricBlue,
    black,
    white,
    darkBg,
    shadow: '#000',
  }
};
