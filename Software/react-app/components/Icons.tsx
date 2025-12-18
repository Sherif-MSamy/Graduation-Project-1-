import React from 'react';
import Svg, { Path, Rect } from "react-native-svg";

interface IconProps {
  width?: number;
  height?: number;
  color?: string;
}

export function MicIcon({ width = 12, height = 16, color = "#424242" }: IconProps) {
  return (
    <Svg width={width} height={height} viewBox="0 0 16 22" fill="none">
      <Path d="M8 18V21M8 18C9.85652 18 11.637 17.2625 12.9497 15.9497C14.2625 14.637 15 12.8565 15 11V9M8 18C6.14348 18 4.36301 17.2625 3.05025 15.9497C1.7375 14.637 1 12.8565 1 11V9" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
      <Path d="M11 4C11 2.34315 9.65685 1 8 1C6.34315 1 5 2.34315 5 4V11C5 12.6569 6.34315 14 8 14C9.65685 14 11 12.6569 11 11V4Z" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    </Svg>
  );
}

export function WaveformIcon({ color = "#2E66F5" }: { color?: string }) {
  return (
    <Svg width="100%" height="100%" viewBox="0 0 110 34" fill="none">
      <Rect x="6" y="10" width="2" height="14" rx="1" fill={color}/><Rect x="15" y="4" width="2" height="24" rx="1" fill={color}/><Rect x="25" y="12" width="2" height="10" rx="1" fill={color}/><Rect x="35" y="0" width="2" height="34" rx="1" fill={color}/><Rect x="45" y="6" width="2" height="22" rx="1" fill={color}/><Rect x="55" y="11" width="2" height="12" rx="1" fill={color}/><Rect x="65" y="5" width="2" height="24" rx="1" fill={color}/><Rect x="75" y="12" width="2" height="10" rx="1" fill={color}/><Rect x="85" y="8" width="2" height="18" rx="1" fill={color}/><Rect x="95" y="13" width="2" height="8" rx="1" fill={color}/>
    </Svg>
  );
}

export function StopIcon({ width = 24, height = 24, color = "#FF4B4B" }: IconProps) {
  return (
    <Svg width={width} height={height} viewBox="0 0 24 24" fill="none">
      <Rect x="4" y="4" width="16" height="16" rx="4" fill={color} />
    </Svg>
  );
}

export function MicStartIcon({ width = 24, height = 24, color = "#2E66F5" }: IconProps) {
  return (
    <Svg width={width} height={height} viewBox="0 0 24 24" fill="none">
      <Path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" fill={color} />
      <Path d="M19 10v2a7 7 0 0 1-14 0v-2" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      <Path d="M12 19v4M8 23h8" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </Svg>
  );
}

export function KeyboardIcon({ width = 24, height = 24, color = "#424242" }: IconProps) {
  return (
    <Svg width={width} height={height} viewBox="0 0 24 24" fill="none">
      <Rect x="2" y="5" width="20" height="14" rx="2" stroke={color} strokeWidth="2"/>
      <Path d="M6 9H8M11 9H13M16 9H18M6 13H8M11 13H13M16 13H18M7 16H17" stroke={color} strokeWidth="2" strokeLinecap="round"/>
    </Svg>
  );
}