import React, { useState, useMemo } from "react";
import { StyleSheet, View, Text, Pressable, ScrollView } from "react-native";
import { useRouter } from "expo-router";
import { BackIcon } from '../components/Icons';
import { useTheme } from '../context/ThemeContext';

interface Section {
  titleAr: string;
  titleEn: string;
  contentAr: string;
  contentEn: string;
}

type Lang = 'en' | 'ar';

const sections: Section[] = [
  {
    titleAr: "نظرة عامة",
    titleEn: "Overview",
    contentAr: `Deaf Mute Assistance Device هو نظام متكامل لتحويل الكلام إلى نص في الوقت الفعلي. يهدف التطبيق إلى مساعدة الأشخاص ذوي الإعاقات السمعية والنطقية على التواصل بسهولة عن طريق تحويل الكلام المنطوق إلى نص مكتوب يُعرض فوراً على شاشة الهاتف أو على نظارات العرض الذكية المتصلة.

المميزات الرئيسية:
• تحويل الكلام إلى نص بدقة عالية باستخدام نماذج Whisper
• دعم المعالجة المحلية على الجهاز (بدون إنترنت) أو المعالجة السحابية
• عرض النص المباشر على نظارات ذكية عبر البلوتوث
• دعم اللغتين العربية والإنجليزية
• واجهة مستخدم سهلة مع وضع مظلم مدمج`,
    contentEn: `Deaf Mute Assistance Device is a real-time speech-to-text system that converts spoken language into written text instantly. The app helps people with hearing and speech impairments communicate easily by displaying transcribed text on the phone screen or on connected smart glasses.

Key Features:
• High-accuracy speech-to-text using Whisper AI models
• On-device processing (offline) or cloud-based processing
• Real-time text display on smart glasses via Bluetooth
• Arabic and English language support
• User-friendly interface with built-in dark mode`,
  },
  {
    titleAr: "بداية سريعة",
    titleEn: "Quick Start",
    contentAr: `1. الشاشة الرئيسية:
   • اختر "المعالجة المحلية" لاستخدام النماذج المثبتة على الهاتف.
   • اختر "المعالجة السحابية" للاتصال بخادم خارجي.

2. إعداد المعالجة السحابية:
   • اختر "Cloud API" للاتصال بواجهة برمجية سحابية.
   • اختر "Local IP" للاتصال بسيرفر على شبكتك المحلية.
   • أدخل عنوان الخادم وانقر "Check" للتحقق من الاتصال.

3. اختيار النموذج المحلي:
   • من الشاشة الرئيسية، انقر على القائمة المنسدلة واختر النموذج.
   • إذا لم تجد نماذج، اذهب إلى الإعدادات ← إدارة النماذج لتحميل نموذج.

4. بدء النسخ:
   • بعد تجهيز المحرك، انقر "Start Transcription".
   • سيبدأ النسخ التلقائي فور تجهيز النموذج أو الاتصال بالخادم.

5. إعدادات إضافية:
   • اذهب إلى شاشة الإعدادات لتعديل السطوع، حجم الخط، حساسية الميكروفون، وإدارة النماذج.`,
    contentEn: `1. Home Screen:
   • Select "Local Engine" to use models installed on your phone.
   • Select "Cloud Bridge" to connect to an external server.

2. Cloud Processing Setup:
   • Choose "Cloud API" to connect to a cloud API endpoint.
   • Choose "Local IP" to connect to a server on your local network.
   • Enter the server address and click "Check" to verify connectivity.

3. Local Model Selection:
   • From the home screen, open the dropdown and select a model.
   • If no models appear, go to Settings → Model Management to download one.

4. Start Transcription:
   • Once the engine is ready, tap "Start Transcription".
   • Recording starts automatically once the model or server is ready.

5. Additional Settings:
   • Go to the Settings screen to adjust brightness, font size, microphone sensitivity, and manage models.`,
  },
  {
    titleAr: "محرك النسخ",
    titleEn: "Transcription Engine",
    contentAr: `يدعم التطبيق وضعين رئيسيين للنسخ:

• المعالجة المحلية (Local Engine):
  - يعمل بالكامل على هاتفك بدون اتصال بالإنترنت.
  - يستخدم نماذج Whisper.cpp (Tiny, Base, Small).
  - يحافظ على خصوصية بياناتك حيث لا تغادر جهازك.
  - مناسب للاستخدام اليومي والمواقف البسيطة.

• المعالجة السحابية (Cloud Bridge):
  - يتصل بخادم خارجي للحصول على دقة أفضل.
  - وضعان للاتصال:
    • Cloud API: يتصل بواجهة API سحابية (مثل ngrok).
    • Local IP: يتصل بسيرفر Whisper على شبكتك المحلية.
  - مناسب للمواقف التي تحتاج دقة عالية.

اللغة:
• يدعم التطبيق اللغة العربية والإنجليزية.
• اختر اللغة المفضلة من إعدادات النسخ أو من الشاشة الرئيسية.`,
    contentEn: `The app supports two main transcription modes:

• Local Engine:
  - Runs entirely on your phone with no internet required.
  - Uses Whisper.cpp models (Tiny, Base, Small).
  - Your data stays on-device, ensuring privacy.
  - Best for everyday use and simple scenarios.

• Cloud Bridge:
  - Connects to an external server for higher accuracy.
  - Two connection types:
    • Cloud API: connects to a remote API endpoint (e.g., ngrok).
    • Local IP: connects to a Whisper server on your local network.
  - Best for scenarios requiring high accuracy.

Language:
• Supports Arabic and English.
• Select your preferred language from the transcription settings or home screen.`,
  },
  {
    titleAr: "الاتصال بالنظارات الذكية",
    titleEn: "Connecting to Smart Glasses",
    contentAr: `من شاشة الإعدادات، يمكنك ربط التطبيق بالنظارات الذكية بطريقتين:

• نص (Phone → Glasses) - BLE:
  - يستخدم تقنية Bluetooth Low Energy.
  - ينقل النص المنسخ مباشرة إلى شاشة النظارات.
  - استهلاك منخفض للبطارية.

• صوت (Glasses → Phone) - Bluetooth Classic:
  - يستقبل الصوت من ميكروفون النظارات.
  - يعالج الصوت ويحوله إلى نص.
  - يتطلب إقران Bluetooth عادي.

خطوات الاتصال:
1. اذهب إلى الإعدادات ← قسم الاتصال.
2. انقر "Scan" للبحث عن الأجهزة القريبة.
3. اختر نظارتك من القائمة.
4. انتظر حتى يظهر "Connected" في شريط الحالة.

بعد الاتصال، ستظهر نقطة خضراء في الشاشة الرئيسية تشير إلى نجاح الاتصال.`,
    contentEn: `From the Settings screen, you can connect the app to smart glasses in two ways:

• Text (Phone → Glasses) - BLE:
  - Uses Bluetooth Low Energy technology.
  - Streams transcribed text directly to the glasses display.
  - Low battery consumption.

• Audio (Glasses → Phone) - Bluetooth Classic:
  - Receives audio from the glasses microphone.
  - Processes audio and converts it to text.
  - Requires standard Bluetooth pairing.

Connection Steps:
1. Go to Settings → Connection section.
2. Tap "Scan" to search for nearby devices.
3. Select your glasses from the list.
4. Wait until "Connected" appears in the status bar.

Once connected, a green dot appears on the home screen indicating a successful connection.`,
  },
  {
    titleAr: "التحكم في العرض",
    titleEn: "Display Control",
    contentAr: `يمكنك التحكم في كيفية ظهور النص على النظارات الذكية من خلال الإعدادات:

• السطوع (Brightness):
  - استخدم شريط التمرير لضبط إضاءة شاشة النظارات.
  - المدى: 0% إلى 100%.
  - يتم إرسال التغيير فوراً إلى النظارات عبر البلوتوث.
  - القيمة الافتراضية: 60%.

• حجم الخط (Font Size):
  - ضبط حجم النص المعروض على النظارات.
  - المدى: 1 (صغير) إلى 5 (كبير).
  - اختر الحجم المناسب لرؤيتك.
  - القيمة الافتراضية: 3.

نصائح:
• ابدأ بقيم متوسطة ثم عدّل حسب راحتك.
• في الإضاءة القوية، زد السطوع لرؤية أوضح.`,
    contentEn: `You can control how text appears on the smart glasses through Settings:

• Brightness:
  - Use the slider to adjust the glasses display brightness.
  - Range: 0% to 100%.
  - Changes are sent immediately via Bluetooth.
  - Default value: 60%.

• Font Size:
  - Adjust the size of text displayed on the glasses.
  - Range: 1 (small) to 5 (large).
  - Choose the size that suits your vision.
  - Default value: 3.

Tips:
• Start with medium values and adjust to your comfort.
• In bright environments, increase brightness for better visibility.`,
  },
  {
    titleAr: "حساسية الميكروفون",
    titleEn: "Microphone Sensitivity",
    contentAr: `يمكنك ضبط حساسية الميكروفون حسب البيئة المحيطة:

• منخفضة (0-30%):
  - تقلل التقاط الضوضاء المحيطة والكلمات العشوائية.
  - مناسبة للأماكن الهادئة والقريبة.
  - قد تفوت بعض الكلمات الخافتة.

• متوسطة (35-65%) - الإعداد الافتراضي:
  - توازن بين دقة التقاط الكلام وتجنب الضوضاء.
  - مناسب لمعظم المواقف اليومية.

• عالية (70-100%):
  - تلتقط حتى الأصوات الخافتة والهمس.
  - مناسبة للأماكن المزعجة أو المتحدث البعيد.
  - قد تلتقط ضوضاء خلفية أكثر.

نصيحة: ابدأ بالإعداد المتوسط (50%) ثم زد أو قلّل حسب احتياجك.`,
    contentEn: `Adjust the microphone sensitivity based on your environment:

• Low (0-30%):
  - Reduces background noise and random speech pickup.
  - Suitable for quiet environments and close speakers.
  - May miss faint speech.

• Medium (35-65%) - Default:
  - Balances speech capture accuracy and noise rejection.
  - Suitable for most everyday situations.

• High (70-100%):
  - Captures faint sounds and whispers.
  - Suitable for noisy environments or distant speakers.
  - May pick up more background noise.

Tip: Start at the medium setting (50%) and adjust up or down based on your needs.`,
  },
  {
    titleAr: "إدارة النماذج",
    titleEn: "Model Management",
    contentAr: `في قسم إدارة النماذج (الإعدادات ← النماذج)، يمكنك:

• تحميل النماذج:
  - Tiny (75 MB): سريع ومناسب للأجهزة الأقل قدرة.
  - Base (145 MB): توازن بين السرعة والدقة (موصى به).
  - Small (480 MB): أدق نموذج، مناسب للأجهزة القوية.

• خيارات كل نموذج:
  - English Only: نسخة إنجليزية فقط (أصغر حجماً).
  - Multilingual: يدعم العربية والإنجليزية (أكبر حجماً).
  - Standard: الجودة الكاملة.
  - Q5 / Q8: ضغط بنسبة 38-55% مع فقدان بسيط في الجودة.

• إدارة:
  - حذف النماذج غير المستخدمة لتوفير مساحة التخزين.
  - اختيار النموذج النشط من الشاشة الرئيسية.
  - متابعة تقدم التحميل من شريط الإشعارات.

ملاحظة: تحتاج اتصال إنترنت لتحميل النماذج.`,
    contentEn: `In the Model Management section (Settings → Models), you can:

• Download Models:
  - Tiny (75 MB): Fast, suitable for lower-end devices.
  - Base (145 MB): Balance of speed and accuracy (recommended).
  - Small (480 MB): Most accurate, suitable for powerful devices.

• Model Options:
  - English Only: Smaller file size, English-only transcription.
  - Multilingual: Supports Arabic and English, larger file size.
  - Standard: Full quality.
  - Q5 / Q8: Compression at 38-55% with minimal quality loss.

• Management:
  - Delete unused models to free storage space.
  - Select the active model from the home screen.
  - Monitor download progress from the notification bar.

Note: An internet connection is required to download models.`,
  },
  {
    titleAr: "الوضع المظلم",
    titleEn: "Dark Mode",
    contentAr: `يدعم التطبيق الوضع المظلم بالكامل لتجربة استخدام مريحة:

• اتباع إعدادات النظام:
  - يتحول التطبيق تلقائياً إلى الوضع المظلم عند تفعيله في إعدادات هاتفك.
  - الخيار الافتراضي.

• التبديل اليدوي:
  - من الإعدادات ← المظهر.
  - يمكنك تشغيل أو إيقاف الوضع المظلم يدوياً.

• شاشة البداية:
  - تبقى دائماً في الوضع المظلم بغض النظر عن الإعدادات.

الوضع المظلم يقلل إجهاد العين ويوفر طاقة البطارية في الشاشات OLED.`,
    contentEn: `The app fully supports dark mode for a comfortable experience:

• Follow System Settings:
  - The app automatically switches to dark mode when enabled in your phone settings.
  - Default option.

• Manual Toggle:
  - From Settings → Appearance.
  - Turn dark mode on or off manually.

• Splash Screen:
  - Always displays in dark mode regardless of settings.

Dark mode reduces eye strain and saves battery on OLED screens.`,
  },
  {
    titleAr: "استكشاف الأخطاء وإصلاحها",
    titleEn: "Troubleshooting",
    contentAr: `• النظارات لا تظهر في قائمة Scan:
  - تأكد من تشغيل البلوتوث في هاتفك.
  - تأكد من أن النظارات في وضع الاقتران.
  - حاول الاقتراب أكثر من النظارات.

• الفشل في الاتصال بالخادم السحابي:
  - تأكد من صحة عنوان الخادم والمنفذ.
  - تأكد من أن الخادم يعمل على نفس الشبكة.
  - جرب إعادة تشغيل الخادم.

• النموذج لا يحمل:
  - تأكد من اتصالك بالإنترنت.
  - تحقق من وجود مساحة تخزين كافية.
  - جرب إعادة تشغيل التطبيق.

• النص لا يظهر على النظارات:
  - تأكد من اتصال BLE نشط (النقطة الخضراء).
  - أعد الاتصال من شاشة الإعدادات.
  - تحقق من إعدادات السطوع وحجم الخط.

• الصوت غير واضح أو منخفض:
  - زد حساسية الميكروفون في الإعدادات.
  - تأكد من أن الميكروفون غير مغطى.
  - جرب استخدام ميكروفون مختلف.

للدعم الفني، يرجى الاتصال بفريق التطوير.`,
    contentEn: `• Glasses not appearing in Scan list:
  - Make sure Bluetooth is enabled on your phone.
  - Ensure the glasses are in pairing mode.
  - Try moving closer to the glasses.

• Cloud server connection failed:
  - Verify the server address and port are correct.
  - Ensure the server is running on the same network.
  - Try restarting the server.

• Model download stuck:
  - Check your internet connection.
  - Ensure you have enough storage space.
  - Try restarting the app.

• Text not showing on glasses:
  - Verify BLE connection is active (green dot).
  - Reconnect from the Settings screen.
  - Check brightness and font size settings.

• Audio unclear or too quiet:
  - Increase microphone sensitivity in Settings.
  - Make sure the microphone is not covered.
  - Try using a different microphone source.

For technical support, please contact the development team.`,
  },
];

