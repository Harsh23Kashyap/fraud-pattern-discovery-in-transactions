"""Heatmaps in the layout of the paper's Figure 2a: y is the number of transactions, x the paired feature.

Each cell is one distinct (x, y) value pair, coloured by how many units share it (log colour scale),
on log-log axes. Medians are continuous, so the Small-$ panel bins x at 20 bins per decade.
"""
import numpy as np

MEDIAN_BINS_PER_DECADE = 20


def cells(table, heatmap):
    n = table["n"]
    if heatmap == "MG-t":
        keep = n >= 2
        x, y = table["dg"][keep], n[keep]
    elif heatmap == "MG-$":
        x, y = table["da"], n
    elif heatmap == "Small-$":
        med = np.maximum(table["median"], 0.01)
        x = 10 ** (np.floor(np.log10(med) * MEDIAN_BINS_PER_DECADE) / MEDIAN_BINS_PER_DECADE)
        y = n
    else:
        raise ValueError(heatmap)
    pairs, count = np.unique(np.column_stack([x, y]), axis=0, return_counts=True)
    return {"x": pairs[:, 0], "y": pairs[:, 1], "count": count, "units": int(len(x)),
            "units_not_shown": int(len(n) - len(x))}


XLABEL = {"MG-t": "# distinct inter-arrival times (minutes)", "MG-$": "# distinct amounts",
          "Small-$": "Median amount (USD, floored at 0.01)"}


def render(path, table, title, lines_fitted=None, marks=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), constrained_layout=True)
    for ax, h in zip(axes, ("MG-t", "MG-$", "Small-$")):
        c = cells(table, h)
        order = np.argsort(c["count"], kind="stable")
        sc = ax.scatter(c["x"][order], c["y"][order], c=c["count"][order], s=7, marker="s", linewidths=0,
                        cmap="viridis", norm=LogNorm(vmin=1, vmax=max(2, int(c["count"].max()))))
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel(XLABEL[h])
        ax.set_ylabel("Number of transactions")
        ax.set_title(h)
        ax.grid(True, which="major", alpha=0.3)
        if lines_fitted is not None:
            line = lines_fitted[h]
            ys = np.unique(np.geomspace(2 if h == "MG-t" else 1, c["y"].max(), 200).round())
            xs_fit = ys - 1 if h == "MG-t" else ys
            ax.plot(line["C"] * xs_fit ** line["theta"], ys, color="black", lw=1, label="fitted line")
        if marks is not None and h in marks and len(marks[h]["x"]):
            ax.scatter(marks[h]["x"], marks[h]["y"], s=40, facecolors="none", edgecolors="red", lw=1,
                       label=marks.get("label", "planted"))
        if lines_fitted is not None or marks is not None:
            ax.legend(loc="lower right", fontsize=8)
        fig.colorbar(sc, ax=ax, label="units (log scale)")
    fig.suptitle(title)
    fig.savefig(path, dpi=130)
    plt.close(fig)
