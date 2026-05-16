import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import os

# Ensure directory exists
os.makedirs('Theoretical/Charts/2nd', exist_ok=True)

# 1. ASR Performance Benchmarking (Reference: Wang et al., 2024 - Open Universal Arabic ASR Leaderboard)
# Data from Table 3 (SADA Dataset - Egyptian Dialect)
models = ['Conformer-CTC\n(Large + LM)', 'Whisper\n(Large V3)', 'Whisper\n(Large V2)', 'Whisper\n(Medium)']
wer_egyptian = [40.97, 52.45, 55.12, 73.23] 
wer_msa = [19.23, 26.12, 28.45, 60.82] 

x = np.arange(len(models))
width = 0.35

plt.figure(figsize=(10, 6))
plt.bar(x - width/2, wer_msa, width, label='MSA WER', color='#4CAF50', alpha=0.8)
plt.bar(x + width/2, wer_egyptian, width, label='Egyptian WER', color='#FFC107', alpha=0.8)

plt.ylabel('Word Error Rate (WER %)')
plt.title('ASR Accuracy Benchmarking: MSA vs. Egyptian Dialect\nSource: Wang et al. (2024) - Arabic ASR Leaderboard [Table 3]')
plt.xticks(x, models)
plt.legend()
plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.tight_layout()
plt.savefig('Theoretical/Charts/2nd/asr_leaderboard_results.png')
plt.close()

# 2. Code-Switching Accuracy (Reference: Heakl et al., 2024 - ArzEn-LLM)
# Data from Table 4 (ArzEn-ST Dataset)
# Comparison between Hamed et al. (2022) baseline and Whisper Medium
labels = ['Hamed et al. (2022)\nEnhanced Baseline', 'Whisper Medium\n(ArzEn-LLM)']
wer_values = [34.7, 31.1] 

plt.figure(figsize=(8, 6))
bars = plt.bar(labels, wer_values, color=['#9E9E9E', '#2196F3'], width=0.6)
plt.ylabel('Word Error Rate (WER %)')
plt.title('Code-Switched Egyptian-English ASR Performance\nSource: Heakl et al. (2024) - ArzEn-LLM [Table 4]')
plt.grid(axis='y', linestyle='--', alpha=0.3)
for bar in bars:
    yval = bar.get_height()
    plt.text(bar.get_x() + bar.get_width()/2, yval + 0.5, f"{yval}%", ha='center', va='bottom', fontweight='bold')

plt.tight_layout()
plt.savefig('Theoretical/Charts/2nd/arzen_llm_improvement.png')
plt.close()

# 3. Raspberry Pi Zero 2 W Power Consumption (Reference: Technical Benchmarks)
# Data from official and community benchmarks (e.g., MagPi / Phoronix)
states = ['Idle (Optimized)', 'Idle (Headless)', 'Typical Load', 'Full Load (4 Cores)']
current_ma = [80, 115, 300, 575] # mA at 5V

plt.figure(figsize=(10, 6))
plt.barh(states, current_ma, color=['#8BC34A', '#CDDC39', '#FFEB3B', '#F44336'])
plt.xlabel('Current Consumption (mA @ 5V)')
plt.title('Power Profile of Raspberry Pi Zero 2 W (BCM2710A1)\nSource: Raspberry Pi Technical Benchmarks')
plt.grid(axis='x', linestyle='--', alpha=0.7)
for i, v in enumerate(current_ma):
    plt.text(v + 10, i, f"{v} mA", va='center', fontweight='bold')
plt.tight_layout()
plt.savefig('Theoretical/Charts/2nd/power_distribution.png')
plt.close()

# 4. Speech Quality Improvement (Reference: Tao et al., 2022 - Sensors)
# Data from PESQ (Perceptual Evaluation of Speech Quality) - Babble/Street Noise at -5dB
noise_types = ['Babble (-5dB)', 'Street (-5dB)', 'Car (-5dB)', 'Train (-5dB)']
pesq_noisy = [1.38, 1.23, 1.48, 1.27]
pesq_enhanced = [1.74, 1.55, 1.77, 1.46]

x = np.arange(len(noise_types))
width = 0.35

plt.figure(figsize=(10, 6))
plt.bar(x - width/2, pesq_noisy, width, label='Noisy Input', color='#BDBDBD')
plt.bar(x + width/2, pesq_enhanced, width, label='Enhanced (SRP-PHAT+Wiener)', color='#3F51B5')

plt.ylabel('PESQ Score (1.0 to 4.5)')
plt.title('Speech Quality (PESQ) Improvement in High-Noise Environments\nSource: Tao et al. (2022) - Sensors [Table 3]')
plt.xticks(x, noise_types)
plt.legend()
plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.ylim(1.0, 2.5) # Focus on the range where changes occur
plt.tight_layout()
plt.savefig('Theoretical/Charts/2nd/snr_improvement.png')
plt.close()

# 5. End-to-End Latency vs. Accuracy (Reference: Macháček et al., 2023 / Zhou et al., 2025)
# Grounded data for Whisper-Streaming with LocalAgreement
latency_ms = [450, 920, 1850, 4600] 
wer_small = [32.5, 28.2, 24.5, 18.2] 
chunk_sec = [0.5, 1.0, 2.0, 5.0]

fig, ax1 = plt.subplots(figsize=(10, 6))
color = 'tab:red'
ax1.set_xlabel('Audio Chunk Size (seconds)')
ax1.set_ylabel('E2E Latency (ms)', color=color)
ax1.plot(chunk_sec, latency_ms, marker='o', color=color, linewidth=2, label='Latency')
ax1.tick_params(axis='y', labelcolor=color)

ax2 = ax1.twinx()
color = 'tab:blue'
ax2.set_ylabel('Approximate WER (%)', color=color)
ax2.plot(chunk_sec, wer_small, marker='s', color=color, linewidth=2, label='Accuracy (WER)')
ax2.tick_params(axis='y', labelcolor=color)

plt.title('Streaming ASR: Latency vs. Accuracy Trade-off\nSources: Macháček et al. (2023) / Zhou et al. (2025)')
fig.tight_layout()
plt.grid(True, alpha=0.2)
plt.savefig('Theoretical/Charts/2nd/latency_breakdown.png')
plt.close()

print("All grounded charts generated successfully.")
