import { requireOptionalNativeModule } from 'expo-modules-core';

const NativeModule = requireOptionalNativeModule('ForceSpeaker') as {
  forceSpeaker?: () => Promise<boolean>;
} | null;

export async function forceSpeaker(): Promise<boolean> {
  if (!NativeModule?.forceSpeaker) {
    return false;
  }
  try {
    return await NativeModule.forceSpeaker();
  } catch {
    return false;
  }
}
