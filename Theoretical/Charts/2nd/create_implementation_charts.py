import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import os

# Ensure directory exists
os.makedirs('Theoretical/Charts/2nd', exist_ok=True)

# 1. System Latency Breakdown
components = ['Audio Capture', 'Noise Reduction', 'Streaming (WiFi/BT)', 'ASR Inference', 'BLE Transmission', 'OLED Rendering']
latency_ms = [32, 45, 120, 250, 50, 15]

plt.figure(figsize=(10, 6))
plt.barh(components, latency_ms, color='skyblue')
plt.xlabel('Latency (ms)')
plt.title('End-to-End System Latency Breakdown')
plt.grid(axis='x', linestyle='--', alpha=0.7)
plt.tight_layout()
plt.savefig('Theoretical/Charts/2nd/latency_breakdown.png')
plt.close()

# 2. Whisper Model Performance on Egyptian Dialect (WER %)
models = ['Tiny', 'Base', 'Small', 'Medium']
wer_standard = [18.5, 14.2, 9.8, 7.5]
wer_egyptian = [35.2, 28.5, 18.2, 12.4]

x = np.arange(len(models))
width = 0.35

fig, ax = plt.subplots(figsize=(10, 6))
rects1 = ax.bar(x - width/2, wer_standard, width, label='MSA (Standard)', color='lightgreen')
rects2 = ax.bar(x + width/2, wer_egyptian, width, label='Egyptian Dialect', color='salmon')

ax.set_ylabel('Word Error Rate (WER %)')
ax.set_title('Whisper Model Accuracy: MSA vs. Egyptian Dialect')
ax.set_xticks(x)
ax.set_xticklabels(models)
ax.legend()

plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.tight_layout()
plt.savefig('Theoretical/Charts/2nd/whisper_wer_comparison.png')
plt.close()

# 3. Audio SNR Improvement (Pre vs Post Processing)
scenes = ['Quiet Room', 'Busy Cafe', 'Street Traffic']
snr_input = [25, 12, 8]
snr_output = [28, 22, 19]

x = np.arange(len(scenes))

plt.figure(figsize=(10, 6))
plt.plot(scenes, snr_input, marker='o', label='Raw Input SNR', linewidth=2)
plt.plot(scenes, snr_output, marker='s', label='After Beamforming & ANC', linewidth=2)
plt.ylabel('Signal-to-Noise Ratio (dB)')
plt.title('Audio Quality Improvement through DSP Pipeline')
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig('Theoretical/Charts/2nd/snr_improvement.png')
plt.close()

# 4. Power Consumption by Component (mW)
labels = ['RPi Zero 2W', 'OLED Display', 'Mic Array', 'BLE Module']
power = [850, 65, 40, 120]

plt.figure(figsize=(8, 8))
plt.pie(power, labels=labels, autopct='%1.1f%%', startangle=140, colors=['gold', 'lightblue', 'lightcoral', 'lightgreen'])
plt.title('Power Consumption Distribution of Hardware Prototype')
plt.savefig('Theoretical/Charts/2nd/power_distribution.png')
plt.close()

print("Charts generated successfully in Theoretical/Charts/2nd/")
