import React, { useState } from "react";
import { StyleSheet, View, Text, Pressable } from "react-native";
import { Link } from "expo-router";
import { LinearGradient } from 'expo-linear-gradient';
import { BlurView } from 'expo-blur';
import Slider from '@react-native-community/slider';
import Svg, { Path } from "react-native-svg";

// --- Types ---
interface IconProps {
  width: number;
  height: number;
  color: string;
}

type Mode = 'brightness' | 'font';

export default function HomeConnected() {
  // --- STATE ---
  const [activeMode, setActiveMode] = useState<Mode>('brightness');
  
  // Separate state values for each setting
  const [brightness, setBrightness] = useState(60);
  const [fontSize, setFontSize] = useState(24);

  // Helper to determine active colors
  const activeColor = "#2E66F5";
  const inactiveColor = "#9D9D9D";

  // Helpers for logic based on mode
  const isBrightness = activeMode === 'brightness';
  const currentValue = isBrightness ? brightness : fontSize;
  
  // Slider Limits
  const minVal = isBrightness ? 0 : 12; // Font size min 12
  const maxVal = isBrightness ? 100 : 40; // Font size max 40

  // Handler for slider change
  const handleSliderChange = (val: number) => {
    if (isBrightness) {
      setBrightness(val);
    } else {
      setFontSize(val);
    }
  };

  return (
    <LinearGradient 
      colors={['#C7BEF4', '#EBF4BE']} 
      start={{ x: 0, y: 0 }}
      end={{ x: 1, y: 1 }}
      style={styles.container}
    >
      {/* --- 1. User Guide (Fixed Height) --- */}
      <View style={[styles.glassContainer, { height: 300 }]}>
        <BlurView intensity={50} tint="light" style={styles.blurContent}>
          <UserGuideIcon width={48} height={48} color="#424242" />
          <Text style={styles.userGuideText}>User Guide</Text>
        </BlurView>
      </View>

      {/* --- 2. Controls Row --- */}
      <View style={styles.controlsRow}>
        
        {/* === Brightness Button === */}
        <Pressable 
          style={styles.controlButtonWrapper} 
          onPress={() => setActiveMode('brightness')}
        >
          <View style={[
            styles.glassContainerIcon, 
            isBrightness && styles.activeControl // Apply active style if selected
          ]}>
            <BlurView intensity={40} tint="light" style={styles.controlContent}>
               <BrightnessIcon 
                 width={60} 
                 height={60} 
                 color={isBrightness ? activeColor : inactiveColor} 
               />
               <Text style={[
                 styles.controlText, 
                 { color: isBrightness ? activeColor : inactiveColor }
               ]}>
                 Brightness
               </Text>
            </BlurView>
          </View>
        </Pressable>

        {/* === Font Size Button === */}
        <Pressable 
          style={styles.controlButtonWrapper}
          onPress={() => setActiveMode('font')}
        >
          <View style={[
            styles.glassContainerIcon,
            !isBrightness && styles.activeControl // Apply active style if selected
          ]}>
            <BlurView intensity={40} tint="light" style={styles.controlContent}>
               <FontIcon 
                 width={50} 
                 height={50} 
                 color={!isBrightness ? activeColor : inactiveColor} 
               />
               <Text style={[
                 styles.controlText, 
                 { color: !isBrightness ? activeColor : inactiveColor }
               ]}>
                 Font Size
               </Text>
            </BlurView>
          </View>
        </Pressable>
      </View>

      {/* --- 3. Slider Section --- */}
      <View style={[styles.glassContainer, { height: 100 }]}>
         <BlurView intensity={50} tint="light" style={styles.sliderContent}>
            
            {/* Left Icon & Value Badge */}
            <View style={styles.sliderLeftInfo}>
              {/* Dynamically show the icon for the active mode */}
              {isBrightness ? (
                <BrightnessIcon width={24} height={24} color="#424242" />
              ) : (
                <FontIcon width={24} height={24} color="#424242" />
              )}
              
              <View style={styles.valueBadge}>
                <Text style={styles.valueText}>{Math.round(currentValue)}</Text>
              </View>
            </View>

            {/* The Slider */}
            <Slider
              style={styles.slider}
              minimumValue={minVal}
              maximumValue={maxVal}
              value={currentValue}
              onValueChange={handleSliderChange}
              minimumTrackTintColor={activeColor}
              maximumTrackTintColor="rgba(0,0,0,0.1)"
              thumbTintColor="#FFFFFF"
            />
         </BlurView>
      </View>

      {/* --- 4. Show Transcript Button --- */}
      <View style={styles.fillSpace}>
        <Link href="/transcription" asChild>
          <Pressable style={styles.glassContainerSmall}>
            <BlurView intensity={40} tint="light" style={styles.blurContent}>
              <Text style={styles.showTranscriptText}>Show Transcript</Text>
            </BlurView>
          </Pressable>
        </Link>
      </View>

    </LinearGradient>
  );
}

// --- ICONS ---

