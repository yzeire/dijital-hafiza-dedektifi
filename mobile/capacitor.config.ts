import type { CapacitorConfig } from "@capacitor/cli";

const config: CapacitorConfig = {
  appId: "com.dijitalhafiza.dedektifi",
  appName: "Dijital Hafıza Dedektifi",
  webDir: "dist",
  server: {
    androidScheme: "https",
    cleartext: true,
  },
  android: {
    allowMixedContent: true,
    backgroundColor: "#120C0D",
  },
};

export default config;
