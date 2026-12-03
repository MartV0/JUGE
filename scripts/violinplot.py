import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from tool_colors import TOOL_COLORS


# ============================================================
# Configuration
# ============================================================

# Numeric column to analyse
# ANALYSE_COLUMN = "mutantsKillRatio"
ANALYSE_COLUMN = "coveredRatio"

# Column used to group the data
GROUP_COLUMN = "tool"

# Plot settings
PLOT_TITLE = None  # None = generate automatically
X_LABEL = "Tool"
Y_LABEL = None     # None = use ANALYSE_COLUMN

FIGURE_SIZE = (10, 6)
VIOLIN_WIDTH = 1
SHOW_MEDIAN = True
SHOW_EXTREMA = True
GRID = True

# Kernel density estimation settings
BANDWIDTH = None  # None = automatic bandwidth

# Output settings
SAVE_PLOT = False
OUTPUT_FILE = "out/violinplot.pdf"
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

# Convert metric to numeric
df[ANALYSE_COLUMN] = pd.to_numeric(
    df[ANALYSE_COLUMN],
    errors="coerce",
)

# Remove invalid values, including infinities
df[ANALYSE_COLUMN] = df[ANALYSE_COLUMN].replace(
    [np.inf, -np.inf],
    np.nan,
)

# Remove rows with missing values
df = df.dropna(
    subset=[ANALYSE_COLUMN, GROUP_COLUMN]
)

if df.empty:
    print("Error: No valid data available for plotting.")
    sys.exit(1)


# ============================================================
# Validate tools and their colors
# ============================================================

tools = df[GROUP_COLUMN].unique()

unknown_tools = [
    tool for tool in tools
    if tool not in TOOL_COLORS
]

if unknown_tools:
    print(f"Error: No colors configured for tools: {unknown_tools}")
    sys.exit(1)


# ============================================================
# Generate violin plots
# ============================================================

fig, ax = plt.subplots(figsize=FIGURE_SIZE)

labels = []
positions = []

for tool, group in df.groupby(GROUP_COLUMN, sort=False):

    values = group[ANALYSE_COLUMN].to_numpy()

    # KDE requires at least two distinct observations
    if len(values) < 2 or len(np.unique(values)) < 2:
        print(
            f"Warning: Skipping {tool}: "
            "not enough distinct values for a violin plot."
        )
        continue

    colors = TOOL_COLORS[tool]

    position = len(positions) + 1

    violin = ax.violinplot(
        [values],
        positions=[position],
        widths=VIOLIN_WIDTH,
        showmeans=False,
        showmedians=SHOW_MEDIAN,
        showextrema=SHOW_EXTREMA,
        bw_method=BANDWIDTH,
    )

    # Color the violin body
    body = violin["bodies"][0]

    body.set_facecolor(colors["fill"])
    body.set_edgecolor(colors["line"])
    body.set_alpha(0.8)
    body.set_linewidth(1.5)

    # Color median and extrema
    for part in ["cmedians", "cmins", "cmaxes", "cbars"]:
        if part in violin:
            violin[part].set_color(colors["line"])
            violin[part].set_linewidth(1.5)

    labels.append(str(tool))
    positions.append(position)


if not positions:
    print("Error: No tools have enough data for violin plots.")
    sys.exit(1)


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
    rotation=30,
    ha="right",
)

if GRID:
    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.6,
    )
    ax.set_axisbelow(True)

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
