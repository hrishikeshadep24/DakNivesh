import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.daknivesh.app',
  appName: 'DakNivesh',
  webDir: 'dist',
  server: {
    androidScheme: 'https',
    cleartext: true, // Allows dev/local emulator gateway http://10.0.2.2:8000 when needed
  },
  android: {
    allowMixedContent: true,
  },
};

export default config;
