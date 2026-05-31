import React, { useState, useEffect, useMemo } from "react";
import { StyleSheet, View, Text, Pressable, ActivityIndicator, Alert, ScrollView, Switch, TextInput } from "react-native";
import { useRouter } from "expo-router";
import AsyncStorage from '@react-native-async-storage/async-storage';
import Slider from '@react-native-community/slider';

import { BackIcon, DownloadIcon, CheckIcon, TrashIcon, PauseIcon, PlayIcon, CloseIcon, BrightnessIcon, FontIcon, QuestionMarkIcon } from '../components/Icons';
import { useDownload } from '../context/DownloadContext';
import { useAudioSource } from '../context/AudioSourceContext';
import { useBluetooth } from "../context/BluetoothContext";
import { useTheme } from '../context/ThemeContext';

// --- DATA STRUCTURES ---

const MODEL_FAMILIES = [
  { id: 'tiny', name: 'Tiny', hasEn: true, baseSize: 75 },
  { id: 'base', name: 'Base', hasEn: true, baseSize: 145 },
  { id: 'small', name: 'Small', hasEn: true, baseSize: 480 },
];

const getEstSize = (familyId: string, quant: string) => {
  const family = MODEL_FAMILIES.find(f => f.id === familyId);
  if (!family) return 0;
  if (quant === 'standard') return family.baseSize;
  if (quant.startsWith('q5')) return Math.round(family.baseSize * 0.38);
  if (quant.startsWith('q8')) return Math.round(family.baseSize * 0.55);
  return family.baseSize;
};

const LANGUAGES = [
  { id: 'en', name: 'English' },
  { id: 'ar', name: 'Arabic' },
];

type Mode = 'brightness' | 'font';

