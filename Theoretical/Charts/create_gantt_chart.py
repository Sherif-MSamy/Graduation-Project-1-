import os
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime
import pandas as pd

# Requires: pip install pandas matplotlib

def create_gantt_chart():
    # Define the project tasks and their timelines
    # Timeline: Sep 2025 to Jan 15, 2026
    tasks = [
        dict(Task="Meetings: Brainstorming", Start="2025-09-23", Finish="2025-09-30"),
        dict(Task="Scientific Papers Review (Literature Survey)", Start="2025-10-01", Finish="2025-12-15"),
        dict(Task="System Design & HW Selection", Start="2025-10-15", Finish="2025-10-20"),
        dict(Task="Buy & Wait for Hardware", Start="2025-10-25", Finish="2025-11-15"),
        dict(Task="Github Session", Start="2025-10-21", Finish="2025-10-25"),
        dict(Task="Meeting: Papers Discussion I", Start="2025-10-20", Finish="2025-10-25"),
        dict(Task="Meeting: Papers Discussion II", Start="2025-11-5", Finish="2025-11-10"),
        dict(Task="Meeting: Papers Discussion III", Start="2025-11-25", Finish="2025-11-30"),
        dict(Task="Write Graduation Project Book", Start="2025-12-01", Finish="2026-01-10"),
        dict(Task="Whisper Fine-Tuning", Start="2025-12-01", Finish="2025-12-05"),
        dict(Task="Noise Canceling Dev", Start="2025-12-01", Finish="2025-12-05"),
        dict(Task="MIC Assembly", Start="2025-11-20", Finish="2025-11-20"),
        dict(Task="Mobile App Development", Start="2025-12-10", Finish="2025-12-15"),
    ]

    # Create DataFrame
    df = pd.DataFrame(tasks)
    
    # Convert dates to datetime objects
    df['Start'] = pd.to_datetime(df['Start'])
    df['Finish'] = pd.to_datetime(df['Finish'])
    
    # Calculate duration
    df['Duration'] = df['Finish'] - df['Start']

    # Sort by Start date then Finish date (descending) so earliest tasks appear at the top
    df = df.sort_values(by=['Start', 'Finish'], ascending=[False, False])

    # Create the figure and axis
    fig, ax = plt.subplots(figsize=(12, 8))

    # Color palette
    colors = ['#5DADE2', '#48C9B0', '#F4D03F', '#EB984E', '#AF7AC5', '#E74C3C']

    # Plot bars
    for i, (idx, row) in enumerate(df.iterrows()):
        ax.barh(row['Task'], row['Duration'].days, left=row['Start'], 
                color=colors[i % len(colors)], edgecolor='black', alpha=0.8)

    # Formatting the chart
    ax.set_title("Project Timeline: Deaf-Mute Assistance Device\n(Sep 2025 - Jan 2026)", fontsize=16, pad=20)
    ax.set_xlabel("Date", fontsize=12)
    ax.set_ylabel("Tasks", fontsize=12)

    # Format x-axis dates
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
    
    # Set x-axis limits (add some padding)
    start_lim = datetime(2025, 9, 15)
    end_lim = datetime(2026, 1, 15)
    ax.set_xlim(start_lim, end_lim)

    # Add grid lines
    ax.grid(axis='x', linestyle='--', alpha=0.6)

    # Rotate date labels
    plt.xticks(rotation=45)
    
    # Add today's line (optional, purely for reference since today is Dec 17, 2025)
    today = datetime(2026, 1, 10)
    ax.axvline(today, color='red', linestyle=':', linewidth=2, label="(Jan 2026)")
    ax.legend()

    plt.tight_layout()

    # Save the chart
    output_file = os.path.join(os.path.dirname(__file__), "GanttChart.png")
    plt.savefig(output_file, dpi=300)
    print(f"Gantt chart generated and saved as '{output_file}'")

if __name__ == "__main__":
    create_gantt_chart()
