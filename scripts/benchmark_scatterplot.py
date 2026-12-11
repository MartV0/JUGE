"""Scatter plot for one or more tools, with de-overlapped benchmark labels.

Usage:
    python scatter_benchmark.py results.csv

Requires:
    pandas, numpy, matplotlib, and tool_colors.py in the same directory.

Install dependencies with:
    pip install pandas numpy matplotlib
"""

from pathlib import Path
import re
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from matplotlib.transforms import Bbox
from matplotlib.lines import Line2D

from settings import TOOL_COLORS, LABELS_NAME


# ============================================================
# Helper functions
# ============================================================

def find_broken_axis_limits(values: np.ndarray, factor: float):
    """Return (main_limits, outlier_limits) if the maximum is an outlier.

    Detection uses max(value) / second_largest_distinct_value. The ratio
    is intended for non-negative metrics such as times, counts and ratios.
    For data whose second-largest distinct value is negative, no break is
    applied because that ratio is not meaningful.
    """
    finite_values = np.asarray(values, dtype=float)
    finite_values = finite_values[np.isfinite(finite_values)]
    unique_values = np.unique(finite_values)

    if unique_values.size < 2:
        return None

    largest = float(unique_values[-1])
    second_largest = float(unique_values[-2])

    if second_largest > 0:
        ratio = largest / second_largest
    elif second_largest == 0 and largest > 0:
        ratio = np.inf
    else:
        return None

    if ratio < factor:
        return None

    core_min = float(np.min(finite_values[finite_values < largest]))
    core_span = second_largest - core_min

    # Handle a cluster where all non-maximum observations have the same value.
    scale = max(abs(second_largest), abs(largest) * 0.05, 1.0)
    if core_span <= 0:
        core_span = scale

    main_padding = max(core_span * 0.05, abs(second_largest) * 0.02, 1e-9)
    main_limits = (core_min - main_padding, second_largest + main_padding)

    outlier_half_span = max(core_span * 0.20, abs(largest) * 0.01, 1e-9)
    outlier_limits = (
        largest - outlier_half_span,
        largest + outlier_half_span,
    )

    # Do not create overlapping segments. This can occur for unusual
    # signed or tightly clustered input data.
    if outlier_limits[0] <= main_limits[1]:
        return None

    return main_limits, outlier_limits


def add_points_and_labels(
    ax, data, selected_tools, TOOL_COLUMN, BENCHMARK_COLUMN,
    X_COLUMN, Y_COLUMN, ANNOTATE_POINTS, TOOL_COLORS, MARKER_SIZE,
    LABEL_INITIAL_OFFSET_POINTS, LABEL_FONT_SIZE, LOGARITMIC_X, LOGARITMIC_Y,
):
    """Draw one colored point series per tool and annotate each benchmark."""
    if data.empty:
        return [], np.array([]), np.array([]), []

    if LOGARITMIC_X:
        ax.set_xscale("log")
    if LOGARITMIC_Y:
        ax.set_yscale("log")

    texts = []
    annotated_x = []
    annotated_y = []
    annotation_colors = []
    multiple_tools = len(selected_tools) > 1

    for tool in selected_tools:
        tool_data = data.loc[data[TOOL_COLUMN] == tool]
        if tool_data.empty:
            continue

        colors = TOOL_COLORS[tool]
        x_values = tool_data[X_COLUMN].to_numpy(dtype=float)
        y_values = tool_data[Y_COLUMN].to_numpy(dtype=float)

        ax.scatter(
            x_values,
            y_values,
            s=MARKER_SIZE,
            marker="o",
            facecolor=colors["fill"],
            edgecolor=colors["line"],
            linewidth=1.3,
            zorder=3,
            label=tool if multiple_tools else None,
        )

        if ANNOTATE_POINTS:
            for _, row in tool_data.iterrows():
                benchmark_label = str(row[BENCHMARK_COLUMN])
                # Add the tool name only when several tools are shown, so
                # otherwise the single-tool labels remain exactly as before.
                if multiple_tools:
                    benchmark_label = f"{benchmark_label} ({tool})"

                text = ax.annotate(
                    benchmark_label,
                    xy=(row[X_COLUMN], row[Y_COLUMN]),
                    xytext=LABEL_INITIAL_OFFSET_POINTS,
                    textcoords="offset points",
                    fontsize=LABEL_FONT_SIZE,
                    color=colors["line"],
                    ha="left",
                    va="bottom",
                    zorder=4,
                )
                texts.append(text)
                annotated_x.append(float(row[X_COLUMN]))
                annotated_y.append(float(row[Y_COLUMN]))
                annotation_colors.append(colors)

    return (
        texts,
        np.asarray(annotated_x, dtype=float),
        np.asarray(annotated_y, dtype=float),
        annotation_colors,
    )


