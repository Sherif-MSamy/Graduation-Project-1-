import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import os

out_dir = "/home/sherif/data/Engineering/Projects/Software_Engineering/Artificial_Intelligence/Deaf-Mute-Assistance-Device/Theoretical/Charts/2nd"

# ---------------------------------------------------------
# Fix Chart 2: Component Interaction Diagram (ch5-chart-integration-test.png)
# ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(14, 8))
ax.axis('off')
ax.set_title('System Component Interaction Diagram', fontweight='bold', fontsize=20, pad=20)

nodes = {
    "MEMS": {"label": "INMP441 MEMS\n(I2S Audio)", "x": 0.2, "y": 0.3, "color": "#ADD8E6", "shape": "box"},
    "Pi":   {"label": "Raspberry Pi Zero 2 WH\n(Core Processing)", "x": 0.5, "y": 0.3, "color": "#4169E1", "shape": "box", "text_color": "white"},
    "OLED": {"label": "0.96\" OLED\n(I2C Display)", "x": 0.5, "y": 0.75, "color": "#98FB98", "shape": "box"},
    "App":  {"label": "EchoVision App\n(BLE Server)", "x": 0.8, "y": 0.3, "color": "#DDA0DD", "shape": "box"},
    "User": {"label": "Deaf/Mute\nUser", "x": 0.8, "y": 0.75, "color": "#D3D3D3", "shape": "ellipse"}
}

box_w = 0.22
box_h = 0.20

for key, data in nodes.items():
    x, y = data["x"], data["y"]
    tcolor = data.get("text_color", "black")
    
    if data["shape"] == "box":
        box = patches.FancyBboxPatch((x - box_w/2, y - box_h/2), box_w, box_h, 
                                     boxstyle="round,pad=0.03,rounding_size=0.04",
                                     linewidth=2.5, edgecolor='black', facecolor=data["color"])
        ax.add_patch(box)
    elif data["shape"] == "ellipse":
        ellipse = patches.Ellipse((x, y), box_w*1.1, box_h*1.1, linewidth=2.5, edgecolor='black', facecolor=data["color"])
        ax.add_patch(ellipse)
        
    ax.text(x, y, data["label"], ha='center', va='center', fontsize=14, fontweight='bold', color=tcolor)

def draw_arrow(ax, x1, y1, x2, y2, text, text_offset_x=0, text_offset_y=0):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1), 
                arrowprops=dict(arrowstyle='<|-|>', lw=3, color='#333333', shrinkA=0, shrinkB=0))
    mx, my = (x1+x2)/2, (y1+y2)/2
    ax.text(mx + text_offset_x, my + text_offset_y, text, 
            ha='center', va='center', fontsize=12, fontweight='bold', 
            bbox=dict(facecolor='white', edgecolor='none', alpha=0.8, pad=1))

draw_arrow(ax, 0.31, 0.3, 0.39, 0.3, "I2S Protocol", text_offset_y=0.04)
draw_arrow(ax, 0.61, 0.3, 0.69, 0.3, "Bluetooth LE", text_offset_y=0.04)
draw_arrow(ax, 0.5, 0.40, 0.5, 0.65, "I2C", text_offset_x=0.05)
draw_arrow(ax, 0.8, 0.40, 0.8, 0.64, "Visual UI", text_offset_x=0.06)

ax.set_xlim(0.05, 0.95)
ax.set_ylim(0.15, 0.95)

plt.savefig(os.path.join(out_dir, "ch5-chart-integration-test.png"), dpi=300, bbox_inches='tight')
plt.close()


# ---------------------------------------------------------
# Fix Chart 3: Resource Usage
# ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(12, 6))
labels = ['Idle', 'Audio Only', 'Denoise', 'Whisper', 'Full Pipeline']
cpu = [5, 15, 40, 85, 95]
ram = [150, 180, 220, 400, 450]
temp = [45, 50, 58, 72, 78]

x = np.arange(len(labels))
width = 0.25

ax.bar(x - width, cpu, width, label='CPU (%)', color='tab:blue')
ax.bar(x, [r/5 for r in ram], width, label='RAM (MB / 5)', color='tab:orange')
ax.bar(x + width, temp, width, label='Temp (°C)', color='tab:red')

ax.set_ylabel('Values')
ax.set_title('Raspberry Pi Zero 2 WH Resource Usage', fontweight='bold', fontsize=16)
ax.set_xticks(x)
ax.set_xticklabels(labels)
ax.legend()
plt.savefig(os.path.join(out_dir, "ch5-chart-resource-usage.png"), dpi=300, bbox_inches='tight')
plt.close()

