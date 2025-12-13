import { StyleSheet, View, Text, Pressable } from "react-native";
import { Link } from "expo-router";
import { LinearGradient } from 'expo-linear-gradient';
import { BlurView } from 'expo-blur';
import Svg, { Path } from "react-native-svg";

export default function Index() {
  return (
    <LinearGradient 
      colors={['#C7BEF4', '#EBF4BE']} 
      start={{ x: 0, y: 0 }}
      end={{ x: 1, y: 1 }}
      style={styles.container}
    >
      {/* --- User Guide Box (Fixed Height) --- */}
      <View style={[styles.glassContainer]}>
        <BlurView intensity={50} tint="light" style={styles.blurContent}>
          <UserGuideIcon width={48} height={48} color="#424242" />
          <Text style={styles.userGuideText}>User Guide</Text>
        </BlurView>
      </View>
      
      {/* --- Connect Button Wrapper (Forces Layout to Fill Space) --- */}
      <View style={styles.fillSpace}>
        <Link href="/home_connected" asChild>
          <Pressable style={styles.connectglassContainer}>
             <BlurView intensity={40} tint="light" style={styles.blurContent}>
                <Text style={styles.connectButtonText}>Connect</Text>
             </BlurView>
          </Pressable>
        </Link>
      </View>

    </LinearGradient>
  );
}

// SVG Component
function UserGuideIcon({ width = 36, height = 36, color = "#424242" }) {
  return (
    <Svg width={width} height={height} viewBox="0 0 36 36" fill="none">
      <Path d="M4 36C2.9 36 1.95867 35.6087 1.176 34.826C0.393333 34.0433 0.00133333 33.1013 0 32V4C0 2.9 0.392 1.95867 1.176 1.176C1.96 0.393333 2.90133 0.00133333 4 0H32C33.1 0 34.042 0.392 34.826 1.176C35.61 1.96 36.0013 2.90133 36 4V32C36 33.1 35.6087 34.042 34.826 34.826C34.0433 35.61 33.1013 36.0013 32 36H4ZM4 4V32H32V4H28V18L23 15L18 18V4H4Z" fill={color} />
    </Svg>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    paddingHorizontal: 20,
    paddingVertical: 40,
    gap: 20,
    // alignItems: 'center' removed here to let children stretch naturally
  },
  fillSpace: {
    flex: 0,  
    height: 100,       // This forces the wrapper to take all remaining height
    width: "100%",    // This ensures it spans the full width
  },
  glassContainer: {
        // Ensures the container fills its parent (the wrapper)
    width: "100%",
    height: 300,   
    borderRadius: 20,
    overflow: 'hidden',
    borderWidth: 1.5,
    borderColor: "rgba(255, 255, 255, 0.5)",
    backgroundColor: "rgba(255, 255, 255, 0.1)",
  },
  connectglassContainer: {
    
    width: "100%",
    height: 100,   
    borderRadius: 20,
    overflow: 'hidden',
    borderWidth: 1.5,
    borderColor: "rgba(255, 255, 255, 0.5)",
    backgroundColor: "rgba(255, 255, 255, 0.1)",
  },
  blurContent: {
    flex: 1, 
    justifyContent: "center",
    alignItems: "center",
    flexDirection: "row",
    gap: 10,
    padding: 20,
  },
  userGuideText: {
    fontSize: 32,
    fontWeight: "bold",
    color: "#424242",
  },
  connectButtonText: {
    fontSize: 32,
    fontWeight: "bold",
    color: "#424242",
  },
});