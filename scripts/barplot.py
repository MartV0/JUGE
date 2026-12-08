import sys
import pandas as pd
import matplotlib.pyplot as plt

from settings import TOOL_COLORS, LABELS_NAME

# ============================================================
# Configuration
# ============================================================


def plot(
    csv_file,
    ANALYSE_COLUMN="conditionsCoverageRatio",
    GROUP_COLUMN="tool",
    PLOT_TITLE=None,  # None = generate automatically,
    TITLE=False,
    X_LABEL="Tool",
    Y_LABEL=None,  # None = use ANALYSE_COLUMN,
    FIGURE_SIZE=(8, 4),
    BAR_WIDTH=0.7,
    SHOW_VALUES=True,
    GRID=True,
    SAVE_PLOT=True,
    OUTPUT_FILE="out/barplot.pdf",
    OUTPUT_DPI=300,
    SHOW_PLOT=False
):
    # ============================================================
    # Load and validate data
    # ============================================================

    try:
        df = pd.read_csv(csv_file)
    except Exception as e:
        print(f"Error reading CSV file: {e}")
        sys.exit(1)

    # Validate required columns
    required_columns = [ANALYSE_COLUMN, GROUP_COLUMN]

    missing_columns = [col for col in required_columns if col not in df.columns]

    if missing_columns:
        print(f"Error: Missing columns: {missing_columns}")
        sys.exit(1)

    # Convert metric to numeric
    df[ANALYSE_COLUMN] = pd.to_numeric(
        df[ANALYSE_COLUMN],
        errors="coerce",
    )

    # Remove invalid values
    df = df.dropna(subset=[ANALYSE_COLUMN, GROUP_COLUMN])

    if df.empty:
        print("Error: No valid data available for plotting.")
        sys.exit(1)

    # ============================================================
    # Validate tools and their colors
    # ============================================================

    tools = df[GROUP_COLUMN].unique()

    unknown_tools = [tool for tool in tools if tool not in TOOL_COLORS]

    if unknown_tools:
        print(f"Error: No colors configured for tools: {unknown_tools}")
        sys.exit(1)

    # ============================================================
    # Calculate mean metric per tool
    # ============================================================

    results = df.groupby(GROUP_COLUMN, sort=False)[ANALYSE_COLUMN].mean()

    labels = results.index.tolist()
    values = results.to_numpy()

    fill_colors = [TOOL_COLORS[tool]["fill"] for tool in labels]

    line_colors = [TOOL_COLORS[tool]["line"] for tool in labels]

    # ============================================================
    # Generate bar plot
    # ============================================================

    fig, ax = plt.subplots(figsize=FIGURE_SIZE)

    bars = ax.bar(
        labels,
        values,
        width=BAR_WIDTH,
        color=fill_colors,
        edgecolor=line_colors,
        linewidth=1.5,
    )

    # Display values above bars
    if SHOW_VALUES:
        ax.bar_label(
            bars,
            fmt="%.2f",
            padding=1,
        )

    # Labels and title
    title = PLOT_TITLE or f"Mean {ANALYSE_COLUMN} per tool"
    y_label = Y_LABEL or LABELS_NAME[ANALYSE_COLUMN] or ANALYSE_COLUMN

    if TITLE:
        ax.set_title(title)
    ax.set_xlabel(X_LABEL)
    ax.set_ylabel(y_label)

    ax.tick_params(
        axis="x",
        rotation=30,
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
    if SHOW_PLOT:
        plt.show()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: python {sys.argv[0]} <csv_file>")
        sys.exit(1)

    csv_file = sys.argv[1]

    plot(csv_file, SHOW_PLOT=True)