export default function Settings() {
  const router = useRouter();
  const { colors, isDark, setDarkMode } = useTheme();
  const styles = useMemo(() => getStyles(colors), [colors]);
  const {
    sendData,
    isScanning,
    devices,
    connectedDevice,
    error,
    scanDevices,
    connectToDevice,
    disconnect,
  } = useBluetooth();

  const {
    micSource,
    piWsStatus,
    piWsUrl,
    setMicSource,
    setPiWsUrl,
    connectPiWs,
    disconnectPiWs,
  } = useAudioSource();
  const {
    downloadState, downloadModel, pauseDownload, resumeDownload, cancelDownload, downloadedModels, deleteModel: deleteModelFromStore
  } = useDownload();
  
  const [selectedLanguage, setSelectedLanguage] = useState('en');
  const [activeModel, setActiveModel] = useState(''); 
  const [isRemote, setIsRemote] = useState(false);
  
  const [selFamily, setSelFamily] = useState('tiny');
  const [selType, setSelType] = useState<'en' | 'multilingual'>('en');
  const [selQuant, setSelQuant] = useState('standard');

  const [activeMode, setActiveMode] = useState<Mode>('brightness');
  const [brightness, setBrightness] = useState(60);
  const [fontSize, setFontSize] = useState(24);
  const [sensitivity, setSensitivity] = useState(50);

  const isBrightness = activeMode === 'brightness';
  const currentValue = isBrightness ? brightness : fontSize;
  const minVal = isBrightness ? 0 : 12;
  const maxVal = isBrightness ? 100 : 40;

  useEffect(() => {
    loadSettings();
  }, []);

  useEffect(() => {
    const family = MODEL_FAMILIES.find(f => f.id === selFamily);
    if (family && !family.hasEn) setSelType('multilingual');
    setSelQuant('standard');
  }, [selFamily]);

  const loadSettings = async () => {
    try {
      const lang = await AsyncStorage.getItem('language');
      const model = await AsyncStorage.getItem('model');
      const remote = await AsyncStorage.getItem('isRemote');
      const sens = await AsyncStorage.getItem('sensitivity');
      if (lang) setSelectedLanguage(lang);
      if (model) setActiveModel(model);
      if (remote) setIsRemote(remote === 'true');
      if (sens) setSensitivity(Number(sens));
    } catch (e) { }
  };

  const saveLanguage = async (lang: string) => {
    setSelectedLanguage(lang);
    await AsyncStorage.setItem('language', lang);
  };

  const currentCombination = useMemo(() => {
    let id = selFamily;
    if (selType === 'en') id += '.en';
    if (selQuant !== 'standard') id += '-' + selQuant;
    return id;
  }, [selFamily, selType, selQuant]);

  const estSize = useMemo(() => getEstSize(selFamily, selQuant), [selFamily, selQuant]);
  const isCurrentDownloaded = downloadedModels.includes(currentCombination);

  const handleDeleteModel = async (m: string) => {
    Alert.alert("Delete Model", `Delete ${m}?`, [
      { text: "Cancel", style: "cancel" },
      { text: "Delete", style: "destructive", onPress: async () => {
          await deleteModelFromStore(m);
          if (activeModel === m) { setActiveModel(''); await AsyncStorage.removeItem('model'); }
      }}
    ]);
  };

  const handleSliderChange = (val: number) => {
    if (isBrightness) setBrightness(val); else setFontSize(val);
  };

  const handleSlidingComplete = (val: number) => {
    const roundedVal = Math.round(val);
    if (isBrightness) sendData(`cmd:brightness:${roundedVal}`); else sendData(`cmd:font:${roundedVal}`);
  };

  const currentTask = downloadState.modelId === currentCombination ? downloadState : null;

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Pressable onPress={() => router.back()} style={styles.backButton}>
          <BackIcon width={22} height={22} color={colors.text} />
        </Pressable>
        <Text style={styles.headerTitle}>Settings</Text>
        <Pressable onPress={() => router.push('/user_guide' as any)} style={styles.helpButton}>
          <QuestionMarkIcon width={20} height={20} color={colors.text} />
        </Pressable>
      </View>

      <ScrollView style={{ flex: 1 }} contentContainerStyle={styles.scrollContent} showsVerticalScrollIndicator={false}>

        {/* --- 1. DEVICE CONNECTION --- */}
        <View style={styles.section}>
          <Text style={styles.sectionLabel}>CONNECT TO GLASSES</Text>
          <View style={styles.card}>
            <View style={{ marginBottom: 6 }}>
              <Text style={styles.connLabel}>TEXT STREAM (Phone → Glasses)</Text>
            </View>
            <View style={styles.statusRow}>
              <View style={styles.statusInfo}>
                <View style={[styles.statusIndicator, { backgroundColor: connectedDevice ? colors.success : colors.error }]} />
                <Text style={styles.statusText} numberOfLines={1}>
                  {connectedDevice ? connectedDevice.name : 'No device connected'}
                </Text>
              </View>
              {connectedDevice ? (
                <Pressable onPress={disconnect} style={styles.textButton}>
                  <Text style={styles.disconnectText}>Disconnect</Text>
                </Pressable>
              ) : (
                <Pressable onPress={scanDevices} style={styles.scanButton} disabled={isScanning}>
                  {isScanning ? (
                    <ActivityIndicator color={colors.card} size="small" />
                  ) : (
                    <Text style={styles.scanButtonText}>Search</Text>
                  )}
                </Pressable>
              )}
            </View>

            {!connectedDevice && devices.length > 0 && (
              <View style={styles.deviceList}>
                <Text style={styles.subLabel}>Available Devices</Text>
                {devices.map((device: any) => (
                  <Pressable
                    key={device.id}
                    style={styles.deviceItem}
                    onPress={() => connectToDevice(device)}
                  >
                    <Text style={device.id === (connectedDevice as any)?.id ? styles.activeModelText : styles.deviceName}>
                      {device.name || 'Unknown Device'}
                    </Text>
                    <View style={styles.connectChevron} />
                  </Pressable>
                ))}
              </View>
            )}

            <View style={styles.btDivider} />

            {/* --- AUDIO SOURCE --- */}
            <View style={{ marginBottom: 12 }}>
              <Text style={styles.connLabel}>AUDIO SOURCE</Text>
            </View>

            {/* Internal Mic Option */}
            <Pressable
              style={[styles.audioSourceOption, micSource === 'internal' && styles.audioSourceOptionActive]}
              onPress={() => setMicSource('internal')}
            >
              <View style={styles.audioSourceRadioOuter}>
                {micSource === 'internal' && <View style={styles.audioSourceRadioInner} />}
              </View>
              <View style={{ flex: 1 }}>
                <Text style={[styles.audioSourceLabel, micSource === 'internal' && styles.audioSourceLabelActive]}>
                  Internal Microphone
                </Text>
                <Text style={styles.audioSourceDesc}>Use phone microphone (default)</Text>
              </View>
              {micSource === 'internal' && <View style={[styles.statusDot, { backgroundColor: colors.success }]} />}
            </Pressable>

            {/* PI-MICs Option */}
            <Pressable
              style={[styles.audioSourceOption, micSource === 'pi_ws' && styles.audioSourceOptionActive]}
              onPress={() => setMicSource('pi_ws')}
            >
              <View style={styles.audioSourceRadioOuter}>
                {micSource === 'pi_ws' && <View style={styles.audioSourceRadioInner} />}
              </View>
              <View style={{ flex: 1 }}>
                <Text style={[styles.audioSourceLabel, micSource === 'pi_ws' && styles.audioSourceLabelActive]}>
                  PI-MICs (WebSocket)
                </Text>
                <Text style={styles.audioSourceDesc}>Raspberry Pi microphone array over WiFi</Text>
              </View>
              {micSource === 'pi_ws' && piWsStatus === 'connected' && (
                <View style={[styles.statusDot, { backgroundColor: colors.success }]} />
              )}
            </Pressable>

            {micSource === 'pi_ws' && (
              <View style={styles.piWsConfigBox}>
                <Text style={styles.inputLabel}>Server Address</Text>
                <View style={styles.addressInputRow}>
                  <TextInput
                    style={styles.addressInput}
                    value={piWsUrl}
                    onChangeText={setPiWsUrl}
                    placeholder="ws://192.168.1.100:8765"
                    placeholderTextColor={colors.textTertiary}
                    autoCapitalize="none"
                    autoCorrect={false}
                    keyboardType="url"
                  />
                  <Pressable
                    onPress={piWsStatus === 'connected' ? disconnectPiWs : connectPiWs}
                    style={[
                      styles.checkServerBtn,
                      piWsStatus === 'connected' && styles.connectedBtn,
                      piWsStatus === 'connecting' && { opacity: 0.7 },
                    ]}
                    disabled={piWsStatus === 'connecting'}
                  >
                    {piWsStatus === 'connecting' ? (
                      <ActivityIndicator size="small" color={colors.card} />
                    ) : (
                      <Text style={styles.checkBtnText}>
                        {piWsStatus === 'connected' ? 'Disconnect' : 'Connect'}
                      </Text>
                    )}
                  </Pressable>
                </View>
                <View style={styles.serverStatusInfo}>
                  <View style={[styles.statusDot, {
                    backgroundColor:
                      piWsStatus === 'connected' ? colors.success :
                      piWsStatus === 'connecting' ? colors.warning :
                      piWsStatus === 'failed' ? colors.error :
                      colors.textSecondary
                  }]} />
                  <Text style={styles.serverStatusText}>
                    {piWsStatus === 'connected' ? 'Connected' :
                     piWsStatus === 'connecting' ? 'Connecting...' :
                     piWsStatus === 'failed' ? 'Connection failed' :
                     'Not connected'}
                  </Text>
                </View>
              </View>
            )}

            {error && <Text style={styles.errorText}>{error}</Text>}
          </View>
        </View>

        {/* --- 2. TRANSCRIPTION (Language + Sensitivity) --- */}
        <View style={styles.section}>
          <Text style={styles.sectionLabel}>TRANSCRIPTION</Text>
          <View style={styles.card}>
            <Text style={styles.sliderLabel}>Language</Text>
            <View style={[styles.chipContainer, { marginBottom: 0 }]}>
              {LANGUAGES.map((lang) => (
                <Pressable 
                  key={lang.id} 
                  onPress={() => saveLanguage(lang.id)} 
                  style={[styles.chip, selectedLanguage === lang.id && styles.activeChip]}
                >
                  <Text style={[styles.chipText, selectedLanguage === lang.id && styles.activeChipText]}>{lang.name}</Text>
                </Pressable>
              ))}
            </View>

            <View style={styles.divider} />

            <View style={styles.sliderSection}>
              <View style={styles.sliderHeader}>
                <Text style={styles.sliderLabel}>Audio Sensitivity</Text>
                <View style={styles.valueBubble}>
                  <Text style={styles.valueBubbleText}>{sensitivity}%</Text>
                </View>
              </View>
              <View style={styles.sliderWrapper}>
                <Text style={styles.scaleIcon}>Strict</Text>
                <Slider
                  style={styles.slider}
                  minimumValue={0}
                  maximumValue={100}
                  step={5}
                  value={sensitivity}
                  onValueChange={(v) => setSensitivity(Math.round(v))}
                  onSlidingComplete={(v) => {
                    const rounded = Math.round(v);
                    setSensitivity(rounded);
                    AsyncStorage.setItem('sensitivity', String(rounded));
                  }}
                  minimumTrackTintColor={colors.accent}
                  maximumTrackTintColor={colors.borderLight}
                  thumbTintColor={colors.accent}
                />
                <Text style={styles.scaleIcon}>Sensitive</Text>
              </View>
            </View>

            <View style={styles.divider} />

            <Text style={{ fontSize: 13, color: colors.textSecondary, fontWeight: '500', lineHeight: 18 }}>
              Lower sensitivity reduces false transcriptions from background noise. Higher sensitivity captures quieter speech.
            </Text>
          </View>
        </View>

        {/* --- 3. DISPLAY CONTROL --- */}
        <View style={styles.section}>
          <Text style={styles.sectionLabel}>DISPLAY CONTROL</Text>
          
          <View style={styles.card}>
                <View style={styles.controlsRow}>
                  <Pressable 
                    style={[styles.controlToggle, isBrightness && styles.activeControlToggle]} 
                    onPress={() => setActiveMode('brightness')}
                  >
                     <BrightnessIcon width={18} height={18} color={isBrightness ? colors.accent : colors.textSecondary} />
                     <Text style={[styles.controlText, isBrightness ? styles.activeControlText : styles.inactiveControlText]}>Brightness</Text>
                  </Pressable>
                  <Pressable 
                    style={[styles.controlToggle, !isBrightness && styles.activeControlToggle]} 
                    onPress={() => setActiveMode('font')}
                  >
                     <FontIcon width={18} height={18} color={!isBrightness ? colors.accent : colors.textSecondary} />
                     <Text style={[styles.controlText, !isBrightness ? styles.activeControlText : styles.inactiveControlText]}>Font Size</Text>
                  </Pressable>
                </View>

                <View style={styles.sliderSection}>
                  <View style={styles.sliderHeader}>
                    <Text style={styles.sliderLabel}>{isBrightness ? 'Intensity' : 'Scale'}</Text>
                    <View style={styles.valueBubble}>
                      <Text style={styles.valueBubbleText}>{Math.round(currentValue)}</Text>
                    </View>
                  </View>
                  
                  <View style={styles.sliderWrapper}>
                    {isBrightness ? <BrightnessIcon width={14} height={14} color={colors.inactive} /> : <Text style={styles.scaleIcon}>A</Text>}
                    <Slider
                      style={styles.slider}
                      minimumValue={minVal}
                      maximumValue={maxVal}
                      value={currentValue}
                      onValueChange={handleSliderChange}
                      onSlidingComplete={handleSlidingComplete}
                      minimumTrackTintColor={colors.accent}
                      maximumTrackTintColor={colors.borderLight}
                      thumbTintColor={colors.accent}
                    />
                    {isBrightness ? <BrightnessIcon width={22} height={22} color={colors.textSecondary} /> : <Text style={[styles.scaleIcon, {fontSize: 20}]}>A</Text>}
                  </View>
                </View>
          </View>
        </View>

        {/* --- 4. MODELS (builder + storage merged) --- */}
        <View style={styles.section}>
          <Text style={styles.sectionLabel}>MODELS</Text>
          <View style={styles.card}>
              {/* -- Builder -- */}
              <Text style={styles.configLabel}>Model Type</Text>
              <View style={styles.configChipGroup}>
                {MODEL_FAMILIES.map(f => (
                  <Pressable key={f.id} onPress={() => setSelFamily(f.id)} style={[styles.configChip, selFamily === f.id && styles.activeConfigChip]}>
                    <Text style={[styles.configChipText, selFamily === f.id && styles.activeConfigChipText]}>{f.name}</Text>
                  </Pressable>
                ))}
              </View>

              {MODEL_FAMILIES.find(f => f.id === selFamily)?.hasEn && (
                <>
                  <Text style={styles.configLabel}>Model Language</Text>
                  <View style={styles.configChipGroup}>
                    <Pressable onPress={() => setSelType('en')} style={[styles.configChip, selType === 'en' && styles.activeConfigChip]}>
                      <Text style={[styles.configChipText, selType === 'en' && styles.activeConfigChipText]}>English Only</Text>
                    </Pressable>
                    <Pressable onPress={() => setSelType('multilingual')} style={[styles.configChip, selType === 'multilingual' && styles.activeConfigChip]}>
                      <Text style={[styles.configChipText, selType === 'multilingual' && styles.activeConfigChipText]}>Multilingual</Text>
                    </Pressable>
                  </View>
                </>
              )}

              <View style={styles.modelPreviewBox}>
                <View>
                  <Text style={styles.previewLabel}>Model</Text>
                  <Text style={styles.previewValue}>{currentCombination}</Text>
                </View>
                <View style={styles.sizeBadge}>
                   <Text style={styles.sizeBadgeText}>{estSize} MB</Text>
                </View>
              </View>

              {isCurrentDownloaded ? (
                <View style={styles.readyBadge}>
                   <CheckIcon color={colors.success} width={18} height={18} />
                   <Text style={styles.readyBadgeText}>Already in Storage</Text>
                </View>
              ) : currentTask ? (
                <View style={styles.readyBadge}>
                   <ActivityIndicator color={colors.accent} size="small" />
                   <Text style={[styles.readyBadgeText, {color: colors.accent}]}>{currentTask.isPaused ? 'Paused' : 'Downloading...'}</Text>
                </View>
              ) : (
                <Pressable onPress={() => downloadModel(currentCombination)} style={styles.downloadPrimaryAction}>
                  <DownloadIcon color={colors.card} width={20} height={20} />
                  <Text style={styles.downloadPrimaryActionText}>Start Download</Text>
                </Pressable>
              )}

              <View style={styles.divider} />

              {/* -- Storage -- */}
              {downloadState.modelId && (
                <View style={[styles.optionItem, downloadedModels.length > 0 && { borderBottomWidth: 1 }]}>
                  <View style={{ flex: 1 }}>
                    <Text style={[styles.optionText, { color: colors.accent }]}>{downloadState.modelId}</Text>
                    <View style={styles.progressRowStorage}>
                      <View style={styles.progressBarBg}>
                         <View style={[styles.progressBarFill, { width: `${downloadState.progress * 100}%` }]} />
                      </View>
                      <Text style={styles.progressPercentageText}>{Math.round(downloadState.progress * 100)}%</Text>
                    </View>
                  </View>
                  <View style={styles.downloadButtonsStorage}>
                    <Pressable onPress={() => downloadState.isPaused ? resumeDownload() : pauseDownload()} style={styles.smallActionBtn}>
                      {downloadState.isPaused ? <PlayIcon width={16} height={16} color={colors.accent} /> : <PauseIcon width={16} height={16} color={colors.accent} />}
                    </Pressable>
                    <Pressable onPress={() => cancelDownload()} style={styles.smallActionBtn}><CloseIcon width={16} height={16} color={colors.error} /></Pressable>
                  </View>
                </View>
              )}

              {downloadedModels.length === 0 && !downloadState.modelId ? (
                <Text style={styles.emptyText}>No models on disk.</Text>
              ) : (
                downloadedModels.map((m, idx) => (
                  <View key={m} style={[styles.optionItem, idx === downloadedModels.length-1 && {borderBottomWidth:0}]}>
                    <View style={styles.modelItemInfo}>
                      <Text style={[styles.optionText, activeModel === m && styles.selectedText]}>{m}</Text>
                      {activeModel === m && <View style={[styles.statusDot, {backgroundColor: colors.accent, width:6, height:6}]} />}
                    </View>
                    <Pressable onPress={() => handleDeleteModel(m)} style={styles.deleteButton}><TrashIcon width={18} height={18} color={colors.error} /></Pressable>
                  </View>
                ))
              )}
          </View>
        </View>

        {/* --- 5. APPEARANCE --- */}
        <View style={styles.section}>
          <Text style={styles.sectionLabel}>APPEARANCE</Text>
          <View style={styles.card}>
            <View style={styles.appearanceRow}>
              <Text style={styles.appearanceLabel}>Dark Mode</Text>
              <Switch
                value={isDark}
                onValueChange={setDarkMode}
                trackColor={{ false: colors.borderLight, true: colors.accent }}
                thumbColor={colors.card}
              />
            </View>
          </View>
        </View>

      </ScrollView>
    </View>
  );
}

