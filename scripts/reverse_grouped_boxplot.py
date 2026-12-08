import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sys
from settings import LABELS_NAME


def plot(
    csv_file,
    GROUPED_BY="tool",  # x-axis groups
    SERIES="benchmark",  # one box color per value of this column
    SELECTED_BENCHMARKS=["MZ-STRUTILS", "MZ-STRUTILSREF"],
    VALUE="mutantsKillRatio",  # any numeric column in the CSV
    Y_LABEL="Mutant kill ratio",
    X_LABEL=None,
    TITLE="Mutant kill ratio per benchmark and tool",
    CHART_TYPE="bar",  # "box" or "bar"
    BAR_AGGREGATE="mean",  # for bars: "mean" or "median"
    BAR_ERROR="std",  # for bars: "std", "minmax" or None
    OUTPUT_FILE="out/grouped_boxplot_r.pdf",
    OUTPUT_DPI=100,
    SAVE_PLOT=True,
    SHOW_PLOT=False,
):
    df = pd.read_csv(csv_file)
    # Values may be empty or non-numeric in some runs; coerce and drop those rows.
    df[VALUE] = pd.to_numeric(df[VALUE], errors="coerce")
    df = df.dropna(subset=[VALUE])

    groups = sorted(df[GROUPED_BY].unique())
    series = list(
        filter(
            lambda item: item in SELECTED_BENCHMARKS,
            sorted(df[SERIES].unique()),
        )
    )

    n_series = len(series)
    group_width = 0.8
    box_width = group_width / n_series
    colors = plt.cm.tab10(np.arange(n_series) % 10)

    fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")

    for s_idx, s in enumerate(series):
        data, positions = [], []
        for g_idx, g in enumerate(groups):
            values = df[(df[GROUPED_BY] == g) & (df[SERIES] == s)][VALUE].values
            if len(values) == 0:
                continue  # tool has no runs for this benchmark
            data.append(values)
            # center the cluster of boxes on the group's tick
            offset = (s_idx - (n_series - 1) / 2) * box_width
            positions.append(g_idx + offset)

        if CHART_TYPE == "box":
            bp = ax.boxplot(
                data,
                positions=positions,
                widths=box_width * 0.9,
                patch_artist=True,
                manage_ticks=False,
                medianprops=dict(color="black"),
            )
            for patch in bp["boxes"]:
                patch.set_facecolor(colors[s_idx])
            # invisible handle so the legend picks up the color
            ax.bar(0, 0, color=colors[s_idx], label=s)
        elif CHART_TYPE == "bar":
            agg = np.mean if BAR_AGGREGATE == "mean" else np.median
            heights = [agg(d) for d in data]
            yerr = None
            if BAR_ERROR == "std":
                yerr = [np.std(d) for d in data]
            elif BAR_ERROR == "minmax":
                yerr = [
                    [h - np.min(d) for h, d in zip(heights, data)],
                    [np.max(d) - h for h, d in zip(heights, data)],
                ]
            ax.bar(
                positions,
                heights,
                width=box_width * 0.9,
                yerr=yerr,
                error_kw={"elinewidth": 1},
                capsize=3,
                color=colors[s_idx],
                label=s,
            )
        else:
            raise ValueError(f"Unknown CHART_TYPE: {CHART_TYPE!r}")

    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels(groups, rotation=45, ha="right")
    Y_LABEL = Y_LABEL or LABELS_NAME[VALUE]
    ax.set_ylabel(Y_LABEL)
    X_LABEL = X_LABEL or LABELS_NAME[GROUPED_BY]
    ax.set_xlabel(X_LABEL)
    ax.set_title(TITLE)
    ax.legend(title=SERIES, loc="best")
    ax.grid(axis="y", alpha=0.3)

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