def bbox_overlap_area(first: Bbox, second: Bbox) -> float:
    """Return the pixel area shared by two bounding boxes."""
    width = max(0.0, min(first.x1, second.x1) - max(first.x0, second.x0))
    height = max(0.0, min(first.y1, second.y1) - max(first.y0, second.y0))
    return width * height


def padded_bbox(bbox: Bbox, padding_pixels: float) -> Bbox:
    """Expand a text bounding box by a small amount on every side."""
    return Bbox.from_extents(
        bbox.x0 - padding_pixels,
        bbox.y0 - padding_pixels,
        bbox.x1 + padding_pixels,
        bbox.y1 + padding_pixels,
    )


def make_candidate_offsets(max_distance: float, step: float):
    """Create small, deterministic offsets ordered by distance from origin.

    Vertical movements are preferred over horizontal movements when their
    distances are equal, which tends to preserve the visual association
    between a benchmark label and its point.
    """
    if max_distance <= 0 or step <= 0:
        return []

    count = int(np.floor(max_distance / step))
    candidates = []

    for dx_index in range(-count, count + 1):
        for dy_index in range(-count, count + 1):
            dx = dx_index * step
            dy = dy_index * step
            distance = float(np.hypot(dx, dy))

            if distance <= max_distance + 1e-9 and distance > 0:
                candidates.append((dx, dy, distance))

    # Prefer the smallest displacement, then vertical, then upward moves.
    candidates.sort(
        key=lambda item: (
            item[2],
            abs(item[0]),
            -item[1],
        )
    )
    return candidates