const getStyles = (colors: ReturnType<typeof useTheme>['colors']) => StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, paddingTop: 60 },
  header: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 24, marginBottom: 20 },
  backButton: { width: 40, height: 40, borderRadius: 20, backgroundColor: colors.card, justifyContent: 'center', alignItems: 'center', borderWidth: 1, borderColor: colors.border, marginRight: 16 },
  headerTitle: { fontSize: 24, fontWeight: "800", color: colors.text, letterSpacing: -0.5, flex: 1 },
  helpButton: { width: 40, height: 40, borderRadius: 20, backgroundColor: colors.card, justifyContent: 'center', alignItems: 'center', borderWidth: 1, borderColor: colors.border },
  scrollContent: { paddingHorizontal: 20, paddingBottom: 40 },
  section: { marginBottom: 32 },
  sectionLabel: { fontSize: 11, fontWeight: "800", color: colors.textSecondary, marginBottom: 12, marginLeft: 4, letterSpacing: 1 },
  subLabel: { fontSize: 14, fontWeight: "700", color: colors.textSecondary, marginTop: 15, marginBottom: 8, textTransform: 'uppercase' },
  errorText: { color: colors.error, fontSize: 12, marginTop: 12, fontWeight: '500', textAlign: 'center' },
  statusRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  statusInfo: { flexDirection: 'row', alignItems: 'center', flex: 1, flexShrink: 1, minWidth: 0 },
  statusIndicator: { width: 10, height: 10, borderRadius: 5, marginRight: 12 },
  statusText: { fontSize: 15, color: colors.text, fontWeight: '600', flexShrink: 1 },
  scanButton: { backgroundColor: colors.accent, paddingHorizontal: 16, paddingVertical: 10, borderRadius: 10, minWidth: 80, alignItems: 'center' },
  scanButtonText: { color: colors.card, fontWeight: '700', fontSize: 14 },
  textButton: { paddingVertical: 8, paddingHorizontal: 12 },
  disconnectText: { color: colors.error, fontWeight: '700', fontSize: 14 },
  deviceList: { marginTop: 5, gap: 8 },
  deviceItem: { backgroundColor: colors.shade, padding: 14, borderRadius: 12, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  deviceName: { fontSize: 15, color: colors.text, fontWeight: '500' },
  activeModelText: { fontWeight: '700', color: colors.accent },
  connectChevron: { width: 8, height: 8, borderTopWidth: 2, borderRightWidth: 2, borderColor: colors.inactive, transform: [{ rotate: '45deg' }] },
  btDivider: { height: 1, backgroundColor: colors.border, marginVertical: 16 },
  audioStatusRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  audioStatusInfo: { flexDirection: 'row', alignItems: 'center', flex: 1, marginRight: 12 },
  audioStatusDot: { width: 10, height: 10, borderRadius: 5, marginRight: 12 },
  audioStatusText: { fontSize: 15, color: colors.text, fontWeight: '600', flex: 1 },
  audioHelperText: { marginTop: 12, fontSize: 13, color: colors.textSecondary, fontWeight: '500', lineHeight: 18 },
  connLabel: { fontSize: 11, fontWeight: '800', color: colors.textSecondary, letterSpacing: 0.5 },
  card: { 
    width: "100%", 
    borderRadius: 20, 
    backgroundColor: colors.card, 
    padding: 20, 
    borderWidth: 1, 
    borderColor: colors.border, 
    shadowColor: "#000", 
    shadowOffset: { width: 0, height: 2 }, 
    shadowOpacity: 0.04, 
    shadowRadius: 10, 
    elevation: 3,
  },
  controlsRow: { flexDirection: 'row', gap: 12, marginBottom: 24 },
  controlToggle: { flex: 1, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8, paddingVertical: 12, borderRadius: 14, backgroundColor: colors.shade, borderWidth: 1.5, borderColor: 'transparent' },
  activeControlToggle: { backgroundColor: colors.card, borderColor: colors.accent, shadowColor: "#000", shadowOffset: { width: 0, height: 2 }, shadowOpacity: 0.05, shadowRadius: 4, elevation: 2 },
  controlText: { fontSize: 14, fontWeight: '700' },
  activeControlText: { color: colors.accent },
  inactiveControlText: { color: colors.textSecondary },
  sliderSection: { marginTop: 5 },
  sliderHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 },
  sliderLabel: { fontSize: 13, fontWeight: '700', color: colors.text, textTransform: 'uppercase', letterSpacing: 0.5 },
  valueBubble: { backgroundColor: colors.accent, paddingHorizontal: 10, paddingVertical: 4, borderRadius: 10 },
  valueBubbleText: { color: colors.card, fontSize: 13, fontWeight: '800' },
  sliderWrapper: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  slider: { flex: 1, height: 40 },
  divider: { height: 1, backgroundColor: colors.divider, marginVertical: 20, width: '100%' },
  scaleIcon: { fontSize: 12, fontWeight: '800', color: colors.inactive },
  appearanceRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  appearanceLabel: { fontSize: 16, color: colors.text, fontWeight: '600' },
  optionItem: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingVertical: 16, borderBottomWidth: 1, borderBottomColor: colors.divider },
  optionText: { fontSize: 16, color: colors.text, fontWeight: "600" },
  selectedText: { color: colors.accent },
  chipContainer: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginBottom: 18, paddingHorizontal: 2 },
  chip: { paddingHorizontal: 14, paddingVertical: 8, borderRadius: 12, backgroundColor: colors.chipBg, borderWidth: 1, borderColor: colors.chipBorder },
  activeChip: { backgroundColor: colors.accent, borderColor: colors.accent },
  chipText: { fontSize: 13, color: colors.text, fontWeight: "600" },
  activeChipText: { color: colors.card },
  configLabel: { fontSize: 11, fontWeight: '800', color: colors.textSecondary, marginBottom: 12, textTransform: 'uppercase', letterSpacing: 0.5 },
  configChipGroup: { flexDirection: 'row', gap: 8, marginBottom: 20 },
  configChip: { flex: 1, paddingVertical: 10, borderRadius: 12, backgroundColor: colors.shade, alignItems: 'center', borderWidth: 1.5, borderColor: 'transparent' },
  activeConfigChip: { backgroundColor: colors.card, borderColor: colors.accent, shadowColor: "#000", shadowOffset: { width: 0, height: 1 }, shadowOpacity: 0.05, shadowRadius: 2, elevation: 1 },
  configChipText: { fontSize: 13, fontWeight: '700', color: colors.textSecondary },
  activeConfigChipText: { color: colors.accent },
  modelPreviewBox: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', backgroundColor: colors.shadeLight, padding: 16, borderRadius: 16, marginBottom: 16, borderWidth: 1, borderColor: colors.borderLight },
  previewLabel: { fontSize: 9, fontWeight: '900', color: colors.textTertiary, letterSpacing: 1, marginBottom: 2 },
  previewValue: { fontSize: 16, fontWeight: '800', color: colors.text },
  sizeBadge: { backgroundColor: colors.borderLight, paddingHorizontal: 10, paddingVertical: 6, borderRadius: 8 },
  sizeBadgeText: { fontSize: 12, fontWeight: '800', color: colors.text },
  downloadPrimaryAction: { backgroundColor: colors.text, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', height: 54, borderRadius: 14, gap: 10 },
  downloadPrimaryActionText: { color: colors.card, fontWeight: '800', fontSize: 15 },
  readyBadge: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8, height: 54 },
  readyBadgeText: { fontSize: 15, fontWeight: '800', color: colors.success },
  statusInfoCenter: { alignItems: 'center', marginBottom: 15 },
  currentModelLabel: { fontSize: 11, fontWeight: '800', color: colors.textSecondary, textTransform: 'uppercase' },
  currentModelName: { fontSize: 18, fontWeight: "800", color: colors.text },
  sizeText: { fontSize: 13, color: colors.textSecondary, fontWeight: "600" },
  downloadAction: { backgroundColor: colors.text, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', paddingVertical: 14, borderRadius: 12, width: '100%', gap: 10 },
  disabledButton: { backgroundColor: colors.inactive },
  downloadActionText: { color: colors.card, fontWeight: "800", fontSize: 15 },
  downloadProgressCard: { width: '100%', gap: 12 },
  progressRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 10 },
  progressText: { fontSize: 14, fontWeight: "700", color: colors.accent },
  downloadButtons: { flexDirection: 'row', justifyContent: 'center', gap: 16 },
  actionIconButton: { width: 44, height: 44, borderRadius: 22, justifyContent: 'center', alignItems: 'center', backgroundColor: colors.card, borderWidth: 1, borderColor: colors.border },
  downloadedBadge: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8, paddingVertical: 12 },
  downloadedBadgeText: { color: colors.accent, fontWeight: '800', fontSize: 14 },
  progressRowStorage: { flexDirection: 'row', alignItems: 'center', gap: 10, marginTop: 8 },
  progressBarBg: { flex: 1, height: 6, backgroundColor: colors.shade, borderRadius: 3, overflow: 'hidden' },
  progressBarFill: { height: '100%', backgroundColor: colors.accent },
  progressPercentageText: { fontSize: 12, fontWeight: '700', color: colors.textSecondary, minWidth: 35 },
  downloadButtonsStorage: { flexDirection: 'row', gap: 8, marginLeft: 12 },
  smallActionBtn: { width: 32, height: 32, borderRadius: 16, backgroundColor: colors.shadeLight, justifyContent: 'center', alignItems: 'center', borderWidth: 1, borderColor: colors.border },
  modelItemInfo: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  deleteButton: { width: 36, height: 36, borderRadius: 18, justifyContent: 'center', alignItems: 'center', backgroundColor: colors.deleteBg },
  emptyText: { textAlign: 'center', color: colors.textSecondary, fontSize: 14, fontWeight: "500" },
  statusDot: { width: 8, height: 8, borderRadius: 4, marginRight: 8 },

  // Audio Source styles
  audioSourceOption: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 14,
    borderRadius: 14,
    backgroundColor: colors.shade,
    borderWidth: 1.5,
    borderColor: 'transparent',
    marginBottom: 8,
    gap: 12,
  },
  audioSourceOptionActive: {
    backgroundColor: colors.card,
    borderColor: colors.accent,
  },
  audioSourceRadioOuter: {
    width: 20,
    height: 20,
    borderRadius: 10,
    borderWidth: 2,
    borderColor: colors.textSecondary,
    justifyContent: 'center',
    alignItems: 'center',
  },
  audioSourceRadioInner: {
    width: 10,
    height: 10,
    borderRadius: 5,
    backgroundColor: colors.accent,
  },
  audioSourceLabel: {
    fontSize: 15,
    fontWeight: '700',
    color: colors.text,
  },
  audioSourceLabelActive: {
    color: colors.accent,
  },
  audioSourceDesc: {
    fontSize: 12,
    color: colors.textSecondary,
    fontWeight: '500',
    marginTop: 2,
  },
  piWsConfigBox: {
    marginTop: 12,
    paddingTop: 16,
    borderTopWidth: 1,
    borderTopColor: colors.divider,
  },
  inputLabel: {
    fontSize: 12,
    fontWeight: '800',
    color: colors.textSecondary,
    marginBottom: 8,
    marginLeft: 2,
    textTransform: 'uppercase',
    letterSpacing: 0.5,
  },
  addressInputRow: {
    flexDirection: 'row',
    gap: 12,
    alignItems: 'center',
  },
  addressInput: {
    backgroundColor: colors.shade,
    borderRadius: 14,
    paddingHorizontal: 16,
    height: 54,
    fontSize: 12,
    color: colors.text,
    fontWeight: '600',
    borderWidth: 1.5,
    borderColor: colors.borderLight,
    flex: 1,
  },
  checkServerBtn: {
    backgroundColor: colors.accent,
    paddingHorizontal: 20,
    height: 54,
    borderRadius: 14,
    justifyContent: 'center',
    alignItems: 'center',
    minWidth: 100,
  },
  connectedBtn: {
    backgroundColor: colors.shade,
    borderColor: colors.borderLight,
    borderWidth: 1.5,
  },
  checkBtnText: {
    color: colors.card,
    fontWeight: '800',
    fontSize: 14,
  },
  serverStatusInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    marginTop: 14,
    marginLeft: 4,
  },
  serverStatusText: {
    fontSize: 13,
    color: colors.textSecondary,
    fontWeight: '600',
  },
});
