"""
Friedman test (+ Conover post-hoc with Holm correction) for comparing tools on one metric.

Usage:
    python friedman_analysis.py results.csv [output.tex]

Writes three LaTeX tables (booktabs) to the output file:
  1. mean rank per tool (Friedman chi-squared and p-value are in the caption)
  2. all pairwise comparisons (Conover, Holm-adjusted p-values) as a list
  3. the same pairwise p-values as a lower-triangular matrix

Required LaTeX packages: booktabs (and graphicx if RESIZE_MATRIX is True).
"""

import sys

import numpy as np
import pandas as pd
import scikit_posthocs as sp
from scipy import stats

# --------------------------------------------------------------------------- #
# Settings
# --------------------------------------------------------------------------- #
METRIC = "generationTime"          # column that is analysed
TOOL_COLUMN = "tool"                 # column that identifies the tool
# Columns that together identify one block (one "subject") of the Friedman test.
# Rows that share the same block values (e.g. different runs) are averaged.
#   ["benchmark", "class"]         -> mean over runs per class (recommended)
#   ["benchmark", "class", "run"]  -> every run is its own block
BLOCK_COLUMNS = ["benchmark", "class"]
# BLOCK_COLUMNS = ["benchmark", "class", "run"]
TOOLS = None                         # e.g. ["maze-Edge", "maze-EdgePair"]; None = all tools
# TOOLS = [
#     "maze-BasisPath",
#     "maze-EdgePair",
#     "maze-Edge",
#     "maze-Node",
#     "maze-PrimePath",
#     # "maze-SGS",
#     # "maze-FOS+COS",
#     # "randoop",
#     # "evosuite",
#     # "kex",
# ]
# TOOLS = [
#     "maze-FOS+COS-SD",
#     "maze-SGS-SD",
#     "maze-RPS+COS-SD",
#     "maze-BFS-SD",
#     "maze-FOS-SD",
#     # "randoop",
#     "maze-DFS-SD",
#     # "kex",
#     # "evosuite",
# ]
HIGHER_IS_BETTER = False              # True: rank 1 = highest metric value
ALPHA = 0.05                         # significance level (significant p-values are bold)

STAT_DECIMALS = 2                    # decimals for chi-squared
RANK_DECIMALS = 2                    # decimals for mean ranks
P_DECIMALS = 3                       # decimals for p-values (smaller values shown as <0.001)

OUTPUT_FILE = "latex/friedman_results2.tex"  # default output (override with argv[2])
RESIZE_MATRIX = True                 # wrap the matrix in \resizebox{\textwidth}{!}{...}
LABEL_PREFIX = "tab:friedman"        # LaTeX label prefix for the tables


# --------------------------------------------------------------------------- #
# Data
# --------------------------------------------------------------------------- #
def load_blocks(csv_path):
    """Return a DataFrame with one row per block and one column per tool."""
    df = pd.read_csv(csv_path)
    df.columns = df.columns.str.strip()

    required = [TOOL_COLUMN, METRIC, *BLOCK_COLUMNS]
    missing = [c for c in required if c not in df.columns]
    if missing:
        sys.exit(f"Missing column(s) in CSV: {missing}. Available: {list(df.columns)}")

    if TOOLS is not None:
        df = df[df[TOOL_COLUMN].isin(TOOLS)]
    df = df[required].dropna(subset=[METRIC])

    # One value per (block, tool): average over rows that share the same block (e.g. runs)
    wide = df.groupby(BLOCK_COLUMNS + [TOOL_COLUMN])[METRIC].mean().unstack(TOOL_COLUMN)

    n_all = len(wide)
    wide = wide.dropna(axis=0, how="any")  # Friedman needs every tool in every block
    wide.columns.name = None
    print(f"Blocks: {len(wide)} complete of {n_all} ({n_all - len(wide)} dropped, "
          f"tool missing); tools: {wide.shape[1]}")

    if wide.shape[1] < 3:
        sys.exit("The Friedman test needs at least 3 tools.")
    if len(wide) < 2:
        sys.exit("Not enough complete blocks to run the test.")
    return wide


# --------------------------------------------------------------------------- #
# Statistics
# --------------------------------------------------------------------------- #
def run_friedman(wide):
    chi2, p = stats.friedmanchisquare(*[wide[t].to_numpy() for t in wide.columns])
    ranks = wide.rank(axis=1, ascending=not HIGHER_IS_BETTER, method="average")
    mean_ranks = ranks.mean().sort_values(kind="stable")  # best (rank 1) first
    return chi2, p, mean_ranks


def run_posthoc(wide, order):
    """Conover post-hoc test for Friedman, Holm-adjusted p-values, ordered by `order`."""
    data = wide.reset_index(drop=True).astype(float)
    pvals = sp.posthoc_conover_friedman(data, p_adjust="holm")
    return pvals.loc[order, order]


# --------------------------------------------------------------------------- #
# LaTeX helpers
# --------------------------------------------------------------------------- #
_ESCAPES = str.maketrans({
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
    "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
})


