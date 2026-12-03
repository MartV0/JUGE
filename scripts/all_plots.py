import barplot
import sys
import os.path
import benchmark_scatterplot

FIGURES_PATH = os.path.expanduser("~/Documents/utrecht/thesis/thesis/figures")
csv_path = os.path.expanduser("~/Documents/utrecht/thesis/JUGE/tools/maze/results.csv")

if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "all":
        barplot.plot(
            csv_path,
            ANALYSE_COLUMN="conditionsCoverageRatio",
            GROUP_COLUMN="tool",
            PLOT_TITLE=None,  # None = generate automatically,
            TITLE=False,
            X_LABEL="Tool",
            Y_LABEL=None,  # None = use ANALYSE_COLUMN,
            FIGURE_SIZE=(9, 5),
            SHOW_VALUES=True,
            GRID=True,
            SAVE_PLOT=True,
            OUTPUT_FILE=f"{FIGURES_PATH}/branch_coverage.pdf",
            SHOW_PLOT=False
        )
    benchmark_scatterplot.plot(
        csv_path,
        TOOLS=["maze-Edge"],
        X_COLUMN="conditionsCoverageRatio",
        Y_COLUMN="coveredRatio",
        ANNOTATE_POINTS=True,
        PLOT_TITLE="test",  # None = generate a title automatically
        TITLE=False,
        X_LABEL=None,  # None = use X_COLUMN
        Y_LABEL=None,  # None = use Y_COLUMN
        FIGURE_SIZE=(7, 5),
        SHOW_LABEL_CONNECTORS=True,  # Draw a short connector only for moved labels.
        GRID=True,
        SHOW_PLOT=False,
        OUTPUT_FILE=f"{FIGURES_PATH}/edge_conditionsCoverage_vs_coveredRatio.pdf"
    )