function UserGuideIcon({ width, height, color }: IconProps) {
  return (
    <Svg width={width} height={height} viewBox="0 0 36 36" fill="none">
      <Path d="M4 36C2.9 36 1.95867 35.6087 1.176 34.826C0.393333 34.0433 0.00133333 33.1013 0 32V4C0 2.9 0.392 1.95867 1.176 1.176C1.96 0.393333 2.90133 0.00133333 4 0H32C33.1 0 34.042 0.392 34.826 1.176C35.61 1.96 36.0013 2.90133 36 4V32C36 33.1 35.6087 34.042 34.826 34.826C34.0433 35.61 33.1013 36.0013 32 36H4ZM4 4V32H32V4H28V18L23 15L18 18V4H4Z" fill={color} />
    </Svg>
  );
}

function BrightnessIcon({ width, height, color }: IconProps) {
  return (
    <Svg width={width} height={height} viewBox="0 0 72 72" fill="none">
       <Path d="M54 36C54 40.7739 52.1036 45.3523 48.7279 48.7279C45.3523 52.1036 40.7739 54 36 54C31.2261 54 26.6477 52.1036 23.2721 48.7279C19.8964 45.3523 18 40.7739 18 36C18 31.2261 19.8964 26.6477 23.2721 23.2721C26.6477 19.8964 31.2261 18 36 18C40.7739 18 45.3523 19.8964 48.7279 23.2721C52.1036 26.6477 54 31.2261 54 36Z" fill={color}/>
       <Path fillRule="evenodd" clipRule="evenodd" d="M36 3.75C36.5967 3.75 37.169 3.98705 37.591 4.40901C38.0129 4.83097 38.25 5.40326 38.25 6V9C38.25 9.59674 38.0129 10.169 37.591 10.591C37.169 11.0129 36.5967 11.25 36 11.25C35.4033 11.25 34.831 11.0129 34.409 10.591C33.9871 10.169 33.75 9.59674 33.75 6V9C33.75 5.40326 33.9871 4.83097 34.409 4.40901C34.831 3.98705 35.4033 3.75 36 3.75ZM3.75 36C3.75 35.4033 3.98705 34.831 4.40901 34.409C4.83097 33.9871 5.40326 33.75 6 33.75H9C9.59674 33.75 10.169 33.9871 10.591 34.409C11.0129 34.831 11.25 35.4033 11.25 36C11.25 36.5967 11.0129 37.169 10.591 37.591C10.169 38.0129 9.59674 38.25 9 38.25H6C5.40326 38.25 4.83097 38.0129 4.40901 37.591C3.98705 37.169 3.75 36.5967 3.75 36ZM60.75 36C60.75 35.4033 60.9871 34.831 61.409 34.409C61.831 33.9871 62.4033 33.75 63 33.75H66C66.5967 33.75 67.169 33.9871 67.591 34.409C68.0129 34.831 68.25 35.4033 68.25 36C68.25 36.5967 68.0129 37.169 67.591 37.591C67.169 38.0129 66.5967 38.25 66 38.25H63C62.4033 38.25 61.831 38.0129 61.409 37.591C60.9871 37.169 60.75 36.5967 60.75 36ZM36 60.75C36.5967 60.75 37.169 60.9871 37.591 61.409C38.0129 61.831 38.25 62.4033 38.25 63V66C38.25 66.5967 38.0129 67.169 37.591 67.591C37.169 68.0129 36.5967 68.25 36 68.25C35.4033 68.25 34.831 68.0129 34.409 67.591C33.9871 67.169 33.75 66.5967 33.75 66V63C33.75 62.4033 33.9871 61.831 34.409 61.409C34.831 60.9871 35.4033 60.75 36 60.75Z" fill={color}/>
       <Path opacity="0.5" d="M13.194 13.194C13.4029 12.9849 13.651 12.8191 13.9241 12.7059C14.1972 12.5927 14.4899 12.5345 14.7855 12.5345C15.0811 12.5345 15.3738 12.5927 15.6468 12.7059C15.9199 12.8191 16.168 12.9849 16.377 13.194L17.556 14.373C17.9534 14.7995 18.1698 15.3637 18.1595 15.9466C18.1492 16.5295 17.9131 17.0856 17.5008 17.4979C17.0886 17.9101 16.5324 18.1462 15.9495 18.1565C15.3666 18.1668 14.8025 17.9504 14.376 17.553L13.194 16.377C12.7726 15.9551 12.5359 15.3833 12.5359 14.787C12.5359 14.1908 12.7726 13.6189 13.194 13.197M58.8 13.197C59.2213 13.6189 59.458 14.1908 59.458 14.787C59.458 15.3833 59.2213 15.9551 58.8 16.377L57.624 17.556C57.1974 17.9534 56.6333 18.1698 56.0504 18.1595C55.4675 18.1492 54.9113 17.9131 54.4991 17.5009C54.0869 17.0886 53.8507 16.5325 53.8404 15.9496C53.8301 15.3667 54.0465 14.8025 54.444 14.376L55.62 13.197C56.0418 12.7757 56.6137 12.539 57.21 12.539C57.8062 12.539 58.3781 12.7757 58.8 13.197ZM54.441 54.441C54.6499 54.2319 54.898 54.0661 55.1711 53.9529C55.4442 53.8397 55.7369 53.7815 56.0325 53.7815C56.3281 53.7815 56.6208 53.8397 56.8938 53.9529C57.1669 54.0661 57.415 54.2319 57.624 54.441L58.803 55.62C59.2004 56.0465 59.4168 56.6107 59.4065 57.1936C59.3962 57.7765 59.1601 58.3326 58.7478 58.7449C58.3356 59.1571 57.7794 59.3932 57.1965 59.4035C56.6136 59.4138 56.0495 59.1974 55.623 58.8L54.441 57.624C54.0196 57.2021 53.7829 56.6303 53.7829 56.034C53.7829 55.4378 54.0196 54.8659 54.441 54.444M17.556 54.444C17.9773 54.8659 18.214 55.4378 18.214 56.034C18.214 56.6303 17.9773 57.2021 17.556 57.624L16.377 58.803C16.171 59.0241 15.9226 59.2014 15.6466 59.3243C15.3706 59.4473 15.0726 59.5135 14.7705 59.5188C14.4684 59.5241 14.1683 59.4685 13.8882 59.3554C13.608 59.2422 13.3535 59.0738 13.1398 58.8601C12.9262 58.6465 12.7578 58.392 12.6446 58.1118C12.5314 57.8315 12.4759 57.5315 12.4812 57.2294C12.4865 56.9273 12.5526 56.6294 12.6756 56.3534C12.7986 56.0774 12.9759 55.829 13.197 55.623L14.373 54.444C14.7948 54.0227 15.3667 53.786 15.963 53.786C16.5592 53.786 17.1311 54.0227 17.553 54.444" fill={color}/>
    </Svg>
  );
}

