import AsyncStorage from '@react-native-async-storage/async-storage';
import { useRouter } from "expo-router";
import React, { useEffect, useMemo, useState } from "react";
import { ActivityIndicator, KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, Switch, Text, TextInput, View } from "react-native";
import {
  ClearIcon,
  ServerIcon,
  SettingsIcon
} from "../components/Icons";
import { useAudioSource } from "../context/AudioSourceContext";
import { useBluetooth } from "../context/BluetoothContext";
import { useDownload } from "../context/DownloadContext";
import { useTheme } from "../context/ThemeContext";

export default function Index() {
  const router = useRouter();
  const { colors } = useTheme();
  const styles = useMemo(() => getStyles(colors), [colors]);
  const { connectedDevice } = useBluetooth();
  const { micSource, piWsStatus } = useAudioSource();
  const { downloadedModels } = useDownload();
  const isPiMicConnected = micSource === 'pi_ws' && piWsStatus === 'connected';
  const [activeModel, setActiveModel] = useState('');
  const [isRemote, setIsRemote] = useState(false);
  const [remoteType, setRemoteType] = useState<'api' | 'local'>('local');
  const [serverAddress, setServerAddress] = useState('192.168.1.100:3000');
  const [apiUrl, setApiUrl] = useState('https://unfecundated-nonfenestrated-jena.ngrok-free.dev/');
  const [serverStatus, setServerStatus] = useState<'disconnected' | 'connecting' | 'connected' | 'failed'>('disconnected');
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);

  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    try {
      const model = await AsyncStorage.getItem('model');
      if (model) setActiveModel(model);
      
      const remote = await AsyncStorage.getItem('isRemote');
      if (remote) setIsRemote(remote === 'true');
      
      const savedRemoteType = await AsyncStorage.getItem('remoteType');
      if (savedRemoteType) setRemoteType(savedRemoteType as 'api' | 'local');

      const savedApiUrl = await AsyncStorage.getItem('apiUrl');
      if (savedApiUrl) setApiUrl(savedApiUrl);

      const savedIp = await AsyncStorage.getItem('serverIp');
      const savedPort = await AsyncStorage.getItem('serverPort');
      if (savedIp && savedPort) {
        setServerAddress(`${savedIp}:${savedPort}`);
      } else if (savedIp) {
        setServerAddress(`${savedIp}:3000`);
      }
    } catch (e) {
      console.error("Failed to load settings", e);
    }
  };

  const connectToServer = () => {
    setServerStatus('connecting');
    
    let wsUrl = '';
    let ip = '';
    let port = '';

    if (remoteType === 'api') {
      wsUrl = apiUrl.replace('http://', 'ws://').replace('https://', 'wss://');
      if (!wsUrl.endsWith('/ws')) {
        wsUrl = wsUrl.endsWith('/') ? `${wsUrl}ws` : `${wsUrl}/ws`;
      }
    } else {
      if (!serverAddress) {
        setServerStatus('failed');
        return;
      }
      ip = serverAddress;
      port = '3000';
      if (serverAddress.includes(':')) {
        [ip, port] = serverAddress.split(':');
      }
      wsUrl = `ws://${ip}:${port}/ws`;
    }

    const ws = new WebSocket(wsUrl);
    
    const timeout = setTimeout(() => {
      if (ws.readyState !== WebSocket.OPEN) {
        ws.close();
        setServerStatus('failed');
      }
    }, 5000);

    ws.onopen = async () => {
      clearTimeout(timeout);
      setServerStatus('connected');
      await AsyncStorage.setItem('serverUrl', wsUrl);
      await AsyncStorage.setItem('remoteType', remoteType);
      if (remoteType === 'local') {
        await AsyncStorage.setItem('serverIp', ip);
        await AsyncStorage.setItem('serverPort', port);
      } else {
        await AsyncStorage.setItem('apiUrl', apiUrl);
      }
      ws.close();
    };

    ws.onerror = (e) => {
      clearTimeout(timeout);
      setServerStatus('failed');
    };
  };

  const disconnectServer = () => {
    setServerStatus('disconnected');
  };

  const selectActiveModel = async (modelName: string) => {
    setActiveModel(modelName);
    await AsyncStorage.setItem('model', modelName);
  };

  const toggleRemote = async (val: boolean) => {
    setIsRemote(val);
    if (!val) setServerStatus('disconnected');
    await AsyncStorage.setItem('isRemote', val.toString());
  };

  const updateServerAddress = async (addr: string) => {
    setServerAddress(addr);
    setServerStatus('disconnected');
  };

  const updateApiUrl = async (url: string) => {
    setApiUrl(url);
    setServerStatus('disconnected');
    await AsyncStorage.setItem('apiUrl', url);
  };

  const updateRemoteType = async (type: 'api' | 'local') => {
    setRemoteType(type);
    setServerStatus('disconnected');
    await AsyncStorage.setItem('remoteType', type);
  };

  return (
    <KeyboardAvoidingView style={styles.container} behavior={Platform.OS === 'ios' ? 'padding' : 'height'}>
      <View style={styles.header}>
        <Text style={styles.headerTitle} numberOfLines={1}>Deaf Mute Assistance Device</Text>
        <View style={styles.headerRight}>

          <Pressable 
            onPress={() => router.push('/settings' as any)} 
            style={styles.iconButton}
          >
            <SettingsIcon width={22} height={22} color={colors.text} />
          </Pressable>
        </View>
      </View>

      <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={styles.scrollContent} keyboardShouldPersistTaps="handled">

        <Pressable onPress={() => router.push('/settings' as any)} style={styles.connStatusBar}>
          <View style={[styles.connStatusDot, { backgroundColor: connectedDevice ? colors.success : colors.error }]} />
          <Text style={styles.connStatusText} numberOfLines={1}>
            {connectedDevice ? connectedDevice.name : 'No device connected'}
          </Text>
          {isPiMicConnected && <View style={[styles.connStatusDot, { backgroundColor: colors.orange, marginLeft: 8 }]} />}
          <Text style={styles.connSettingsLink}>Manage</Text>
        </Pressable>
        
        <View style={styles.section}>
          <Text style={styles.sectionLabel}>TRANSCRIPTION ENGINE</Text>
          <View style={styles.card}>
              <View style={styles.optionItemNoBorder}>
                <View style={styles.row}>
                  <View style={[styles.iconBox, {backgroundColor: colors.statusBlue}]}>
                    <ServerIcon width={20} height={20} color={colors.accent} />
                  </View>
                  <View style={{ marginLeft: 12 }}>
                    <Text style={styles.optionTextBold}>Cloud Processing</Text>
                    <Text style={styles.subText}>{isRemote ? 'Cloud Bridge Active' : 'Local Engine'}</Text>
                  </View>
                </View>
                <Switch 
                  value={isRemote} 
                  onValueChange={toggleRemote}
                  trackColor={{ false: colors.inactive, true: colors.accent }}
                  thumbColor={colors.card}
                />
              </View>

              {isRemote ? (
                <View style={styles.serverInputWrapper}>
                  <Text style={styles.inputLabel}>Connection Type</Text>
                  <View style={styles.remoteTypeRow}>
                    <Pressable 
                      style={[styles.remoteTypeBtn, remoteType === 'api' && styles.remoteTypeBtnActive]} 
                      onPress={() => updateRemoteType('api')}
                    >
                      <Text style={[styles.remoteTypeBtnText, remoteType === 'api' && styles.remoteTypeBtnTextActive]}>Cloud API</Text>
                    </Pressable>
                    <Pressable 
                      style={[styles.remoteTypeBtn, remoteType === 'local' && styles.remoteTypeBtnActive]} 
                      onPress={() => updateRemoteType('local')}
                    >
                      <Text style={[styles.remoteTypeBtnText, remoteType === 'local' && styles.remoteTypeBtnTextActive]}>Local IP</Text>
                    </Pressable>
                  </View>

                  <Text style={styles.inputLabel}>{remoteType === 'api' ? 'API Endpoint' : 'Server Address'}</Text>
                  <View style={styles.addressInputRow}>
                    <TextInput
                      style={styles.addressInput}
                      value={remoteType === 'api' ? apiUrl : serverAddress}
                      onChangeText={remoteType === 'api' ? updateApiUrl : updateServerAddress}
                      placeholder={remoteType === 'api' ? "https://api.example.com" : "192.168.1.100:3000"}
                      placeholderTextColor={colors.textTertiary}
                      autoCapitalize="none"
                      autoCorrect={false}
                    />
                    <Pressable 
                      onPress={serverStatus === 'connected' ? disconnectServer : connectToServer} 
                      style={[
                        styles.checkServerBtn, 
                        serverStatus === 'connected' && styles.connectedBtn,
                        serverStatus === 'connecting' && { opacity: 0.7 }
                      ]}
                      disabled={serverStatus === 'connecting'}
                    >
                       {serverStatus === 'connecting' ? (
                         <ActivityIndicator size="small" color={colors.card} />
                       ) : (
                        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}>
                          {serverStatus === 'connected' && <ClearIcon width={14} height={14} color={colors.warning} />}
                          <Text style={[styles.checkBtnText, serverStatus === 'connected' && styles.connectedBtnText]}>
                            {serverStatus === 'connected' ? 'Reset' : 'Check'}
                          </Text>
                        </View>
                       )}
                    </Pressable>
                  </View>
                  <View style={styles.serverStatusInfo}>
                    <View style={[styles.statusDot, {backgroundColor: serverStatus === 'connected' ? colors.success : serverStatus === 'connecting' ? colors.warning : serverStatus === 'failed' ? colors.error : colors.textSecondary}]} />
                    <Text style={styles.serverStatusText}>
                      {serverStatus === 'connected' ? 'Server Reachable' : serverStatus === 'connecting' ? 'Verifying...' : serverStatus === 'failed' ? 'Cannot Reach Server' : 'Not Verified'}
                    </Text>
                  </View>
                </View>
              ) : (
                <View style={[styles.localModelsWrapper, { marginTop: 20, paddingTop: 20 }]}>
                   <View style={styles.rowBetween}>
                     <Text style={styles.inputLabel}>Selected Model</Text>
                     <Pressable onPress={() => router.push('/settings' as any)}>
                        <Text style={styles.manageLink}>Manage Models</Text>
                     </Pressable>
                   </View>
                   {downloadedModels.length === 0 ? (
                    <View style={styles.emptyContainer}>
                      <Text style={styles.emptyText}>No local models downloaded yet.</Text>
                    </View>
                  ) : (
                    <View>
                      <Pressable 
                        style={styles.dropdownButton}
                        onPress={() => setIsDropdownOpen(!isDropdownOpen)}
                      >
                        <Text style={styles.dropdownButtonText}>{activeModel || "Choose a model..."}</Text>
                        <View style={[styles.dropdownArrow, isDropdownOpen && { transform: [{ rotate: '225deg' }, { translateY: -2 }, { translateX: -2 }] }]} />
                      </Pressable>

                      {isDropdownOpen && (
                        <View style={styles.dropdownList}>
                          {downloadedModels.map((m) => (
                            <Pressable 
                              key={m} 
                              style={[styles.dropdownItem, activeModel === m && styles.activeDropdownItem]}
                              onPress={() => {
                                selectActiveModel(m);
                                setIsDropdownOpen(false);
                              }}
                            >
                              <Text style={[styles.dropdownItemText, activeModel === m && styles.activeDropdownItemText]}>
                                {m}
                              </Text>
                              {activeModel === m && <View style={styles.checkIcon} />}
                            </Pressable>
                          ))}
                        </View>
                      )}
                    </View>
                  )}
                </View>
              )}
          </View>
        </View>

        <Pressable 
          onPress={() => router.push('/transcription' as any)}
          style={[styles.primaryButton, (isRemote && serverStatus !== 'connected' || !isRemote && (!activeModel || downloadedModels.length === 0)) && styles.primaryButtonDisabled]}
          disabled={isRemote && serverStatus !== 'connected' || !isRemote && (!activeModel || downloadedModels.length === 0)}
        >
          <Text style={styles.primaryButtonText}>Start Transcription</Text>
        </Pressable>

        <Pressable
          onPress={() => router.push('/asl' as any)}
          style={({ pressed }) => [
            styles.primaryButton,
            styles.aslButton,
            pressed && { opacity: 0.8 },
          ]}
        >
          <Text style={styles.primaryButtonText}>Sign Language</Text>
        </Pressable>

      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const getStyles = (colors: ReturnType<typeof useTheme>['colors']) => StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.background,
    paddingTop: 60,
  },
  scrollContent: {
    paddingHorizontal: 20,
    paddingBottom: 40,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 24,
    marginBottom: 25,
  },
  headerTitle: {
    fontSize: 20,
    fontWeight: "900",
    color: colors.text,
    letterSpacing: -0.5,
    flexShrink: 1,
    marginRight: 12,
  },
  headerRight: {
    flexDirection: 'row',
    gap: 12,
    flexShrink: 0,
  },
  iconButton: {
    width: 42,
    height: 42,
    borderRadius: 21,
    backgroundColor: colors.card,
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 1,
    borderColor: colors.border,
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.05,
    shadowRadius: 2,
    elevation: 2,
  },
  section: {
    marginBottom: 28,
  },
  sectionLabel: {
    fontSize: 12,
    fontWeight: "800",
    color: colors.textSecondary,
    marginBottom: 10,
    marginLeft: 4,
    letterSpacing: 1,
  },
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
    zIndex: 1,
    position: 'relative',
  },
  row: { flexDirection: 'row', alignItems: 'center' },
  iconBox: { width: 40, height: 40, borderRadius: 12, justifyContent: 'center', alignItems: 'center' },
  optionTextBold: { fontSize: 16, color: colors.text, fontWeight: "700" },
  subText: { fontSize: 13, color: colors.textSecondary, fontWeight: "500", marginTop: 1 },
  optionItemNoBorder: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  remoteTypeRow: { flexDirection: 'row', gap: 10, marginBottom: 20, marginTop: 4 },
  remoteTypeBtn: { flex: 1, height: 44, borderRadius: 12, backgroundColor: colors.shade, justifyContent: 'center', alignItems: 'center', borderWidth: 1.5, borderColor: 'transparent' },
  remoteTypeBtnActive: { backgroundColor: colors.card, borderColor: colors.accent },
  remoteTypeBtnText: { fontSize: 14, fontWeight: '700', color: colors.textSecondary },
  remoteTypeBtnTextActive: { color: colors.accent },
  serverInputWrapper: { marginTop: 20, paddingTop: 20, borderTopWidth: 1, borderTopColor: colors.divider },
  inputLabel: { fontSize: 12, fontWeight: "800", color: colors.textSecondary, marginBottom: 8, marginLeft: 2, textAlign: 'left', textTransform: 'uppercase', letterSpacing: 0.5 },
  addressInputRow: { flexDirection: 'row', gap: 12, alignItems: 'center', marginTop: 4 },
  addressInput: { 
    backgroundColor: colors.shade, 
    borderRadius: 14, 
    paddingHorizontal: 16, 
    height: 54, 
    fontSize: 15, 
    color: colors.text, 
    fontWeight: "600", 
    borderWidth: 1.5, 
    borderColor: colors.borderLight, 
    flex: 1 
  },
  checkServerBtn: { 
    backgroundColor: colors.accent, 
    paddingHorizontal: 20, 
    height: 54, 
    borderRadius: 14, 
    justifyContent: 'center', 
    alignItems: 'center',
    minWidth: 90,
    shadowColor: colors.accent,
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.2,
    shadowRadius: 8,
    elevation: 4
  },
  connectedBtn: {
    backgroundColor: colors.statusOrange,
    borderColor: colors.warning,
    borderWidth: 1.5,
    shadowOpacity: 0.05,
    elevation: 1
  },
  connectedBtnText: {
    color: colors.warning,
    fontWeight: '800',
  },
  checkBtnText: { color: colors.card, fontWeight: '800', fontSize: 14 },
  serverStatusInfo: { flexDirection: 'row', alignItems: 'center', marginTop: 14, marginLeft: 4 },
  statusDot: { width: 8, height: 8, borderRadius: 4, marginRight: 8 },
  serverStatusText: { fontSize: 13, color: colors.textSecondary, fontWeight: "600" },
  localModelsWrapper: {
    borderTopWidth: 1,
    borderTopColor: colors.divider,
  },
  cardContainer: {
    position: 'relative',
  },
  dropdownButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: colors.shade,
    padding: 14,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.borderLight,
    marginTop: 10,
  },
  dropdownButtonText: {
    fontSize: 15,
    color: colors.text,
    fontWeight: '500',
  },
  dropdownArrow: {
    width: 8,
    height: 8,
    borderBottomWidth: 2,
    borderRightWidth: 2,
    borderColor: colors.inactive,
    transform: [{ rotate: '45deg' }],
  },
  rowBetween: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  manageLink: {
    fontSize: 12,
    color: colors.accent,
    fontWeight: '700',
  },
  dropdownList: {
    position: 'absolute',
    top: 60,
    left: 0,
    right: 0,
    backgroundColor: colors.card,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.border,
    maxHeight: 200,
    overflow: 'hidden',
    zIndex: 10,
  },
  dropdownItem: {
    padding: 14,
    borderBottomWidth: 1,
    borderBottomColor: colors.divider,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  activeDropdownItem: {
    backgroundColor: colors.statusBlue,
  },
  dropdownItemText: {
    fontSize: 15,
    color: colors.text,
    fontWeight: '500',
  },
  activeDropdownItemText: {
    fontWeight: '700',
    color: colors.accent,
  },
  modelList: {
    flexDirection: 'column',
    gap: 10,
  },
  modelRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: 14,
    borderRadius: 12,
    backgroundColor: colors.shadeLight,
    borderWidth: 1.5,
    borderColor: 'transparent',
  },
  activeModelRow: {
    backgroundColor: colors.statusBlue,
    borderColor: colors.accent,
  },
  modelText: {
    fontSize: 15,
    color: colors.text,
    fontWeight: '500',
  },
  activeModelText: {
    fontWeight: '700',
    color: colors.accent,
  },
  checkIcon: {
    width: 10,
    height: 18,
    borderBottomWidth: 3,
    borderRightWidth: 3,
    borderColor: colors.accent,
    transform: [{ rotate: '45deg' }, { translateY: -2 }],
    marginRight: 5,
  },
  emptyContainer: {
    paddingVertical: 10,
    alignItems: 'center',
    gap: 8,
  },
  emptyText: {
    fontSize: 14,
    color: colors.textSecondary,
    fontStyle: 'italic',
  },
  linkText: {
    fontSize: 14,
    color: colors.accent,
    fontWeight: '700',
  },
  primaryButton: {
    width: "100%",
    height: 58,   
    borderRadius: 16,
    backgroundColor: colors.text,
    justifyContent: "center",
    alignItems: "center",
    marginTop: 10,
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.15,
    shadowRadius: 12,
    elevation: 6,
  },
  primaryButtonDisabled: {
    backgroundColor: colors.inactive,
    shadowOpacity: 0,
    elevation: 0,
  },
  primaryButtonText: {
    fontSize: 18,
    fontWeight: "800",
    color: colors.card,
  },
  connStatusBar: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: colors.card,
    borderRadius: 14,
    paddingHorizontal: 16,
    paddingVertical: 12,
    marginBottom: 20,
    borderWidth: 1,
    borderColor: colors.border,
  },
  connStatusDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
    marginRight: 8,
  },
  connStatusText: {
    flex: 1,
    fontSize: 14,
    color: colors.text,
    fontWeight: '600',
  },
  connSettingsLink: {
    fontSize: 13,
    color: colors.accent,
    fontWeight: '700',
    marginLeft: 8,
  },
  aslButton: {
    backgroundColor: '#9c27b0',
    marginTop: 8,
  },
});