def adjust_labels(
    ax, texts, x_values, y_values, annotation_colors, ANNOTATE_POINTS,
    MARKER_SIZE, LABEL_OVERLAP_PADDING_POINTS,
    MAX_LABEL_DISPLACEMENT_POINTS, LABEL_ADJUST_STEP_POINTS,
    SHOW_LABEL_CONNECTORS, LABEL_ARROW_WIDTH,
):
    """Move only overlapping labels, with a strict displacement limit.

    Unlike force-based label layout, this routine does not repel labels from
    every data point or spread the whole label set. It first checks the
    rendered text boxes. A label is moved only if it overlaps another label
    or a different data marker, and its final offset remains within
    MAX_LABEL_DISPLACEMENT_POINTS of its original offset.
    """
    if not ANNOTATE_POINTS:
        return
    if not texts:
        return

    fig = ax.figure
    # Ensure layout, transforms and text extents are current.
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()

    points_display = ax.transData.transform(np.column_stack((x_values, y_values)))

    # Approximate each circular scatter marker by its displayed bounding box.
    marker_radius_points = np.sqrt(MARKER_SIZE / np.pi)
    marker_radius_pixels = marker_radius_points * fig.dpi / 72.0
    point_boxes = [
        Bbox.from_bounds(
            point[0] - marker_radius_pixels,
            point[1] - marker_radius_pixels,
            2 * marker_radius_pixels,
            2 * marker_radius_pixels,
        )
        for point in points_display
    ]

    padding_pixels = LABEL_OVERLAP_PADDING_POINTS * fig.dpi / 72.0
    axes_box = ax.get_window_extent(renderer=renderer)
    candidate_offsets = make_candidate_offsets(
        MAX_LABEL_DISPLACEMENT_POINTS,
        LABEL_ADJUST_STEP_POINTS,
    )

    # Keep a copy of every original annotation offset. All candidate
    # positions are calculated from this baseline, never cumulatively.
    original_positions = [tuple(text.get_position()) for text in texts]
    moved = [False] * len(texts)

    def current_label_box(index):
        return padded_bbox(
            texts[index].get_window_extent(renderer=renderer),
            padding_pixels,
        )

    def overlap_cost(index, candidate_box):
        """Measure overlap with other labels and other data markers."""
        cost = 0.0

        for other_index in range(len(texts)):
            if other_index == index:
                continue
            cost += bbox_overlap_area(
                candidate_box,
                current_label_box(other_index),
            )

        for point_index, point_box in enumerate(point_boxes):
            # A label should not be penalized for being next to its own dot.
            if point_index == index:
                continue
            cost += bbox_overlap_area(candidate_box, point_box)

        return cost

    def outside_axes_penalty(text_box):
        """Penalize candidate text boxes that extend outside this panel."""
        overflow = (
            max(0.0, axes_box.x0 - text_box.x0)
            + max(0.0, text_box.x1 - axes_box.x1)
            + max(0.0, axes_box.y0 - text_box.y0)
            + max(0.0, text_box.y1 - axes_box.y1)
        )
        return overflow * max(axes_box.width, axes_box.height, 1.0) * 10.0

    for index, text in enumerate(texts):
        original_x, original_y = original_positions[index]
        original_box = current_label_box(index)
        original_overlap = overlap_cost(index, original_box)

        # No collision: do not touch the label at all.
        if original_overlap <= 0:
            continue

        best_position = (original_x, original_y)
        best_cost = original_overlap + outside_axes_penalty(original_box)
        resolved = False

        # Candidate offsets are ordered nearest-first. Stop at the first
        # nearby position with no overlap and which remains inside the panel.
        for dx, dy, _distance in candidate_offsets:
            candidate_position = (original_x + dx, original_y + dy)
            text.set_position(candidate_position)
            candidate_box = current_label_box(index)
            candidate_overlap = overlap_cost(index, candidate_box)
            candidate_cost = candidate_overlap + outside_axes_penalty(candidate_box)

            if candidate_overlap <= 0 and outside_axes_penalty(candidate_box) <= 0:
                best_position = candidate_position
                best_cost = candidate_cost
                resolved = True
                break

            # If no candidate fully resolves the collision, retain the one
            # with the smallest remaining overlap; displacement breaks ties.
            if candidate_cost < best_cost - 1e-9:
                best_position = candidate_position
                best_cost = candidate_cost

        text.set_position(best_position)
        moved[index] = best_position != original_positions[index]

    # Draw short leader lines only for labels that actually moved, and only
    # when explicitly enabled. The line ends at the label's final offset.
    if SHOW_LABEL_CONNECTORS:
        for index, (text, was_moved) in enumerate(zip(texts, moved)):
            if not was_moved:
                continue
            ax.annotate(
                "",
                xy=(x_values[index], y_values[index]),
                xytext=text.get_position(),
                xycoords="data",
                textcoords="offset points",
                arrowprops={
                    "arrowstyle": "-",
                    "color": annotation_colors[index]["line"],
                    "lw": LABEL_ARROW_WIDTH,
                    "alpha": 0.45,
                    "shrinkA": 2,
                    "shrinkB": 4,
                },
                zorder=2,
            )

    fig.canvas.draw()


def draw_x_break_marks(left_ax, right_ax):
    """Draw diagonal marks where the x-axis is broken."""
    mark = 0.012
    style = {"color": "black", "clip_on": False, "linewidth": 1.0}

    # Marks at the bottom and top of the gap.
    left_ax.plot(
        (1 - mark, 1 + mark), (-mark, mark), transform=left_ax.transAxes, **style
    )
    right_ax.plot((-mark, mark), (-mark, mark), transform=right_ax.transAxes, **style)
    left_ax.plot(
        (1 - mark, 1 + mark), (1 - mark, 1 + mark), transform=left_ax.transAxes, **style
    )
    right_ax.plot(
        (-mark, mark), (1 - mark, 1 + mark), transform=right_ax.transAxes, **style
    )


def draw_y_break_marks(top_ax, bottom_ax):
    """Draw diagonal marks where the y-axis is broken."""
    mark = 0.012
    style = {"color": "black", "clip_on": False, "linewidth": 1.0}

    # Marks on the left and right sides of the gap.
    top_ax.plot((-mark, mark), (-mark, mark), transform=top_ax.transAxes, **style)
    bottom_ax.plot(
        (-mark, mark), (1 - mark, 1 + mark), transform=bottom_ax.transAxes, **style
    )
    top_ax.plot(
        (1 - mark, 1 + mark), (-mark, mark), transform=top_ax.transAxes, **style
    )
    bottom_ax.plot(
        (1 - mark, 1 + mark),
        (1 - mark, 1 + mark),
        transform=bottom_ax.transAxes,
        **style,
    )


