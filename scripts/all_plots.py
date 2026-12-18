import barplot
import sys
import os.path
import benchmark_scatterplot
import violinboxplot
import grouped_boxplot
import reverse_grouped_boxplot
import settings

FIGURES_PATH = os.path.expanduser("~/Documents/utrecht/thesis/thesis/figures")
# FIGURES_PATH = os.path.expanduser("~/Documents/utrecht/thesis/defence/plots")
csv_path = os.path.expanduser("~/Documents/utrecht/thesis/JUGE/tools/maze/results.csv")
csv_file = csv_path
file_extension = "pdf"
# file_extension = "png"
dpi = 300

tool_label = settings.LABELS_NAME["tool"]

if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "all":
        violinboxplot.plot(
            csv_path,
            ANALYSE_COLUMN="conditionsCoverageRatio",
            GROUP_COLUMN="tool",
            PLOT_TITLE=None,  # None = generate automatically,
            TITLE=False,
            X_LABEL=tool_label,
            Y_LABEL=None,  # None = use ANALYSE_COLUMN,
            FIGURE_SIZE=(8, 6),
            VIOLIN_WIDTH=0.8,
            BOX_WIDTH=0.2,
            SHOW_OUTLIERS=True,
            GRID=True,
            SAVE_PLOT=True,
            OUTPUT_FILE=f"{FIGURES_PATH}/branch_coverage.{file_extension}",
            SHOW_MEAN=True,
            OUTPUT_DPI=dpi
        )
        violinboxplot.plot(
            csv_path,
            ANALYSE_COLUMN="coveredRatio",
            # Column used to group the data
            GROUP_COLUMN="tool",
            # Plot settings
            PLOT_TITLE=None,
            TITLE=False,
            X_LABEL="Tool or strategy",
            Y_LABEL=None,
            FIGURE_SIZE=(8, 6),
            # Violin settings
            VIOLIN_WIDTH=0.8,
            BOX_WIDTH=0.2,
            SHOW_OUTLIERS=True,
            GRID=True,
            SAVE_PLOT=True,
            OUTPUT_FILE=f"{FIGURES_PATH}/violinboxplot_coveredRatio.{file_extension}",
            SHOW_MEAN=True,
            # SHOW_PLOT=True
            OUTPUT_DPI=dpi
        )

        benchmark_scatterplot.plot(
            csv_path,
            TOOLS=["maze-Edge"],
            X_COLUMN="conditionsCoverageRatio",
            Y_COLUMN="coveredRatio",
            ANNOTATE_POINTS=True,
            PLOT_TITLE="test",  # None = generate a title automatically
            TITLE=False,
            X_LABEL=settings.LABELS_NAME["conditionsCoverageRatio"]
            + " (JUGE)",  # None = use X_COLUMN
            Y_LABEL="Edge Coverage (%) (MAZE)",  # None = use Y_COLUMN
            FIGURE_SIZE=(7, 5),
            SHOW_LABEL_CONNECTORS=True,  # Draw a short connector only for moved labels.
            GRID=True,
            SHOW_PLOT=False,
            OUTPUT_FILE=f"{FIGURES_PATH}/edge_conditionsCoverage_vs_coveredRatio.{file_extension}",
            OUTPUT_DPI=dpi
        )

        violinboxplot.plot(
            csv_path,
            ANALYSE_COLUMN="coveredRatio",
            # Column used to group the data
            GROUP_COLUMN="tool",
            # Plot settings
            PLOT_TITLE=None,
            TITLE=False,
            X_LABEL=tool_label,
            Y_LABEL=None,
            FIGURE_SIZE=(8, 6),
            # Violin settings
            VIOLIN_WIDTH=0.8,
            BOX_WIDTH=0.2,
            SHOW_OUTLIERS=True,
            GRID=True,
            SAVE_PLOT=True,
            OUTPUT_FILE=f"{FIGURES_PATH}/violinboxplot_coveredRatio.{file_extension}",
            SHOW_MEAN=True,
            # SHOW_PLOT=True
            OUTPUT_DPI=dpi
        )

        grouped_boxplot.plot(
            csv_file,
            SHOW_PLOT=False,
            GROUPED_BY="benchmark",  # x-axis groups
            SERIES="tool",  # one box color per value of this column
            TOOLS=[
                "maze-BasisPath",
                "maze-EdgePair",
                "maze-Edge",
                "maze-Node",
                "maze-PrimePath",
                # "maze-SGS",
                # "maze-FOS+COS",
                # "randoop",
                # "evosuite",
                # "kex",
            ],
            BENCHMARKS=["MZ-STRUTILS", "MZ-STRUTILSREF", "MZ-COMPONENTS"],
            VALUE="conditionsCoverageRatio",  # any numeric column in the CSV
            Y_LABEL="Branch coverage ratio (%)",
            TITLE=None,
            CHART_TYPE="bar",  # "box" or "bar"
            BAR_AGGREGATE="mean",  # for bars: "mean" or "median"
            BAR_ERROR="std",  # for bars: "std", "minmax" or None
            FIG_SIZE=(8, 4),
            SAVE_PLOT=True,
            OUTPUT_FILE=f"{FIGURES_PATH}/basis_outliers_grouped_barchart.{file_extension}",
            OUTPUT_DPI=dpi
        )

        violinboxplot.plot(
            csv_path,
            ANALYSE_COLUMN="mutantsKillRatio",
            GROUP_COLUMN="tool",
            PLOT_TITLE=None,  # None = generate automatically,
            TITLE=False,
            X_LABEL=tool_label,
            Y_LABEL=None,  # None = use ANALYSE_COLUMN,
            FIGURE_SIZE=(8, 6),
            VIOLIN_WIDTH=0.8,
            BOX_WIDTH=0.2,
            SHOW_OUTLIERS=True,
            GRID=True,
            SAVE_PLOT=True,
            OUTPUT_FILE=f"{FIGURES_PATH}/mutationkill_violin.{file_extension}",
            SHOW_MEAN=True,
            # SHOW_PLOT=True
            OUTPUT_DPI=dpi
        )

        for tool in [
            ("maze-BasisPath", "Basis Path"),
            ("maze-EdgePair", "Edge-Pair"),
            ("maze-Edge", "Edge"),
            ("maze-Node", "Node"),
            ("maze-PrimePath", "Prime Path"),
        ]:
            benchmark_scatterplot.plot(
                csv_path,
                TOOLS=[tool[0]],
                X_COLUMN="coveredRatio",
                Y_COLUMN="mutantsKillRatio",
                ANNOTATE_POINTS=False,
                PLOT_TITLE=f"{tool[0]}",  # None = generate a title automatically
                TITLE=True,
                X_LABEL=f"{tool[1]} Coverage (%)",  # None = use X_COLUMN
                Y_LABEL=None,  # None = use Y_COLUMN
                FIGURE_SIZE=(3.5, 2.5),
                SHOW_LABEL_CONNECTORS=True,  # Draw a short connector only for moved labels.
                GRID=True,
                SHOW_PLOT=False,
                OUTPUT_FILE=f"{FIGURES_PATH}/scatter_mutkill_{tool[0]}.{file_extension}",
                OUTPUT_DPI=dpi
            )

        reverse_grouped_boxplot.plot(
            csv_file,
            GROUPED_BY="tool",  # x-axis groups
            SERIES="benchmark",  # one box color per value of this column
            SELECTED_BENCHMARKS=["MZ-STRUTILS", "MZ-STRUTILSREF"],
            VALUE="mutantsKillRatio",  # any numeric column in the CSV
            Y_LABEL="Mutant kill ratio",
            TITLE="Mutant kill ratio per benchmark and tool",
            CHART_TYPE="bar",  # "box" or "bar"
            BAR_AGGREGATE="mean",  # for bars: "mean" or "median"
            BAR_ERROR="std",  # for bars: "std", "minmax" or None
            OUTPUT_FILE=f"{FIGURES_PATH}/grouped_boxplot_icfg.{file_extension}",
            OUTPUT_DPI=100,
            SAVE_PLOT=True,
            SHOW_PLOT=False,
        )
        #
        # for metric in ["testLines", "targetInvocationNumber", "testcaseNumber"]:
        #     violinboxplot.plot(
        #         csv_path,
        #         ANALYSE_COLUMN=metric,
        #         GROUP_COLUMN="tool",
        #         PLOT_TITLE=None,
        #         TITLE=False,
        #         X_LABEL=tool_label,
        #         Y_LABEL=None,
        #         FIGURE_SIZE=(8, 6),
        #         VIOLIN_WIDTH=0.8,
        #         BOX_WIDTH=0.2,
        #         # LOG=True,
        #         SHOW_OUTLIERS=True,
        #         GRID=True,
        #         SAVE_PLOT=True,
        #         SHOW_PLOT=True,
        #         OUTPUT_FILE=f"{FIGURES_PATH}/violinboxplot_{metric}.{file_extension}",
        #         SHOW_MEAN=True,
        #         TOOLS=[
        #             "maze-BasisPath",
        #             "maze-EdgePair",
        #             "maze-Edge",
        #             "maze-Node",
        #             "maze-PrimePath",
        #             # "maze-SGS",
        #             # "maze-FOS+COS",
        #             # "randoop",
        #             "evosuite",
        #             "kex",
        #         ],
        #     )

        violinboxplot.plot(
            csv_path,
            ANALYSE_COLUMN="generationTime",
            # Column used to group the data
            GROUP_COLUMN="tool",
            # Plot settings
            PLOT_TITLE=None,
            TITLE=False,
            X_LABEL=tool_label,
            Y_LABEL=None,
            FIGURE_SIZE=(8, 6),
            # Violin settings
            VIOLIN_WIDTH=0.8,
            BOX_WIDTH=0.2,
            SHOW_OUTLIERS=True,
            GRID=True,
            SAVE_PLOT=True,
            OUTPUT_FILE=f"{FIGURES_PATH}/violinboxplot_generationTime.{file_extension}",
            SHOW_MEAN=True,
            SHOW_PLOT=False,
            OUTPUT_DPI=dpi
        )

        benchmark_scatterplot.plot(
            csv_path,
            TOOLS=["maze-PrimePath"],
            X_COLUMN="targets",
            Y_COLUMN="coveredRatio",
            ANNOTATE_POINTS=True,
            LOGARITMIC_X=True,
            PLOT_TITLE="test",  # None = generate a title automatically
            TITLE=False,
            X_LABEL=None,  # None = use X_COLUMN
            Y_LABEL="Prime path coverage (%)",  # None = use Y_COLUMN
            FIGURE_SIZE=(7, 5),
            SHOW_LABEL_CONNECTORS=True,  # Draw a short connector only for moved labels.
            GRID=True,
            SHOW_PLOT=False,
            OUTPUT_FILE=f"{FIGURES_PATH}/prime_targets_scatter.{file_extension}",
            OUTPUT_DPI=dpi
        )

        benchmark_scatterplot.plot(
            csv_path,
            TOOLS=[
                "maze-BasisPath",
                "maze-EdgePair",
                "maze-Edge",
                "maze-Node",
            ],
            X_COLUMN="targets",
            Y_COLUMN="coveredRatio",
            ANNOTATE_POINTS=False,
            PLOT_TITLE="test",  # None = generate a title automatically
            TITLE=False,
            X_LABEL=None,  # None = use X_COLUMN
            Y_LABEL=None,  # None = use Y_COLUMN
            FIGURE_SIZE=(7, 5),
            SHOW_LABEL_CONNECTORS=False,  # Draw a short connector only for moved labels.
            GRID=True,
            SHOW_PLOT=False,
            OUTPUT_FILE=f"{FIGURES_PATH}/others_targets_scatter.{file_extension}",
            OUTPUT_DPI=dpi
        )

    benchmark_scatterplot.plot(
        csv_path,
        TOOLS=["maze-PrimePath"],
        X_COLUMN="testLines",
        Y_COLUMN="coveredRatio",
        ANNOTATE_POINTS=True,
        PLOT_TITLE=f"Prime path coverage vs loc",  # None = generate a title automatically
        TITLE=True,
        X_LABEL=None,  # None = use X_COLUMN
        Y_LABEL="Prime path coverage (%)",  # None = use Y_COLUMN
        FIGURE_SIZE=(7, 5),
        SHOW_LABEL_CONNECTORS=True,  # Draw a short connector only for moved labels.
        GRID=True,
        SHOW_PLOT=False,
        OUTPUT_FILE=f"out/scatter_mutkill_prime.{file_extension}",
        OUTPUT_DPI=dpi
    )
