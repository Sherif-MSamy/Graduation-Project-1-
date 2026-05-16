import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os

# Ensure directory exists
os.makedirs('Theoretical/Charts/2nd', exist_ok=True)

# 1. Project Evolution Roadmap (Timeline/Milestones)
phases = ['Prototype V0.5\n(Current)', 'V1.0 (Optimization)', 'V2.0 (Bidirectional)', 'V3.0 (Commercial)']
features = [
    'RPi Zero 2 W\nWhisper Base (Local)\nOLED Display\n2-Mic Array',
    'Jetson Orin Nano\nFine-tuned Small\nLightweight CRNs\nThermal Heat-sink',
    'Integrated Camera\nMediaPipe SLR\nTTS Voice Module\nWaveguide Optics',
    'Custom PCB\nCloud Sync\nGlobal Dialect Support\nSlim Form Factor'
]

plt.figure(figsize=(12, 7))
plt.scatter(range(len(phases)), [1]*len(phases), s=500, c=['#4CAF50', '#2196F3', '#FF9800', '#F44336'], zorder=3)
plt.plot(range(len(phases)), [1]*len(phases), linestyle='-', color='gray', zorder=1)

for i, (p, f) in enumerate(zip(phases, features)):
    plt.annotate(p, (i, 1.05), ha='center', fontweight='bold', fontsize=12)
    plt.annotate(f, (i, 0.7), ha='center', fontsize=9, bbox=dict(boxstyle='round,pad=0.5', fc='white', ec='gray', alpha=0.8))

plt.ylim(0.5, 1.3)
plt.axis('off')
plt.title('Strategic Evolution Roadmap of the Deaf-Mute Assistance Device', fontsize=14, pad=20)
plt.tight_layout()
plt.savefig('Theoretical/Charts/2nd/future_roadmap.png')
plt.close()

print("Future roadmap chart generated.")
