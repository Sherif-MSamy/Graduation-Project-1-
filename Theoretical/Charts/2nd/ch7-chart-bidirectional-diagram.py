import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import os

fig, ax = plt.subplots(figsize=(14, 8))
ax.set_xlim(0, 14); ax.set_ylim(0, 8); ax.axis('off'); ax.set_facecolor('#FAFAFA'); fig.patch.set_facecolor('#FAFAFA')

def box(ax, x, y, w, h, label, color, fontsize=9):
    rect = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.1", facecolor=color, edgecolor='#333333', linewidth=1.2, zorder=3)
    ax.add_patch(rect)
    ax.text(x + w/2, y + h/2, label, ha='center', va='center', fontsize=fontsize, fontweight='bold', color='white', zorder=4, wrap=True, multialignment='center')

def arrow(ax, x1, y1, x2, y2):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle='->', color='#333333', lw=1.5), zorder=5)

blue = '#1565C0'
box(ax, 0.3, 5.5, 2.2, 0.9, 'Microphone\nArray', blue)
box(ax, 0.3, 4.0, 2.2, 0.9, 'Noise\nCancellation', blue)
box(ax, 0.3, 2.5, 2.2, 0.9, 'Whisper ASR\n(Fine-tuned)', blue)
arrow(ax, 1.4, 5.5, 1.4, 4.9); arrow(ax, 1.4, 4.0, 1.4, 3.4); arrow(ax, 1.4, 2.5, 1.4, 1.9)
ax.text(1.4, 6.7, 'Existing ASR Pipeline', ha='center', fontsize=10, color=blue, fontweight='bold')

green = '#2E7D32'
box(ax, 11.5, 5.5, 2.2, 0.9, 'Camera\nModule', green)
box(ax, 11.5, 4.0, 2.2, 0.9, 'MediaPipe\nLandmarks', green)
box(ax, 11.5, 2.5, 2.2, 0.9, 'CNN/LSTM\nClassifier', green)
arrow(ax, 12.6, 5.5, 12.6, 4.9); arrow(ax, 12.6, 4.0, 12.6, 3.4); arrow(ax, 12.6, 2.5, 12.6, 1.9)
ax.text(12.6, 6.7, 'Future SLR Pipeline', ha='center', fontsize=10, color=green, fontweight='bold')

gold = '#E65100'
box(ax, 5.4, 1.0, 3.2, 0.9, 'Display / EchoVision App', gold)
arrow(ax, 1.4, 2.5,  5.4, 1.45); arrow(ax, 12.6, 2.5, 8.6, 1.45)
ax.text(7.0, 0.3, 'Shared Output', ha='center', fontsize=9, color=gold)

legend_elements = [mpatches.Patch(facecolor=blue,  label='Existing Component'), mpatches.Patch(facecolor=green, label='Future Component'), mpatches.Patch(facecolor=gold,  label='Shared Output')]
ax.legend(handles=legend_elements, loc='lower center', bbox_to_anchor=(0.5, -0.08), ncol=3, fontsize=9)
ax.set_title('Future Bidirectional EchoVision System', fontsize=13, fontweight='bold', pad=12)

out_dir = os.path.dirname(os.path.abspath(__file__))
plt.savefig(os.path.join(out_dir, 'ch7-chart-bidirectional-diagram.png'), dpi=300, bbox_inches='tight')