import React from "react";
import { StyleSheet, View, Text, Pressable, ScrollView } from "react-native";
import { Link } from "expo-router";
import { LinearGradient } from 'expo-linear-gradient';
import { BlurView } from 'expo-blur';
import Svg, { Path, Rect } from "react-native-svg";

// --- ICONS ---

function MicIcon({ width = 12, height = 16, color = "#424242" }) {
  return (
    <Svg width={width} height={height} viewBox="0 0 16 22" fill="none">
      <Path d="M8 18V21M8 18C9.85652 18 11.637 17.2625 12.9497 15.9497C14.2625 14.637 15 12.8565 15 11V9M8 18C6.14348 18 4.36301 17.2625 3.05025 15.9497C1.7375 14.637 1 12.8565 1 11V9" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
      <Path d="M11 4C11 2.34315 9.65685 1 8 1C6.34315 1 5 2.34315 5 4V11C5 12.6569 6.34315 14 8 14C9.65685 14 11 12.6569 11 11V4Z" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    </Svg>
  );
}

function WaveformIcon({ color = "#2E66F5" }) {
  return (
    <Svg width="100%" height="100%" viewBox="0 0 110 34" fill="none">
      <Rect x="6.33752" y="9.98969" width="2.26337" height="13.5154" rx="1.13169" fill={color}/>
      <Rect x="3.16882" y="12.3402" width="2.26337" height="8.81442" rx="1.13169" fill={color}/>
      <Rect y="14.6907" width="2.26337" height="4.1134" rx="1.13169" fill={color}/>
      <Rect x="44.3622" y="4.1134" width="2.26337" height="25.268" rx="1.13169" fill={color}/>
      <Rect x="25.3497" y="12.0464" width="2.26337" height="9.40205" rx="1.13169" fill={color}/>
      <Rect x="63.3745" y="9.98969" width="2.26337" height="13.2216" rx="1.13169" fill={color}/>
      <Rect x="91.8931" y="13.2216" width="2.26337" height="6.75772" rx="1.13169" fill={color}/>
      <Rect x="9.50623" y="10.5773" width="2.26337" height="12.0464" rx="1.13169" fill={color}/>
      <Rect x="47.5309" y="5.58252" width="2.26337" height="22.0361" rx="1.13169" fill={color}/>
      <Rect x="28.5186" y="10.5773" width="2.26337" height="12.0464" rx="1.13169" fill={color}/>
      <Rect x="66.5433" y="12.0464" width="2.26337" height="9.40205" rx="1.13169" fill={color}/>
      <Rect x="95.0619" y="8.52063" width="2.26337" height="16.1598" rx="1.13169" fill={color}/>
      <Rect x="12.6749" y="8.22681" width="2.26337" height="16.7474" rx="1.13169" fill={color}/>
      <Rect x="50.6996" y="4.1134" width="2.26337" height="25.268" rx="1.13169" fill={color}/>
      <Rect x="31.6873" y="13.5155" width="2.26337" height="6.46391" rx="1.13169" fill={color}/>
      <Rect x="69.7119" y="14.6907" width="2.26337" height="3.81958" rx="1.13169" fill={color}/>
      <Rect x="98.2305" y="9.4021" width="2.26337" height="14.3969" rx="1.13169" fill={color}/>
      <Rect x="15.8438" y="4.40723" width="2.26337" height="24.6804" rx="1.13169" fill={color}/>
      <Rect x="53.8684" y="6.75775" width="2.26337" height="19.9794" rx="1.13169" fill={color}/>
      <Rect x="82.387" y="7.05157" width="2.26337" height="19.3917" rx="1.13169" fill={color}/>
      <Rect x="34.8561" width="2.26337" height="33.201" rx="1.13169" fill={color}/>
      <Rect x="72.8807" y="12.634" width="2.26337" height="8.2268" rx="1.13169" fill={color}/>
      <Rect x="101.399" y="13.2216" width="2.26337" height="6.75772" rx="1.13169" fill={color}/>
      <Rect x="19.0123" y="8.52063" width="2.26337" height="16.4536" rx="1.13169" fill={color}/>
      <Rect x="57.037" y="10.8712" width="2.26337" height="11.4587" rx="1.13169" fill={color}/>
      <Rect x="85.5555" y="7.05157" width="2.26337" height="19.3917" rx="1.13169" fill={color}/>
      <Rect x="38.0247" y="4.99487" width="2.26337" height="23.5051" rx="1.13169" fill={color}/>
      <Rect x="76.0496" y="4.99487" width="2.26337" height="23.5051" rx="1.13169" fill={color}/>
      <Rect x="104.568" y="11.165" width="2.26337" height="11.1649" rx="1.13169" fill={color}/>
      <Rect x="22.1812" y="12.634" width="2.26337" height="7.93298" rx="1.13169" fill={color}/>
      <Rect x="60.2058" y="6.46393" width="2.26337" height="20.2732" rx="1.13169" fill={color}/>
      <Rect x="88.7242" y="4.1134" width="2.26337" height="24.9742" rx="1.13169" fill={color}/>
      <Rect x="41.1935" y="6.46393" width="2.26337" height="20.2732" rx="1.13169" fill={color}/>
      <Rect x="79.2181" y="10.5773" width="2.26337" height="12.0464" rx="1.13169" fill={color}/>
      <Rect x="107.737" y="14.6907" width="2.26337" height="4.1134" rx="1.13169" fill={color}/>
    </Svg>
  );
}

