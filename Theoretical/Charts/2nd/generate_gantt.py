import os
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.patches as mpatches
from datetime import datetime
import numpy as np

CHARTS_DIR = os.path.dirname(os.path.abspath(__file__))


def make_tasks(tasks):
    result = []
    for t in tasks:
        start = datetime.strptime(t["Start"], "%Y-%m-%d")
        finish = datetime.strptime(t["Finish"], "%Y-%m-%d")
        duration = max((finish - start).days, 1)
        result.append({**t, "Start": start, "Finish": finish, "Duration": duration})
    return result


def plot_gantt(tasks, title, output_path, colors, figsize=(14, 8), show_legend=True):
    tasks_sorted = sorted(tasks, key=lambda t: (t["Start"], -t["Duration"]), reverse=True)
    n = len(tasks_sorted)

    fig, ax = plt.subplots(figsize=figsize)
    bar_height = 0.55

    for i, task in enumerate(tasks_sorted):
        start_num = mdates.date2num(task["Start"])
        dur_days = task["Duration"]
        color = colors[i % len(colors)]
        hatch = task.get("Hatch", None)

        ax.barh(task["Task"], dur_days, left=start_num, height=bar_height,
                color=color, edgecolor="white", linewidth=0.5, alpha=0.9,
                hatch=hatch)

        if dur_days >= 5 and not hatch:
            label = f"{task['Start'].strftime('%b %d')} \u2013 {task['Finish'].strftime('%b %d')}"
            ax.text(start_num + dur_days * 0.5, i, label,
                    ha="center", va="center", fontsize=7, color="white", fontweight="bold")

    ax.set_yticks(range(n))
    ax.set_yticklabels([t["Task"] for t in tasks_sorted], fontsize=9)
    ax.invert_yaxis()
    ax.set_xlabel("Date", fontsize=11)
    ax.set_title(title, fontsize=14, pad=16, fontweight="bold")
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.tick_params(axis="x", rotation=45, labelsize=8)
    ax.grid(axis="x", linestyle="--", alpha=0.3)
    ax.set_axisbelow(True)

    if show_legend:
        legend_patches = []
        seen = set()
        for c, task in zip(colors, tasks_sorted):
            group = task.get("Group", "")
            if group and group not in seen:
                seen.add(group)
                legend_patches.append(mpatches.Patch(color=c, label=group))
        if legend_patches:
            ax.legend(handles=legend_patches, loc="lower right", fontsize=8, framealpha=0.8)

    plt.tight_layout()
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    plt.savefig(output_path, dpi=600, bbox_inches="tight")
    plt.close()
    print(f"Saved: {output_path} ({os.path.getsize(output_path) / 1024:.1f} KB)")


def generate_appendix():
    tasks = make_tasks([
        dict(Task="Literature Review", Start="2025-09-25", Finish="2025-12-31",
             Group="Research"),
        dict(Task="Hardware: Initial Design & Procurement", Start="2025-10-05",
             Finish="2025-11-15", Group="Hardware"),
        dict(Task="Hardware: Ongoing Refinement", Start="2026-01-01", Finish="2026-05-31",
             Group="Hardware", Hatch="////"),
        dict(Task="Thesis / Book Writing", Start="2025-10-06", Finish="2026-05-31",
             Group="Documentation"),
        dict(Task="Charts & Figures Creation", Start="2025-11-30", Finish="2026-05-31",
             Group="Documentation"),
        dict(Task="Whisper Fine-Tuning (MGB-3)", Start="2026-04-15", Finish="2026-05-10",
             Group="AI Model"),
        dict(Task="DSP / Noise Cancellation Pipeline", Start="2026-05-15", Finish="2026-06-01",
             Group="Software"),
        dict(Task="OLED BLE Display Server", Start="2026-05-15", Finish="2026-06-01",
             Group="Software"),
        dict(Task="Mobile App (React Native)", Start="2026-05-15", Finish="2026-06-01",
             Group="Software"),
        dict(Task="Supplementary Modules (CAM/Sign2Speech/Web)", Start="2026-05-15",
             Finish="2026-06-01", Group="Software"),
        dict(Task="System Integration & Testing", Start="2026-05-20", Finish="2026-06-01",
             Group="Integration"),
    ])
    colors = ["#5DADE2", "#E59866", "#DC7633", "#AF7AC5",
              "#BB8FCE", "#F4D03F", "#58D68D", "#2ECC71",
              "#48C9B0", "#F1948A", "#E74C3C"]
    title = "Deaf-Mute Assistance Device \u2013 Project Timeline\n(Sep 2025 \u2013 Jun 2026)"
    out = os.path.join(CHARTS_DIR, "updated_gantt_chart.png")
    plot_gantt(tasks, title, out, colors)


def generate_chapter5():
    tasks = make_tasks([
        dict(Task="Literature Review", Start="2025-09-25", Finish="2025-12-31",
             Group="Phase 1"),
        dict(Task="Hardware Design & Assembly", Start="2025-10-05", Finish="2026-05-31",
             Group="Phase 2"),
        dict(Task="Whisper Fine-Tuning (MGB-3)", Start="2026-04-15", Finish="2026-05-10",
             Group="Phase 3"),
        dict(Task="Software Development\n(Audio, OLED, App, CAM)", Start="2026-05-15",
             Finish="2026-06-01", Group="Phase 4"),
        dict(Task="Integration & Testing", Start="2026-05-20", Finish="2026-06-01",
             Group="Phase 5"),
        dict(Task="Thesis Documentation", Start="2025-10-06", Finish="2026-06-01",
             Group="Phase 6"),
    ])
    colors = ["#5DADE2", "#E59866", "#F4D03F", "#58D68D", "#E74C3C", "#AF7AC5"]
    title = "Implementation Phases"
    out = os.path.join(CHARTS_DIR, "ch5-chart-implementation-phases.png")
    plot_gantt(tasks, title, out, colors, figsize=(12, 5))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode in ("appendix", "all"):
        generate_appendix()
    if mode in ("chapter5", "all"):
        generate_chapter5()
    print("Done.")
