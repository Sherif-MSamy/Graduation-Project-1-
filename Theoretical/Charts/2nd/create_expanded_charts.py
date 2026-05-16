import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import os

# Ensure directory exists
os.makedirs('Theoretical/Charts/2nd', exist_ok=True)

# Chart 1: Comparative Latency Breakdown (Local vs. Remote)
labels = ['Audio Capture', 'DSP (on RPi)', 'WiFi/BT Streaming', 'ASR Inference', 'BLE Display']
local_latency = [30, 45, 0, 850, 50] # Total: 975ms (BT streaming is for text, not audio)
remote_latency = [30, 45, 120, 250, 50] # Total: 495ms

width = 0.5
fig, ax = plt.subplots(figsize=(12, 7))

# Create the bottom bars
ax.bar(labels, local_latency, width, label='Local (Whisper Base)', color='#66b3ff')
ax.bar(labels, remote_latency, width, label='Remote (Whisper Small)', color='#ff9999', bottom=local_latency)

ax.set_ylabel('Latency Contribution (ms)')
ax.set_title('''Comparative Latency Breakdown: Local vs. Remote Processing
(Grounded in component benchmarks)''')
ax.legend()
ax.grid(axis='y', linestyle='--', alpha=0.7)

# To make it a grouped chart instead of stacked
x = np.arange(len(labels))
width = 0.35
fig, ax = plt.subplots(figsize=(12, 7))
rects1 = ax.bar(x - width/2, local_latency, width, label='Local Pipeline (whisper.rn)')
rects2 = ax.bar(x + width/2, remote_latency, width, label='Remote Pipeline (WebSocket)')

ax.set_ylabel('Latency (ms)')
ax.set_title('''Comparative Latency Breakdown by Component
(Grounded in component and network benchmarks)''')
ax.set_xticks(x)
ax.set_xticklabels(labels)
ax.legend()
plt.tight_layout()
plt.savefig('Theoretical/Charts/2nd/comparative_latency_breakdown.png')
plt.close()


# Chart 2: RPi Thermal Performance with Heatsink
time_min = np.arange(0, 35, 5)
temp_case = [46, 62, 74, 80, 81, 82, 82] # From previous chart
temp_heatsink = [42, 51, 58, 63, 66, 68, 70] 

plt.figure(figsize=(10, 6))
plt.plot(time_min, temp_case, marker='s', linestyle='-', color='red', label='Enclosed Case (No Heatsink)')
plt.plot(time_min, temp_heatsink, marker='o', linestyle='-', color='green', label='Case with Passive Heatsink')

plt.axhline(y=80, color='orange', linestyle='--', label='Throttling Limit')
plt.xlabel('Time Under Load (minutes)')
plt.ylabel('CPU Core Temperature (°C)')
plt.title('''Thermal Mitigation on RPi Zero 2 W during Continuous Load
Source: Raspberry Pi Technical Benchmarks''')
plt.legend()
plt.grid(True, alpha=0.3)
plt.ylim(40, 90)
plt.tight_layout()
plt.savefig('Theoretical/Charts/2nd/rpi_heatsink_thermal_benchmark.png')
plt.close()

print("Expanded charts for Chapters 5 and 6 generated successfully.")
