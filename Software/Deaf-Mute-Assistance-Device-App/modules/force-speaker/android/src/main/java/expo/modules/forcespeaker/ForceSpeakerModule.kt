package expo.modules.forcespeaker

import android.content.Context
import android.media.AudioDeviceInfo
import android.media.AudioManager
import android.os.Build
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition

class ForceSpeakerModule : Module() {
  override fun definition() = ModuleDefinition {
    Name("ForceSpeaker")

    AsyncFunction("forceSpeaker") {
      val context = appContext.reactContext ?: return@AsyncFunction false
      val audioManager = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager

      if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
        val devices = audioManager.availableCommunicationDevices
        for (device in devices) {
          if (device.type == AudioDeviceInfo.TYPE_BUILTIN_SPEAKER) {
            audioManager.setCommunicationDevice(device)
            break
          }
        }
      } else {
        audioManager.mode = AudioManager.MODE_IN_COMMUNICATION
        audioManager.isSpeakerphoneOn = true
        try {
          val setA2dp = AudioManager::class.java.getMethod("setBluetoothA2dpOn", Boolean::class.java)
          setA2dp.invoke(audioManager, false)
        } catch (_: Exception) {}
      }

      return@AsyncFunction true
    }
  }
}