export default function UserGuide() {
  const router = useRouter();
  const { colors } = useTheme();
  const styles = useMemo(() => getStyles(colors), [colors]);
  const [lang, setLang] = useState<Lang>('en');
  const isAr = lang === 'ar';

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Pressable onPress={() => router.back()} style={styles.backButton}>
          <BackIcon width={22} height={22} color={colors.text} />
        </Pressable>
        <View style={styles.headerTitleWrapper}>
          <Text style={styles.headerTitle}>{isAr ? 'دليل المستخدم' : 'User Guide'}</Text>
        </View>
        <Pressable
          onPress={() => setLang(isAr ? 'en' : 'ar')}
          style={[styles.langToggle, isAr && styles.langToggleActive]}
        >
          <Text style={[styles.langToggleText, isAr && styles.langToggleTextActive]}>
            {isAr ? 'EN' : 'AR'}
          </Text>
        </Pressable>
      </View>

      <ScrollView style={{ flex: 1 }} contentContainerStyle={styles.scrollContent} showsVerticalScrollIndicator={false}>
        {sections.map((section, index) => (
          <View key={index} style={styles.section}>
            <Text style={styles.sectionLabel}>{isAr ? section.titleAr : section.titleEn.toUpperCase()}</Text>
            <View style={styles.card}>
              <Text style={[styles.sectionText, isAr && styles.sectionTextAr]}>
                {isAr ? section.contentAr : section.contentEn}
              </Text>
            </View>
          </View>
        ))}

        <View style={styles.footer}>
          <Pressable
            onPress={() => router.replace('/' as any)}
            style={styles.primaryButton}
          >
            <Text style={styles.primaryButtonText}>{isAr ? 'العودة إلى الشاشة الرئيسية' : 'Back to Home'}</Text>
          </Pressable>
          <Text style={styles.versionText}>Deaf Mute Assistance Device v0.5.0</Text>
        </View>
      </ScrollView>
    </View>
  );
}

