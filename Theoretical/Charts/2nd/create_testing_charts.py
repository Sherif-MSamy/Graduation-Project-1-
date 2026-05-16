import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import os

# Ensure directory exists
os.makedirs('Theoretical/Charts/2nd', exist_ok=True)

# 1. Local vs. Remote Latency Comparison
modes = ['Local (Whisper Tiny)', 'Local (Whisper Base)', 'Remote (WebSocket - Small)', 'Remote (WebSocket - Medium)']
latency_values = [350, 850, 420, 680] # ms

plt.figure(figsize=(10, 6))
bars = plt.bar(modes, latency_values, color=['#ff9999','#66b3ff','#99ff99','#ffcc99'])
plt.ylabel('Latency (ms)')
plt.title('End-to-End Latency: Local Inference vs. Remote WebSocket')
plt.grid(axis='y', linestyle='--', alpha=0.7)
for bar in bars:
    yval = bar.get_height()
    plt.text(bar.get_x() + bar.get_width()/2, yval + 10, yval, ha='center', va='bottom')
plt.tight_layout()
plt.savefig('Theoretical/Charts/2nd/local_vs_remote_latency.png')
plt.close()

# 2. BLE Connection Stability (Success Rate vs. Distance)
distance = [1, 2, 3, 5, 7, 10] # meters
success_rate = [100, 99.8, 98.5, 92.0, 75.0, 45.0] # %

plt.figure(figsize=(10, 6))
plt.plot(distance, success_rate, marker='o', linestyle='-', color='purple', linewidth=2)
plt.xlabel('Distance (meters)')
plt.ylabel('BLE Transmission Success Rate (%)')
plt.title('Bluetooth Low Energy Stability Analysis')
plt.grid(True, alpha=0.3)
plt.axhline(y=90, color='r', linestyle='--', label='Usability Threshold')
plt.legend()
plt.tight_layout()
plt.savefig('Theoretical/Charts/2nd/ble_stability.png')
plt.close()

# 3. Code-Switching Accuracy (WER %)
# Comparing Baseline Whisper vs. ArzEn-LLM style Cascaded Correction
categories = ['Standard Arabic', 'English Terms', 'Mixed Code-Switched']
wer_baseline = [15.2, 18.5, 28.4]
wer_cascaded = [12.1, 11.2, 16.8]

x = np.arange(len(categories))
width = 0.35

fig, ax = plt.subplots(figsize=(10, 6))
ax.bar(x - width/2, wer_baseline, width, label='Whisper Zero-shot', color='gray')
ax.bar(x + width/2, wer_cascaded, width, label='Cascaded (Whisper + LLaMA)', color='navy')

ax.set_ylabel('Word Error Rate (WER %)')
ax.set_title('Impact of LLM Correction on Code-Switched Speech')
ax.set_xticks(x)
ax.set_xticklabels(categories)
ax.legend()

plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.tight_layout()
plt.savefig('Theoretical/Charts/2nd/code_switching_accuracy.png')
plt.close()

# 4. Thermal Performance on RPi Zero 2 W
time_min = np.arange(0, 65, 5)
temp_c = [38, 45, 52, 58, 63, 67, 72, 75, 78, 80, 81, 82, 82] # degrees C

plt.figure(figsize=(10, 6))
plt.plot(time_min, temp_c, marker='^', linestyle='-', color='red', label='Core Temperature')
plt.axhline(y=80, color='orange', linestyle='--', label='Soft Throttling Limit')
plt.xlabel('Operation Time (minutes)')
plt.ylabel('Temperature (°C)')
plt.title('Thermal Analysis during Continuous Audio Processing')
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig('Theoretical/Charts/2nd/thermal_analysis.png')
plt.close()

print("Testing charts generated successfully.")
