import { Stack } from "expo-router";
import * as SplashScreen from "expo-splash-screen";
import { useEffect, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import { StatusBar } from "expo-status-bar";
import Animated, { FadeIn, FadeOut } from "react-native-reanimated";
import { AudioSourceProvider } from "../context/AudioSourceContext";
import { BluetoothProvider } from "../context/BluetoothContext";
import { DownloadProvider } from "../context/DownloadContext";
import { ThemeProvider } from "../context/ThemeContext";

// Keep the splash screen visible while we fetch resources
SplashScreen.preventAutoHideAsync();

export default function Layout() {
  const [appReady, setAppReady] = useState(false);
  const [splashVisible, setSplashVisible] = useState(true);

  useEffect(() => {
    async function prepare() {
      try {
        // Pre-load any required resources here if needed
        await new Promise((resolve) => setTimeout(resolve, 5000)); // Show credits for 5s
      } catch (e) {
        console.warn(e);
      } finally {
        setAppReady(true);
        await SplashScreen.hideAsync();
        // Delay hiding the custom overlay slightly for a smooth transition
        setTimeout(() => setSplashVisible(false), 1000);
      }
    }

    prepare();
  }, []);

  return (
    <View style={{ flex: 1 }}>
      <StatusBar style="auto" translucent={true} />
      <ThemeProvider>
      <DownloadProvider>
        <BluetoothProvider>
        <AudioSourceProvider>
          <Stack
            screenOptions={{
              headerShown: false,
              animation: "fade",
            }}
          />
        </AudioSourceProvider>
        </BluetoothProvider>
      </DownloadProvider>
      </ThemeProvider>

      {splashVisible && (
        <Animated.View
          entering={FadeIn}
          exiting={FadeOut.duration(400)}
          style={styles.splashOverlay}
        >
          <View style={styles.centerContent}>
            <Text style={styles.brandFirst}>DEAF MUTE</Text>
            <Text style={styles.brandSecond}>ASSISTANCE DEVICE</Text>
          </View>
          <View style={styles.bottomContent}>
            <View style={styles.divider} />
            <Text style={styles.credit}>Created by</Text>
            <Text style={styles.creditStrong}>Deaf Mute Assistance Device Team</Text>
            <View style={styles.supervisorBlock}>
              <Text style={styles.supervisorLabel}>Supervised by</Text>
              <Text style={styles.supervisorName}>Prof. Sabah Saad</Text>
              <Text style={styles.supervisorName}>Prof. Essam Aloleimi</Text>
            </View>
          </View>
        </Animated.View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  splashOverlay: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: "#1A1A1A",
    zIndex: 9999,
    justifyContent: "center",
    alignItems: "center",
  },
  centerContent: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
    paddingHorizontal: 40,
  },
  bottomContent: {
    alignItems: "center",
    paddingHorizontal: 40,
    paddingBottom: 80,
  },
  brandFirst: {
    fontSize: 34,
    fontWeight: "900",
    color: "#FFFFFF",
    letterSpacing: 6,
    textAlign: "center",
  },
  brandSecond: {
    fontSize: 28,
    fontWeight: "700",
    color: "#007AFF",
    letterSpacing: 4,
    textAlign: "center",
    marginTop: 6,
  },
  divider: {
    width: 50,
    height: 2,
    backgroundColor: "#007AFF",
    marginBottom: 24,
  },
  credit: {
    fontSize: 15,
    fontWeight: "500",
    color: "#9E9E9E",
    textAlign: "center",
    marginBottom: 4,
  },
  creditStrong: {
    fontSize: 16,
    fontWeight: "700",
    color: "#E5E5E5",
    textAlign: "center",
    marginBottom: 24,
  },
  supervisorBlock: {
    alignItems: "center",
    gap: 6,
  },
  supervisorLabel: {
    fontSize: 14,
    fontWeight: "500",
    color: "#9E9E9E",
    textAlign: "center",
    marginBottom: 2,
  },
  supervisorName: {
    fontSize: 15,
    fontWeight: "700",
    color: "#E5E5E5",
    textAlign: "center",
  },
});
