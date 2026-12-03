import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from tool_colors import TOOL_COLORS


# ============================================================
# Configuration
# ============================================================

# Numeric column to analyse
# ANALYSE_COLUMN = "testLines"
# ANALYSE_COLUMN = "generationTime"
# ANALYSE_COLUMN = "coveredRatio"
ANALYSE_COLUMN = "conditionsCoverageRatio"

# Column used to group the data
GROUP_COLUMN = "tool"

# Plot settings
PLOT_TITLE = None  # None = generate automatically
X_LABEL = "Tool"
Y_LABEL = None     # None = use ANALYSE_COLUMN
FIGURE_SIZE = (10, 6)
SHOW_OUTLIERS = True
ROTATION = 30
GRID = True

# Output settings
SAVE_PLOT = True
OUTPUT_FILE = "out/boxplot.pdf"
OUTPUT_DPI = 300


# ============================================================
# Load and validate data
# ============================================================

if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} <csv_file>")
    sys.exit(1)

csv_file = sys.argv[1]

try:
    df = pd.read_csv(csv_file)
except Exception as e:
    print(f"Error reading CSV file: {e}")
    sys.exit(1)

# Validate required columns
required_columns = [ANALYSE_COLUMN, GROUP_COLUMN]
missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    print(f"Error: Missing columns: {missing_columns}")
    sys.exit(1)

# Convert analysed column to numeric
df[ANALYSE_COLUMN] = pd.to_numeric(
    df[ANALYSE_COLUMN],
    errors="coerce"
)

# Remove rows with missing values
df = df.dropna(subset=[GROUP_COLUMN, ANALYSE_COLUMN])

if df.empty:
    print("Error: No valid data available for plotting.")
    sys.exit(1)


# ============================================================
# Group data by tool
# ============================================================

plot_data = []
labels = []

# Preserve the order in which tools appear in the CSV
for tool, group in df.groupby(GROUP_COLUMN, sort=False):
    values = group[ANALYSE_COLUMN].to_numpy()

    if len(values) > 0:
        plot_data.append(values)
        labels.append(str(tool))

if not plot_data:
    print("Error: No data available for plotting.")
    sys.exit(1)

# Check that every tool has an assigned color
unknown_tools = [
    tool for tool in labels
    if tool not in TOOL_COLORS
]

if unknown_tools:
    print(f"Error: No colors configured for tools: {unknown_tools}")
    print("Please add them to TOOL_COLORS.")
    sys.exit(1)

positions = np.arange(1, len(plot_data) + 1)


# ============================================================
# Generate box plot
# ============================================================

fig, ax = plt.subplots(figsize=FIGURE_SIZE)

boxplot = ax.boxplot(
    plot_data,
    positions=positions,
    showfliers=SHOW_OUTLIERS,
    patch_artist=True,
    widths=0.6,
)

# Apply individual colors to each tool
for i, tool in enumerate(labels):
    colors = TOOL_COLORS[tool]

    fill_color = colors["fill"]
    line_color = colors["line"]

    # Box
    boxplot["boxes"][i].set(
        facecolor=fill_color,
        edgecolor=line_color,
        linewidth=1.5,
    )

    # Whiskers (two per box)
    for whisker in boxplot["whiskers"][2 * i:2 * i + 2]:
        whisker.set(
            color=line_color,
            linewidth=1.5,
        )

    # Caps (two per box)
    for cap in boxplot["caps"][2 * i:2 * i + 2]:
        cap.set(
            color=line_color,
            linewidth=1.5,
        )

    # Median
    boxplot["medians"][i].set(
        color=line_color,
        linewidth=2,
    )

    # Outliers
    if SHOW_OUTLIERS:
        boxplot["fliers"][i].set(
            marker="o",
            markerfacecolor=line_color,
            markeredgecolor=line_color,
            markersize=5,
            alpha=0.75,
        )


# ============================================================
# Labels and plot appearance
# ============================================================

title = PLOT_TITLE or f"Distribution of {ANALYSE_COLUMN} per tool"
y_label = Y_LABEL or ANALYSE_COLUMN

ax.set_title(title)
ax.set_xlabel(X_LABEL)
ax.set_ylabel(y_label)

ax.set_xticks(positions)
ax.set_xticklabels(
    labels,
    rotation=ROTATION,
    ha="right",
)

if GRID:
    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.6,
    )

fig.tight_layout()


# ============================================================
# Save and display
# ============================================================

if SAVE_PLOT:
    plt.savefig(
        OUTPUT_FILE,
        dpi=OUTPUT_DPI,
        bbox_inches="tight",
    )
    print(f"Plot saved to {OUTPUT_FILE}")

plt.show()