def esc(text):
    return str(text).translate(_ESCAPES)


def fmt_p_math(p):
    """p-value for use in math mode (captions)."""
    threshold = 10 ** -P_DECIMALS
    if p < threshold:
        return rf"< {threshold:.{P_DECIMALS}f}"
    return f"= {p:.{P_DECIMALS}f}"

def fmt_p_scientific(p):
    """p-value for use in math mode (captions)."""
    return f"= {p:e}".replace("e-", r"\times 10^{-").replace("e+", r"\times 10^{") + "}"


def fmt_p_cell(p):
    """p-value for a table cell; bold if significant."""
    threshold = 10 ** -P_DECIMALS
    text = rf"\textless{{}}{threshold:.{P_DECIMALS}f}" if p < threshold else f"{p:.{P_DECIMALS}f}"
    return rf"\textbf{{{text}}}" if p < ALPHA else text


def tabular(header, rows, colspec):
    lines = [rf"\begin{{tabular}}{{{colspec}}}", r"\toprule",
             " & ".join(header) + r" \\", r"\midrule"]
    lines += [" & ".join(r) + r" \\" for r in rows]
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines)


def table_env(body, caption, label):
    return "\n".join([r"\begin{table}[htbp]", r"  \centering", body,
                      rf"  \caption{{{caption}}}", rf"  \label{{{label}}}", r"\end{table}"])


# --------------------------------------------------------------------------- #
# Tables
# --------------------------------------------------------------------------- #
def rank_table(chi2, p, mean_ranks, n_blocks):
    rows = [[esc(tool), f"{rank:.{RANK_DECIMALS}f}"] for tool, rank in mean_ranks.items()]
    direction = "highest" if HIGHER_IS_BETTER else "lowest"
    k = len(mean_ranks)
    caption = (rf"Mean rank of each tool on \texttt{{{esc(METRIC)}}} over {n_blocks} blocks "
               rf"(rank 1 = {direction} value). Friedman test: "
               rf"$\chi^2 = {chi2:.{STAT_DECIMALS}f}$, $p {fmt_p_scientific(p)}$.")
    body = tabular(["Tool", "Mean rank"], rows, "lr")
    return table_env(body, caption, f"{LABEL_PREFIX}-ranks-{METRIC}")


def pairwise_list_table(pvals, order):
    rows = []
    for i, a in enumerate(order):
        for b in order[i + 1:]:
            rows.append([esc(a), esc(b), fmt_p_cell(pvals.loc[a, b])])
    caption = (rf"Pairwise comparisons on \texttt{{{esc(METRIC)}}} (Conover post-hoc test, "
               rf"Holm-adjusted $p$-values). Significant values ($p < {ALPHA}$) are in bold.")
    body = tabular(["Tool A", "Tool B", r"Adjusted $p$-value"], rows, "llr")
    return table_env(body, caption, f"{LABEL_PREFIX}-pairwise-{METRIC}")


def pairwise_matrix_table(pvals, order):
    # Strict lower triangle: the first tool has no row and the last tool has no column,
    # so no value is repeated and no empty row/column is printed.
    row_tools, col_tools = order[1:], order[:-1]
    rows = []
    for r in row_tools:
        cells = [fmt_p_cell(pvals.loc[r, c]) if order.index(c) < order.index(r) else ""
                 for c in col_tools]
        rows.append([esc(r)] + cells)
    caption = (rf"Pairwise comparisons on \texttt{{{esc(METRIC)}}} as a matrix (Conover post-hoc "
               rf"test, Holm-adjusted $p$-values). Significant values ($p < {ALPHA}$) are in bold.")
    body = tabular([""] + [esc(c) for c in col_tools], rows, "l" + "c" * len(col_tools))
    if RESIZE_MATRIX:
        body = "\\resizebox{\\textwidth}{!}{%\n" + body + "}"
    return table_env(body, caption, f"{LABEL_PREFIX}-matrix-{METRIC}")


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main():
    if len(sys.argv) < 2:
        sys.exit(f"Usage: {sys.argv[0]} <results.csv> [output.tex]")
    csv_path = sys.argv[1]
    out_path = sys.argv[2] if len(sys.argv) > 2 else OUTPUT_FILE

    wide = load_blocks(csv_path)
    chi2, p, mean_ranks = run_friedman(wide)
    order = list(mean_ranks.index)
    pvals = run_posthoc(wide, order)

    print(f"Friedman: chi2({len(order) - 1}) = {chi2:.4f}, p = {p:.6g}")
    print(mean_ranks.round(RANK_DECIMALS).to_string())

    parts = [
        "% Generated by friedman_analysis.py -- requires \\usepackage{booktabs}"
        + (" and \\usepackage{graphicx}" if RESIZE_MATRIX else ""),
        rank_table(chi2, p, mean_ranks, len(wide)),
        pairwise_list_table(pvals, order),
        pairwise_matrix_table(pvals, order),
    ]
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n\n".join(parts) + "\n")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