const getStyles = (colors: ReturnType<typeof useTheme>['colors']) => StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.background,
    paddingTop: 60,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 24,
    marginBottom: 20,
  },
  backButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: colors.card,
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 1,
    borderColor: colors.border,
    marginRight: 16,
  },
  headerTitleWrapper: {
    flex: 1,
  },
  headerTitle: {
    fontSize: 22,
    fontWeight: "800",
    color: colors.text,
    letterSpacing: -0.5,
  },
  langToggle: {
    width: 48,
    height: 32,
    borderRadius: 8,
    backgroundColor: colors.card,
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 1,
    borderColor: colors.border,
  },
  langToggleActive: {
    backgroundColor: colors.text,
    borderColor: colors.text,
  },
  langToggleText: {
    fontSize: 13,
    fontWeight: "800",
    color: colors.textSecondary,
  },
  langToggleTextActive: {
    color: colors.card,
  },
  scrollContent: {
    paddingHorizontal: 20,
    paddingBottom: 40,
  },
  section: {
    marginBottom: 24,
  },
  sectionLabel: {
    fontSize: 13,
    fontWeight: "800",
    color: colors.textSecondary,
    marginBottom: 8,
    marginHorizontal: 4,
    letterSpacing: 0.5,
  },
  card: {
    width: "100%",
    borderRadius: 16,
    backgroundColor: colors.card,
    padding: 18,
    borderWidth: 1,
    borderColor: colors.border,
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.03,
    shadowRadius: 8,
    elevation: 2,
  },
  sectionText: {
    fontSize: 14,
    color: colors.textSecondary,
    lineHeight: 22,
    fontWeight: "500",
  },
  sectionTextAr: {
    lineHeight: 26,
    textAlign: 'right',
  },
  footer: {
    marginTop: 20,
    paddingHorizontal: 10,
    alignItems: 'center',
    gap: 16,
  },
  primaryButton: {
    width: "100%",
    height: 58,
    borderRadius: 14,
    backgroundColor: colors.text,
    justifyContent: "center",
    alignItems: "center",
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.1,
    shadowRadius: 10,
    elevation: 4,
  },
  primaryButtonText: {
    color: colors.card,
    fontWeight: "800",
    fontSize: 16,
  },
  versionText: {
    fontSize: 12,
    fontWeight: "600",
    color: colors.textTertiary,
    marginBottom: 20,
  },
});