function FontIcon({ width, height, color }: IconProps) {
  return (
    <Svg width={width} height={height} viewBox="0 0 60 60" fill="none">
      <Path d="M52.5 3H7.5C5.01472 3 3 5.01472 3 7.5V52.5C3 54.9853 5.01472 57 7.5 57H52.5C54.9853 57 57 54.9853 57 52.5V7.5C57 5.01472 54.9853 3 52.5 3Z" stroke={color} strokeWidth="6" strokeLinejoin="round"/>
      <Path d="M18 22.5V18H42V22.5M27 45H33M30 21V45" stroke={color} strokeWidth="6" strokeLinecap="round" strokeLinejoin="round"/>
    </Svg>
  );
}

// --- STYLES ---

const styles = StyleSheet.create({
  container: {
    flex: 1,
    paddingHorizontal: 20,
    paddingTop: 40,
    gap: 20,
  },
  
  // Reusable Glass Style
  glassContainer: {
    width: "100%",
    borderRadius: 20,
    overflow: 'hidden',
    borderWidth: 1.5,
    borderColor: "rgba(255, 255, 255, 0.5)",
    backgroundColor: "rgba(255, 255, 255, 0.1)",
  },
  glassContainerSmall: {
    width: "100%",
    height: 100,   
    borderRadius: 20,
    overflow: 'hidden',
    borderWidth: 1.5,
    borderColor: "rgba(255, 255, 255, 0.5)",
    backgroundColor: "rgba(255, 255, 255, 0.1)",
  },
  glassContainerIcon: {
    width: "100%",
    height: 140,   
    borderRadius: 20,
    overflow: 'hidden',
    borderWidth: 1.5,
    borderColor: "rgba(255, 255, 255, 0.5)", // Default border
    backgroundColor: "rgba(255, 255, 255, 0.1)", // Default background
  },
  fillSpace: {
    flex: 1,
    width: "100%",
  },
  blurContent: {
    flex: 1, 
    justifyContent: "center",
    alignItems: "center",
    flexDirection: "row",
    gap: 10,
    backgroundColor: "transparent", 
  },
  userGuideText: {
    fontSize: 32,
    fontWeight: "bold",
    color: "#424242",
  },
  controlsRow: {
    flexDirection: "row",
    width: "100%",
    gap: 15,
    height: 140,
  },
  controlButtonWrapper: {
    flex: 1,
  },
  controlContent: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
    gap: 12,
    backgroundColor: "transparent",
  },
  // Active State Style
  activeControl: {
    backgroundColor: "rgba(255, 255, 255, 0.35)", // Slightly more opaque
    borderColor: "#2E66F5", // Blue Border
    borderWidth: 2.5,
  },
  controlText: {
    fontSize: 16,
    fontWeight: "bold",
  },
  sliderContent: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    paddingHorizontal: 20,
    gap: 15,
    backgroundColor: "transparent",
  },
  sliderLeftInfo: {
    alignItems: 'center',
    gap: 5,
  },
  valueBadge: {
    backgroundColor: "rgba(255,255,255,0.5)",
    paddingHorizontal: 6,
    paddingVertical: 2,
    borderRadius: 6,
  },
  valueText: {
    fontSize: 12,
    fontWeight: 'bold',
    color: "#424242"
  },
  slider: {
    flex: 1,
    height: 40,
  },
  showTranscriptText: {
    fontSize: 28,
    fontWeight: "bold",
    color: "#424242",
  },
});