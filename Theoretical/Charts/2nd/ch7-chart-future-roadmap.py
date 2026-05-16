import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import os

fig, ax = plt.subplots(figsize=(12, 5))
ax.set_xlim(0, 30); ax.set_ylim(0, 5); ax.set_facecolor('#F9F9F9')
ax.set_xlabel('Timeline (Months)', fontsize=11)
ax.set_yticks([0.5, 1.5, 2.5, 3.5, 4.5])
ax.set_yticklabels(['7.2.4 Additional Directions', '7.2.3 LLM Error Correction', '7.2.2 Hardware Miniaturisation', '7.2.1 Bidirectional SLR', ''], fontsize=9)
ax.set_xticks([0, 6, 12, 18, 24, 30])
ax.set_xticklabels(['0', '6', '12', '18', '24', '30+'])
ax.xaxis.grid(True, linestyle='--', alpha=0.5); ax.set_axisbelow(True)

bars = [(0,  12, '#1565C0', 3.0), (3,  15, '#2E7D32', 2.0), (6,  12, '#E65100', 1.0), (12, 18, '#6A1B9A', 0.0)]
colors = ['#1565C0','#2E7D32','#E65100','#6A1B9A']
labels = ['7.2.1 Bidirectional SLR', '7.2.2 Hardware Miniaturisation', '7.2.3 LLM Error Correction', '7.2.4 Additional Directions']

for (start, duration, color, y_base), label in zip(bars, labels):
    ax.broken_barh([(start, duration)], (y_base+0.1, 0.8), facecolors=color, alpha=0.75, edgecolor='#333', linewidth=0.8)

legend_patches = [mpatches.Patch(color=c, label=l) for c, l in zip(colors, labels)]
ax.legend(handles=legend_patches, loc='upper right', fontsize=8, framealpha=0.9)
ax.set_title('Proposed Future Work Roadmap', fontsize=13, fontweight='bold', pad=10)

out_dir = os.path.dirname(os.path.abspath(__file__))
plt.savefig(os.path.join(out_dir, 'ch7-chart-future-roadmap.png'), dpi=300, bbox_inches='tight')