import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime
import os

fig, ax = plt.subplots(figsize=(14, 6))

start_date = datetime(2025, 9, 1)
end_date = datetime(2026, 5, 31)

ax.set_xlim(start_date, end_date)
ax.set_ylim(0, 10)

ax.set_facecolor('#F9F9F9')

tasks = [
    (1, "Planning", datetime(2025, 9, 1), datetime(2025, 11, 30), '#1565C0'),
    (2, "Research & Literature Survey", datetime(2025, 10, 1), datetime(2025, 12, 15), '#2E7D32'),
    (3, "Design & Hardware", datetime(2025, 10, 15), datetime(2025, 11, 20), '#E65100'),
    (4, "Development - AI Model", datetime(2025, 12, 1), datetime(2026, 2, 28), '#6A1B9A'),
    (5, "Development - Mobile App", datetime(2026, 1, 1), datetime(2026, 3, 31), '#00838F'),
    (6, "Integration & Testing", datetime(2026, 3, 1), datetime(2026, 4, 15), '#C62828'),
    (7, "Documentation & Final Review", datetime(2026, 4, 1), datetime(2026, 5, 15), '#FF8F00'),
]

for y_pos, label, task_start, task_end, color in tasks:
    ax.broken_barh([(task_start, task_end - task_start)], (y_pos - 0.4, 0.8),
                   facecolors=color, alpha=0.8, edgecolor='#333', linewidth=0.8)
    ax.text(task_start, y_pos + 0.1, label, fontsize=9, va='bottom', fontweight='bold')

ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
ax.set_xticks(plt.xticks()[0])
plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')

ax.set_yticks([])
ax.set_xlabel('Timeline (Months)', fontsize=11, fontweight='bold')
ax.set_title('Project Execution Timeline (Sep 2025 - May 2026)', fontsize=14, fontweight='bold', pad=15)

ax.xaxis.grid(True, linestyle='--', alpha=0.5)
ax.set_axisbelow(True)

for spine in ['top', 'right']:
    ax.spines[spine].set_visible(False)

plt.tight_layout()

output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'updated_gantt_chart.png')
plt.savefig(output_path, dpi=300, bbox_inches='tight')
print(f"Gantt chart saved to: {output_path}")