def padded_limits(values: np.ndarray):
    """Return sensible limits with a small margin around all values."""
    low = float(np.min(values))
    high = float(np.max(values))
    span = high - low
    padding = span * 0.05 if span > 0 else max(abs(high) * 0.05, 1.0)
    return low - padding, high + padding

t = {}

def plot(
    csv_path,
    # Select one or more tools to display.
    # A one-item list produces the same single-tool style as before.
    # TOOLS = ["maze-PrimePath"]
    # TOOLS = ["maze-EdgePair"]
    TOOLS=[
        # "maze-BasisPath",
        # "maze-EdgePair",
        "maze-Edge",
        # "maze-Node",
        # "maze-PrimePath",
        # "maze-SGS",
        # "maze-FOS+COS",
        # "randoop",
        # "evosuite",
        # "kex",
    ],
    # Example: TOOLS = ["maze-PrimePath", "maze-Edge", "evosuite"]
    # CSV columns.
    TOOL_COLUMN="tool",
    BENCHMARK_COLUMN="benchmark",
    # Choose any numeric CSV columns for the axes.
    X_COLUMN="conditionsCoverageRatio",
    Y_COLUMN="coveredRatio",
    ANNOTATE_POINTS=True,
    # If a tool has multiple rows for one benchmark, combine them into
    # one point using this aggregation: "mean" or "median".
    AGGREGATION="mean",
    # Broken-axis settings.
    # Enable at most one axis at a time. A break is applied only when the
    # largest DISTINCT value is at least BREAK_AXIS_FACTOR times the
    # second-largest distinct value (for non-negative, positive-scale data).
    BREAK_X_AXIS=False,
    BREAK_Y_AXIS=False,
    BREAK_AXIS_FACTOR=5.0,
    LOGARITMIC_Y=False,
    LOGARITMIC_X=False,
    # Relative size of the ordinary (lower-value) segment versus the
    # compressed high-value segment. For example, 3.0 gives the main
    # segment roughly three times the width/height of the high segment.
    BREAK_AXIS_PANEL_RATIO=3.0,
    # Plot appearance.
    PLOT_TITLE=None,  # None = generate a title automatically
    TITLE=False,
    X_LABEL=None,  # None = use X_COLUMN
    Y_LABEL=None,  # None = use Y_COLUMN
    FIGURE_SIZE=(7, 5),
    MARKER_SIZE=65,
    LABEL_FONT_SIZE=8,
    LABEL_INITIAL_OFFSET_POINTS=(4, 4),
    # Labels are left exactly at LABEL_INITIAL_OFFSET_POINTS unless they overlap.
    # When adjustment is needed, they may move by at most this many points
    # from their original position. Keep this small to avoid a scattered look.
    MAX_LABEL_DISPLACEMENT_POINTS=6.0,
    LABEL_ADJUST_STEP_POINTS=1.5,
    LABEL_OVERLAP_PADDING_POINTS=1.0,
    SHOW_LABEL_CONNECTORS=True,  # Draw a short connector only for moved labels.
    LABEL_ARROW_WIDTH=0.7,  # Used only when SHOW_LABEL_CONNECTORS is True.
    GRID=True,
    SHOW_PLOT=False,
    OUTPUT_FILE="out/scatterplot.pdf",
    TOOL_COLORS=TOOL_COLORS,
    OUTPUT_DPI=600
):
    if X_COLUMN == Y_COLUMN:
        print("Error: X_COLUMN and Y_COLUMN must be different columns.")
        sys.exit(1)

    if AGGREGATION not in {"mean", "median"}:
        print("Error: AGGREGATION must be either 'mean' or 'median'.")
        sys.exit(1)

    if BREAK_X_AXIS and BREAK_Y_AXIS:
        print("Error: Enable BREAK_X_AXIS or BREAK_Y_AXIS, not both at once.")
        sys.exit(1)

    if BREAK_AXIS_FACTOR <= 1:
        print("Error: BREAK_AXIS_FACTOR must be greater than 1.")
        sys.exit(1)

    if BREAK_AXIS_PANEL_RATIO <= 0:
        print("Error: BREAK_AXIS_PANEL_RATIO must be greater than 0.")
        sys.exit(1)

    if MAX_LABEL_DISPLACEMENT_POINTS < 0:
        print("Error: MAX_LABEL_DISPLACEMENT_POINTS cannot be negative.")
        sys.exit(1)

    if LABEL_ADJUST_STEP_POINTS <= 0:
        print("Error: LABEL_ADJUST_STEP_POINTS must be greater than 0.")
        sys.exit(1)

    try:
        df = pd.read_csv(csv_path)
    except Exception as exc:
        print(f"Error reading CSV file '{csv_path}': {exc}")
        sys.exit(1)

    required_columns = [TOOL_COLUMN, BENCHMARK_COLUMN, X_COLUMN, Y_COLUMN]
    missing_columns = [
        column for column in required_columns if column not in df.columns
    ]

    if missing_columns:
        print(f"Error: Missing CSV columns: {missing_columns}")
        sys.exit(1)

    if not isinstance(TOOLS, (list, tuple)) or not TOOLS:
        print("Error: TOOLS must be a non-empty list or tuple of tool names.")
        sys.exit(1)

    if len(set(TOOLS)) != len(TOOLS):
        print("Error: TOOLS contains duplicate tool names.")
        sys.exit(1)

    missing_color_tools = [tool for tool in TOOLS if tool not in TOOL_COLORS]
    if missing_color_tools:
        print(
            "Error: No colors configured for these tools in tool_colors.py: "
            f"{missing_color_tools}"
        )
        sys.exit(1)

    # ============================================================
    # Filter and prepare data
    # ============================================================

    # Keep only the selected tools. Convert tool names to strings so that
    # matching behaves consistently even if the CSV inferred a different dtype.
    df[TOOL_COLUMN] = df[TOOL_COLUMN].astype(str)
    available_tools = set(df[TOOL_COLUMN].dropna().unique())
    missing_tools = [tool for tool in TOOLS if tool not in available_tools]

    if missing_tools:
        available = sorted(available_tools)
        print(f"Error: Tool(s) not found in the CSV: {missing_tools}")
        print(f"Available tools: {', '.join(available)}")
        sys.exit(1)

    tool_df = df.loc[df[TOOL_COLUMN].isin(TOOLS)].copy()

    # Convert both plotted columns to numeric values.
    for column in (X_COLUMN, Y_COLUMN):
        tool_df[column] = pd.to_numeric(tool_df[column], errors="coerce")
        tool_df[column] = tool_df[column].replace([np.inf, -np.inf], np.nan)

    # Remove rows that cannot be plotted or labelled.
    tool_df = tool_df.dropna(subset=[BENCHMARK_COLUMN, X_COLUMN, Y_COLUMN])

    if tool_df.empty:
        print(f"Error: Selected tools have no valid data for the selected axes.")
        sys.exit(1)

    # Guarantee one point per tool/benchmark combination. If a tool has
    # multiple rows for one benchmark, aggregate X and Y independently.
    number_of_rows = len(tool_df)
    aggregated_groups = []
    for tool in TOOLS:
        one_tool = tool_df.loc[tool_df[TOOL_COLUMN] == tool]
        if one_tool.empty:
            print(f"Error: Tool '{tool}' has no valid data for the selected axes.")
            sys.exit(1)

        grouped = (
            one_tool.groupby(BENCHMARK_COLUMN, sort=False)[[X_COLUMN, Y_COLUMN]]
            .agg(AGGREGATION)
            .reset_index()
        )
        grouped.insert(0, TOOL_COLUMN, tool)
        aggregated_groups.append(grouped)

    plot_df = pd.concat(aggregated_groups, ignore_index=True)

    if plot_df.empty:
        print("Error: No benchmark data remains after aggregation.")
        sys.exit(1)

    if number_of_rows > len(plot_df):
        print(
            f"Note: Aggregated {number_of_rows} rows into "
            f"{len(plot_df)} tool/benchmark points using '{AGGREGATION}'."
        )

    # ============================================================
    # Determine whether either axis needs a break
    # ============================================================

    x_break_limits = None
    y_break_limits = None

    if BREAK_X_AXIS:
        x_break_limits = find_broken_axis_limits(
            plot_df[X_COLUMN].to_numpy(), BREAK_AXIS_FACTOR
        )
        if x_break_limits is None:
            print(
                f"Note: No x-axis break applied; the largest distinct value "
                f"does not exceed the second-largest by a factor of "
                f"{BREAK_AXIS_FACTOR:g}, or the values are unsuitable for ratio detection."
            )

    if BREAK_Y_AXIS:
        y_break_limits = find_broken_axis_limits(
            plot_df[Y_COLUMN].to_numpy(), BREAK_AXIS_FACTOR
        )
        if y_break_limits is None:
            print(
                f"Note: No y-axis break applied; the largest distinct value "
                f"does not exceed the second-largest by a factor of "
                f"{BREAK_AXIS_FACTOR:g}, or the values are unsuitable for ratio detection."
            )

    # ============================================================
    # Create scatter plot
    # ============================================================

    if len(TOOLS) == 1:
        # Keep the original single-tool title exactly the same.
        default_title = f"{TOOLS[0]}: {Y_COLUMN} vs. {X_COLUMN}"
    else:
        default_title = f"{Y_COLUMN} vs. {X_COLUMN} by tool"

    title = PLOT_TITLE or default_title
    x_label = X_LABEL or LABELS_NAME[X_COLUMN] or X_COLUMN
    y_label = Y_LABEL or LABELS_NAME[Y_COLUMN] or Y_COLUMN

    # Create either a standard plot or a two-panel broken-axis plot.
    if x_break_limits is not None:
        (x_main_limits, x_outlier_limits) = x_break_limits

        fig = plt.figure(figsize=FIGURE_SIZE)
        grid_spec = fig.add_gridspec(
            1,
            2,
            width_ratios=[BREAK_AXIS_PANEL_RATIO, 1],
            wspace=0.06,
        )
        ax_main = fig.add_subplot(grid_spec[0, 0])
        ax_outlier = fig.add_subplot(grid_spec[0, 1], sharey=ax_main)
        axes_to_plot = [ax_main, ax_outlier]

        # All observations except the maximum are in the main panel.
        max_x = plot_df[X_COLUMN].max()
        main_data = plot_df.loc[plot_df[X_COLUMN] < max_x]
        outlier_data = plot_df.loc[plot_df[X_COLUMN] == max_x]

        panel_data = [main_data, outlier_data]
        ax_main.set_xlim(*x_main_limits)
        ax_outlier.set_xlim(*x_outlier_limits)
        ax_main.set_ylim(*padded_limits(plot_df[Y_COLUMN].to_numpy()))

        ax_outlier.tick_params(axis="y", labelleft=False)
        ax_outlier.spines["left"].set_visible(False)
        ax_main.spines["right"].set_visible(False)
        draw_x_break_marks(ax_main, ax_outlier)

        if TITLE:
            fig.suptitle(title)
        fig.supxlabel(x_label)
        fig.supylabel(y_label)

    elif y_break_limits is not None:
        (y_main_limits, y_outlier_limits) = y_break_limits

        fig = plt.figure(figsize=FIGURE_SIZE)
        grid_spec = fig.add_gridspec(
            2,
            1,
            height_ratios=[1, BREAK_AXIS_PANEL_RATIO],
            hspace=0.06,
        )
        ax_outlier = fig.add_subplot(grid_spec[0, 0])
        ax_main = fig.add_subplot(grid_spec[1, 0], sharex=ax_outlier)
        axes_to_plot = [ax_outlier, ax_main]

        # All observations except the maximum are in the main panel.
        max_y = plot_df[Y_COLUMN].max()
        main_data = plot_df.loc[plot_df[Y_COLUMN] < max_y]
        outlier_data = plot_df.loc[plot_df[Y_COLUMN] == max_y]

        panel_data = [outlier_data, main_data]
        ax_main.set_ylim(*y_main_limits)
        ax_outlier.set_ylim(*y_outlier_limits)
        ax_main.set_xlim(*padded_limits(plot_df[X_COLUMN].to_numpy()))

        ax_outlier.tick_params(axis="x", labelbottom=False)
        ax_main.spines["top"].set_visible(False)
        ax_outlier.spines["bottom"].set_visible(False)
        draw_y_break_marks(ax_outlier, ax_main)

        if TITLE:
            fig.suptitle(title)
        fig.supxlabel(x_label)
        fig.supylabel(y_label)

    else:
        fig, ax_main = plt.subplots(figsize=FIGURE_SIZE)
        axes_to_plot = [ax_main]
        panel_data = [plot_df]

        if TITLE:
            ax_main.set_title(title)
        ax_main.set_xlabel(x_label)
        ax_main.set_ylabel(y_label)
        ax_main.margins(x=0.12, y=0.12)

    # Draw each panel's points and labels, then minimally adjust only collisions.
    # Each broken-axis panel is handled independently, and label movement is
    # strictly limited relative to each label's original offset.
    panel_annotations = []
    for ax, data in zip(axes_to_plot, panel_data):
        texts, x_values, y_values, annotation_colors = add_points_and_labels(
            ax, data, TOOLS, TOOL_COLUMN, BENCHMARK_COLUMN, X_COLUMN, Y_COLUMN,
            ANNOTATE_POINTS, TOOL_COLORS, MARKER_SIZE,
            LABEL_INITIAL_OFFSET_POINTS, LABEL_FONT_SIZE,
            LOGARITMIC_X, LOGARITMIC_Y,
        )
        panel_annotations.append((ax, texts, x_values, y_values, annotation_colors))

        if GRID:
            ax.grid(axis="both", linestyle="--", alpha=0.5, zorder=0)

    # Add a legend only for multi-tool plots. A single-tool plot therefore keeps
    # the same uncluttered appearance as the original script.
    if len(TOOLS) > 1:
        legend_handles = [
            Line2D(
                [0],
                [0],
                marker="o",
                linestyle="None",
                markersize=np.sqrt(MARKER_SIZE),
                markerfacecolor=TOOL_COLORS[tool]["fill"],
                markeredgecolor=TOOL_COLORS[tool]["line"],
                markeredgewidth=1.3,
                label=tool,
            )
            for tool in TOOLS
        ]
        ax_main.legend(handles=legend_handles, title=TOOL_COLUMN, loc="best")

    # Layout first so text bounding boxes are measured in their final positions.
    if x_break_limits is not None or y_break_limits is not None:
        # tight_layout can give warnings with shared-axis GridSpec layouts.
        fig.subplots_adjust(left=0.12, right=0.97, bottom=0.12, top=0.90)
    else:
        fig.tight_layout()

    for ax, texts, x_values, y_values, annotation_colors in panel_annotations:
        adjust_labels(
            ax, texts, x_values, y_values, annotation_colors, ANNOTATE_POINTS,
            MARKER_SIZE, LABEL_OVERLAP_PADDING_POINTS,
            MAX_LABEL_DISPLACEMENT_POINTS, LABEL_ADJUST_STEP_POINTS,
            SHOW_LABEL_CONNECTORS, LABEL_ARROW_WIDTH,
        )

    # ============================================================
    # Save PDF to the output directory
    # ============================================================

    output_path = OUTPUT_FILE

    if OUTPUT_FILE is not None:
        try:
            fig.savefig(output_path, bbox_inches="tight", dpi=OUTPUT_DPI)
        except Exception as exc:
            print(f"Error saving plot to '{output_path}': {exc}")
            plt.close(fig)
            sys.exit(1)

    print(f"Plot saved to: {output_path}")
    if len(TOOLS) == 1:
        print(f"Tool: {TOOLS[0]}")
    else:
        print(f"Tools: {', '.join(TOOLS)}")
    print(f"Tool/benchmark points plotted: {len(plot_df)}")

    if x_break_limits is not None:
        print(f"X-axis break applied (factor threshold: {BREAK_AXIS_FACTOR:g}).")
    elif y_break_limits is not None:
        print(f"Y-axis break applied (factor threshold: {BREAK_AXIS_FACTOR:g}).")

    if SHOW_PLOT:
        plt.show()

    plt.close(fig)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: python {sys.argv[0]} <csv_file>")
        sys.exit(1)

    csv_file = sys.argv[1]

    plot(csv_file, SHOW_PLOT=True)