function StopIcon({ width = 24, height = 24, color = "#FF4B4B" }) {
  return (
    <Svg width={width} height={height} viewBox="0 0 24 24" fill="none">
      <Rect x="4" y="4" width="16" height="16" rx="4" fill={color} />
    </Svg>
  );
}

function KeyboardIcon({ width = 24, height = 24, color = "#424242" }) {
  return (
    <Svg width={width} height={height} viewBox="0 0 24 24" fill="none">
      <Rect x="2" y="5" width="20" height="14" rx="2" stroke={color} strokeWidth="2"/>
      <Path d="M6 9H8M11 9H13M16 9H18M6 13H8M11 13H13M16 13H18M7 16H17" stroke={color} strokeWidth="2" strokeLinecap="round"/>
    </Svg>
  );
}

// --- MAIN COMPONENT ---

export default function Transcription() {
  return (
    <LinearGradient 
      colors={['#C7BEF4', '#EBF4BE']} 
      start={{ x: 0, y: 0 }}
      end={{ x: 1, y: 1 }}
      style={styles.container}
    >
      
      {/* --- THE BIG FRAME --- */}
      {/* This mimics your "721px height, shadow inset" frame */}
      <View style={styles.bigFrame}>
        <ScrollView 
          style={styles.scrollView} 
          contentContainerStyle={styles.scrollContent}
          showsVerticalScrollIndicator={false}
        >
          {/* Chat Bubble 1 */}
          <View style={styles.messageBubbleFull}>
            <Text style={styles.messageText}>hello my name is Ahmed</Text>
            <View style={styles.micContainer}>
              <MicIcon width={12} height={16} color="#424242" />
            </View>
          </View>

          {/* Chat Bubble 2 */}
          <View style={styles.messageBubbleFull}>
            <Text style={styles.messageText}>
              Lorem ipsum dolor sit amet consectetur. Consequat varius vel laoreet phasellus sit congue et aliquam in. Vitae lorem quam augue arcu augue sit.
            </Text>
            <View style={styles.micContainer}>
              <MicIcon width={12} height={16} color="#424242" />
            </View>
          </View>

          {/* Chat Bubble 3 */}
          <View style={styles.messageBubbleFull}>
            <Text style={styles.messageText}>
              Lorem ipsum dolor sit amet consectetur. Consequat varius vel laoreet phasellus sit congue et aliquam in.
            </Text>
            <View style={styles.micContainer}>
              <MicIcon width={12} height={16} color="#424242" />
            </View>
          </View>

          {/* Chat Bubble 4 */}
          <View style={styles.messageBubbleFull}>
            <Text style={styles.messageText}>
              Lorem ipsum dolor sit amet consectetur. Consequat varius vel laoreet phasellus sit congue et aliquam in. Vitae lorem quam augue arcu augue sit. 
            </Text>
            <View style={styles.micContainer}>
              <MicIcon width={12} height={16} color="#424242" />
            </View>
          </View>
        </ScrollView>
      </View>

      {/* --- Footer Controls --- */}
      <View style={styles.footerGlass}>
        <BlurView intensity={50} tint="light" style={styles.footerContent}>
          
          {/* Keyboard Button */}
          <Pressable style={styles.iconButton}>
             <KeyboardIcon width={28} height={28} color="#424242" />
          </Pressable>

          {/* Waveform Visualization (Now in Glass Container) */}
          <View style={styles.glassContainerWave}>
             <WaveformIcon color="#2E66F5" />
          </View>

          {/* Stop Button */}
          <Link href="/home_connected" asChild>
            <Pressable style={styles.iconButton}>
              <StopIcon width={32} height={32} color="#424242" />
            </Pressable>
          </Link>

        </BlurView>
      </View>

    </LinearGradient>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    paddingHorizontal: 20,
    paddingTop: 40, // Top spacing
    paddingBottom: 20, // Bottom spacing
    gap: 20,
    alignItems: 'center',
  },
  
  // --- The Big Frame ---
  bigFrame: {
    flex: 1, // Mimics "height: 721px" but responsive
    width: "100%", // "align-self: stretch"
    paddingVertical: 15, // Leave room for footer
    borderRadius: 20,
    gap: 10,
    
    // Glassmorphism (Mimicking box-shadow inset)
    borderWidth: 1.5,
    borderColor: "rgba(255, 255, 255, 0.5)",
    backgroundColor: "rgba(255, 255, 255, 0.3)", // Slight fill
    overflow: 'hidden',
  },

  scrollView: {
    width: "100%",
  },
  scrollContent: {
    // "padding: 20px 0" from CSS means vertical padding 20, horz 0.
    // We applied paddingVertical to the frame, but scroll content needs gap.
    gap: 10,
  },
  
  // --- Chat Bubbles (Full Width) ---
  messageBubbleFull: {
    width: "100%", // "width should fill this box"
    backgroundColor: "rgba(255, 255, 255, 0.4)",
    padding: 15,
    paddingBottom: 25, // Extra bottom padding for Mic icon
    
    // Borders & Radius
    borderRadius: 10,
    borderLeftWidth: 2,
    borderRightWidth: 2,
    borderLeftColor: '#2E66F5',
    borderRightColor: '#2E66F5',
    
    position: 'relative', // For absolute positioning of Mic
  },
  
  messageText: {
    fontSize: 15,
    fontWeight: "500",
    color: "#424242",
    lineHeight: 22,
  },

  micContainer: {
    position: 'absolute',
    bottom: 8,
    right: 10,
  },

  // --- Footer ---
  footerGlass: {
    width: "100%",
    height: 80,
    borderRadius: 20,
    overflow: 'hidden',
    borderWidth: 1.5,
    borderColor: "rgba(255, 255, 255, 0.5)",
    backgroundColor: "rgba(255, 255, 255, 0.2)",
  },
  footerContent: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 20,
    gap: 10,
  },
  
  // Glassy Enclosure for Buttons
  iconButton: {
    width: 50,
    height: 50,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: "rgba(255,255,255,0.2)",
    borderRadius: 12,
    borderWidth: 1,
    borderColor: "rgba(255,255,255,0.9)",
  },

  // Glassy Enclosure for Waveform (New)
  glassContainerWave: {
    flex: 1,
    height: 50,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: "rgba(255,255,255,0.2)",
    borderRadius: 12,
    borderWidth: 1,
    borderColor: "rgba(255,255,255,0.9)",
    paddingHorizontal: 10,
    paddingVertical: 8,
  }
});