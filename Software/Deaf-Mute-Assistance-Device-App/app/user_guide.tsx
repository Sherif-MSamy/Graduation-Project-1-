import React, { useMemo } from "react";
import { StyleSheet, View, Text, Pressable, ScrollView } from "react-native";
import { useRouter } from "expo-router";
import { BackIcon } from '../components/Icons';
import { useTheme } from '../context/ThemeContext';

export default function UserGuide() {
  const router = useRouter();
  const { colors } = useTheme();
  const styles = useMemo(() => getStyles(colors), [colors]);

  const sections = [
    {
      title: "مقدمة",
      content: "تطبيق Deaf Mute Assistance Device هو نظام نسخ صوتي متطور يحول الكلام البشري إلى نص مكتوب في الوقت الفعلي. يدعم التطبيق وضعين رئيسيين: المعالجة المحلية على الجهاز باستخدام نماذج ذكاء اصطناعي متطورة، والمعالجة السحابية عبر الخوادم البعيدة للحصول على دقة فائقة. يمكن ربط التطبيق بنظارات العرض الذكية عبر البلوتوث لعرض النص المنسخ مباشرة أمام عينيك."
    },
    {
      title: "محرك النسخ",
      content: "• الوضع المحلي: يستخدم نماذج Whisper فائقة الكفاءة (Tiny, Base, Small) والتي تعمل بالكامل على هاتفك بدون الحاجة إلى اتصال بالإنترنت. يمكنك تحميل هذه النماذج من قسم إدارة النماذج في الإعدادات.\n\n• الوضع السحابي: يتصل بخادم Whisper عن بُعد للحصول على دقة أفضل وسرعة فائقة من خلال الاستفادة من معالجات رسومية قوية. يدعم الاتصال عبر API السحابي أو عبر عنوان IP محلي للشبكة.\n\n• اللغة: يدعم التطبيق اللغة العربية والإنجليزية. يمكنك التبديل بينهما من إعدادات النسخ."
    },
    {
      title: "الاتصال بالنظارات",
      content: "من خلال شاشة الإعدادات، يمكنك الاتصال بنظارات العرض الذكية بطريقتين:\n\n• نص (Phone → Glasses): عبر تقنية BLE لنقل النص المنسخ إلى النظارات في الوقت الفعلي.\n\n• صوت (Glasses → Phone): عبر تقنية Bluetooth Classic لاستقبال الصوت من ميكروفون النظارات ومعالجته.\n\nبعد الاتصال، سيظهر شريط حالة الاتصال في الشاشة الرئيسية مع إمكانية إدارة الاتصال من الإعدادات."
    },
    {
      title: "التحكم في العرض",
      content: "يمكنك ضبط تجربة العرض على النظارات الذكية من خلال قسم التحكم في العرض داخل الإعدادات:\n\n• السطوع: تحكم في درجة إضاءة الشاشة باستخدام شريط التمرير.\n\n• حجم الخط: ضبط حجم النص المعروض ليناسب رؤيتك.\n\nيتم إرسال التغييرات فوراً إلى النظارات الذكية عبر البلوتوث."
    },
    {
      title: "حساسية الصوت",
      content: "يمكنك ضبط حساسية الميكروفون من خلال شريط التمرير في إعدادات النسخ:\n\n• الحساسية المنخفضة (0-30%): تقلل من التقاط الضوضاء المحيطة والكلمات العشوائية، مناسبة للأماكن الهادئة.\n\n• الحساسية المتوسطة (35-65%): توازن بين التقاط الكلام بدقة وتجنب الضوضاء، الإعداد الافتراضي.\n\n• الحساسية العالية (70-100%): تلتقط حتى الأصوات الخافتة والهمس، مناسبة للأماكن المزعجة أو عندما يكون المتحدث بعيداً."
    },
    {
      title: "إدارة النماذج",
      content: "في قسم النماذج بالإعدادات، يمكنك:\n\n• تحميل نماذج Whisper بأحجام مختلفة: Tiny (75 MB)، Base (145 MB)، Small (480 MB).\n\n• اختيار نسخة English Only للغة الإنجليزية أو Multilingual للغات المتعددة.\n\n• اختيار مستوى الضغط: Standard للجودة الكاملة، Q5 أو Q8 لتقليل حجم النموذج.\n\n• حذف النماذج غير المستخدمة لتوفير مساحة التخزين.\n\n• تحديد النموذج النشط من الشاشة الرئيسية."
    },
    {
      title: "الوضع المظلم",
      content: "يدعم التطبيق الوضع المظلم بشكل كامل. يمكنك:\n\n• اتباع إعدادات النظام: يتحول التطبيق تلقائياً إلى الوضع المظلم عند تفعيله في إعدادات هاتفك.\n\n• التبديل اليدوي: من قسم المظهر في الإعدادات، يمكنك تشغيل أو إيقاف الوضع المظلم يدوياً.\n\nشاشة البداية (Splash Screen) تبقى دائماً في الوضع المظلم."
    }
  ];

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Pressable onPress={() => router.back()} style={styles.backButton}>
          <BackIcon width={22} height={22} color={colors.text} />
        </Pressable>
        <Text style={styles.headerTitle}>دليل المستخدم</Text>
      </View>

      <ScrollView style={{ flex: 1 }} contentContainerStyle={styles.scrollContent} showsVerticalScrollIndicator={false}>
        {sections.map((section, index) => (
          <View key={index} style={styles.section}>
            <Text style={styles.sectionLabel}>{section.title.toUpperCase()}</Text>
            <View style={styles.card}>
              <Text style={styles.sectionText}>{section.content}</Text>
            </View>
          </View>
        ))}
        
        <View style={styles.footer}>
          <Pressable 
            onPress={() => router.replace('/' as any)}
            style={styles.primaryButton}
          >
            <Text style={styles.primaryButtonText}>العودة إلى الشاشة الرئيسية</Text>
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
  headerTitle: {
    fontSize: 24,
    fontWeight: "800",
    color: colors.text,
    letterSpacing: -0.5,
    textAlign: 'right',
    writingDirection: 'rtl',
  },
  scrollContent: {
    paddingHorizontal: 20,
    paddingBottom: 40,
  },
  section: {
    marginBottom: 24,
  },
  sectionLabel: {
    fontSize: 11,
    fontWeight: "800",
    color: colors.textSecondary,
    marginBottom: 8,
    marginRight: 4,
    letterSpacing: 1,
    textAlign: 'right',
    writingDirection: 'rtl',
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
    fontSize: 15,
    color: colors.textSecondary,
    lineHeight: 28,
    fontWeight: "500",
    textAlign: 'right',
    writingDirection: 'rtl',
  },
  footer: {
    marginTop: 20,
    paddingHorizontal: 10,
    alignItems: 'center',
    gap: 16,
  },
  primaryButton: {
    width: "100%",
    height: 54,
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
