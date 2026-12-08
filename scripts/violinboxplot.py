import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from settings import TOOL_COLORS, LABELS_NAME


# ============================================================
# Configuration
# ============================================================


def plot(
    csv_file,
    # Numeric column to analyse
    # ANALYSE_COLUMN = "mutantsKillRatio"
    # ANALYSE_COLUMN = "generationTime"
    ANALYSE_COLUMN="conditionsCoverageRatio",
    # Column used to group the data
    GROUP_COLUMN="tool",
    # Plot settings
    PLOT_TITLE=None,
    TITLE=False,
    X_LABEL="Tool",
    Y_LABEL=None,
    FIGURE_SIZE=(8, 6),
    LOG=False,
    # Violin settings
    VIOLIN_WIDTH=0.8,
    BANDWIDTH=None,  # None = automatic bandwidth,
    # Inner box plot settings
    BOX_WIDTH=0.15,
    SHOW_OUTLIERS=True,
    GRID=True,
    ROTATION=30,
    # Output settings
    SAVE_PLOT=True,
    OUTPUT_FILE="out/violinboxplot.pdf",
    OUTPUT_DPI=300,
    SHOW_MEAN=True,
    SHOW_PLOT=False,
    TOOLS=[]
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

    # Remove invalid values, including infinities
    df[ANALYSE_COLUMN] = df[ANALYSE_COLUMN].replace(
        [np.inf, -np.inf],
        np.nan,
    )

    # Remove rows with missing values
    df = df.dropna(subset=[ANALYSE_COLUMN, GROUP_COLUMN])

    if df.empty:
        print("Error: No valid data available for plotting.")
        sys.exit(1)

    # ============================================================
    # Validate tools and their colors
    # ============================================================

    if TOOLS == []:
        tools = df[GROUP_COLUMN].unique()
    else:
        tools = TOOLS

    unknown_tools = [tool for tool in tools if tool not in TOOL_COLORS]

    if unknown_tools:
        print(f"Error: No colors configured for tools: {unknown_tools}")
        sys.exit(1)

    # ============================================================
    # Prepare data
    # ============================================================

    plot_data = []
    labels = []
    positions = []

    for position, (tool, group) in enumerate(
        df[df[GROUP_COLUMN].isin(tools)].groupby(GROUP_COLUMN, sort=False),
        start=1,
    ):
        values = group[ANALYSE_COLUMN].to_numpy()

        plot_data.append(values)
        labels.append(str(tool))
        positions.append(position)

    # ============================================================
    # Generate violin plots
    # ============================================================

    fig, ax = plt.subplots(figsize=FIGURE_SIZE)

    for tool, values, position in zip(
        labels,
        plot_data,
        positions,
    ):
        colors = TOOL_COLORS[tool]

        # --------------------------------------------------------
        # Violin: kernel density estimation
        # --------------------------------------------------------

        # KDE requires at least two distinct observations
        if len(values) >= 2 and len(np.unique(values)) >= 2:

            if LOG:
                ax.set_yscale("log")

            violin = ax.violinplot(
                [values],
                positions=[position],
                widths=VIOLIN_WIDTH,
                showmeans=False,
                showmedians=False,
                showextrema=False,
                bw_method=BANDWIDTH,
            )

            body = violin["bodies"][0]

            body.set_facecolor(colors["fill"])
            body.set_edgecolor(colors["line"])
            body.set_alpha(0.8)
            body.set_linewidth(1.5)

        else:
            print(
                f"Warning: {tool} has insufficient variation "
                "for KDE. Displaying box plot only."
            )

        # --------------------------------------------------------
        # Box plot: quartiles, median, whiskers and outliers
        # --------------------------------------------------------

        boxplot = ax.boxplot(
            [values],
            positions=[position],
            widths=BOX_WIDTH,
            patch_artist=True,
            showfliers=SHOW_OUTLIERS,
            manage_ticks=False,
            boxprops={
                "facecolor": "white",
                "edgecolor": colors["line"],
                "linewidth": 1.5,
            },
            medianprops={
                "color": colors["line"],
                "linewidth": 2,
            },
            whiskerprops={
                "color": colors["line"],
                "linewidth": 1.5,
            },
            capprops={
                "color": colors["line"],
                "linewidth": 1.5,
            },
            flierprops={
                "marker": "o",
                "markerfacecolor": colors["line"],
                "markeredgecolor": colors["line"],
                "markersize": 4,
                "alpha": 0.75,
            },
            showmeans=SHOW_MEAN,
            # meanline=True,
            meanprops={
                "color": colors["line"],
                # "linestyle": ":",
                "marker": "D",
                "markerfacecolor": colors["fill"],
                "markeredgecolor": colors["line"],
            },
        )

    # ============================================================
    # Labels and plot appearance
    # ============================================================

    title = PLOT_TITLE or f"Distribution of {ANALYSE_COLUMN} per tool"
    y_label = Y_LABEL or LABELS_NAME[ANALYSE_COLUMN] or ANALYSE_COLUMN

    if TITLE:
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
