"""Воспроизведение рисунков отчёта в results/figures (исходный config.json)."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter

from analysis import ROOT, analyze, prepare, read_data, settings

TEAL, COPPER, NAVY = "#00776e", "#cd5e24", "#204760"
PALETTE = [TEAL, COPPER, "#6854a1", "#bf9b16", "#3a75c1", "#b73877", "#698620", "#805123"]
METHODS = [("km", "k-средних"), ("hc", "Метод Варда")]
OUT = ROOT / "results" / "figures"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#75909d",
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": "#dbe5e8",
        "grid.linewidth": 0.65,
        "text.color": "#163440",
        "axes.labelcolor": "#163440",
        "ytick.color": "#234152",
        "xtick.color": "#234152",
        "axes.titleweight": "bold",
        "axes.titlesize": 11,
        "legend.fontsize": 9,
        "legend.frameon": False,
    }
)


def save(fig, name):
    for ax in fig.axes:
        for axis in [ax.xaxis, ax.yaxis]:
            if isinstance(axis.get_major_formatter(), matplotlib.ticker.ScalarFormatter):
                axis.set_major_formatter(FuncFormatter(lambda x, pos: f"{x:g}".replace(".", ",")))
    fig.tight_layout(pad=0.75, w_pad=1.1, h_pad=1.1)
    fig.savefig(OUT / (name + ".png"), dpi=240, facecolor="white")
    plt.close(fig)


def chem(f):
    return f.translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"))


def composition(df, z, cfg):
    fig, axes = plt.subplots(2, 3, figsize=(8.6, 4.1))
    for ax, f in zip(axes.flat, cfg["features"]):
        ax.hist(df[f], bins=19, color=TEAL, ec="white", lw=0.4)
        ax.axvline(df[f].median(), color=COPPER, lw=1.7, ls="--")
        ax.set_title(chem(f) + ", %")
        if ax in axes[:, 0]:
            ax.set_ylabel("Число сосудов")
    save(fig, "hist")
    fig, axes = plt.subplots(2, 2, figsize=(8.5, 6.6))
    for ax, pair, scaled in zip(axes.flat, [(0, 1), (2, 3), (0, 2), (3, 4)], [0, 0, 1, 1]):
        i, j = pair
        names = [chem(cfg["features"][v]) for v in pair]
        if scaled:
            a, b = z[:, i], z[:, j]
            names = [f"z[ln({v}/SiO₂)]" for v in names]
        else:
            a, b = [df[cfg["features"][v]] for v in pair]
            names = [v + ", %" for v in names]
        ax.scatter(a, b, s=15, c=NAVY, alpha=0.65, edgecolors="white", linewidths=0.25)
        ax.set(xlabel=names[0], ylabel=names[1])
    save(fig, "pairs")


def quality(r):
    fig, axes = plt.subplots(1, 3, figsize=(8.7, 3))
    for ax, key, name in zip(axes, ["silhouette", "ch", "db"], ["Силуэт ↑", "CH ↑", "DB ↓"]):
        for (method, title), color, marker in zip(METHODS, [TEAL, COPPER], ["o", "s"]):
            values = [row[method][key] for row in r["sweep"]]
            ax.plot(range(2, 9), values, color=color, marker=marker, ms=5, label=title)
        ax.set(xticks=range(2, 9), xlabel="k", title=name)
    axes[1].legend()
    save(fig, "quality")

    fig, ax = plt.subplots(figsize=(8.5, 3.6))
    tree = r["tree"]
    h = sorted((a[1] for a in tree["y"]), reverse=True)
    cut = (h[0] + h[1]) / 2
    for xs, ys in zip(tree["x"], tree["y"]):
        ax.plot(xs, ys, c=NAVY if max(ys) > cut else (COPPER if max(xs) <= 45 else TEAL), lw=2)
    ax.axhline(cut, ls="--", lw=1.25, c="#855321")
    ax.set(
        xticks=list(range(5, 120, 10)),
        xticklabels=tree["counts"],
        xlabel="Число сосудов в каждом из 12 поддеревьев",
        ylabel="Высота слияния",
        ylim=(0, 44),
    )
    ax.grid(False, axis="x")
    save(fig, "tree")

    fig, axes = plt.subplots(1, 2, figsize=(8.5, 3.75))
    for ax, (method, title) in zip(axes, METHODS):
        res = r[method]
        lower = 0
        for group, n in enumerate(res["sizes"]):
            mask = np.array(res["labels"]) == group + 1
            vals = np.sort(np.array(res["samples"])[mask])
            ax.fill_betweenx(np.arange(lower, lower + n), 0, vals, color=PALETTE[group])
            ax.text(-0.025, lower + n / 2, f"К{group + 1}", ha="right", va="center")
            lower += n + 12
        ax.axvline(res["silhouette"], color=NAVY, ls="--")
        ax.axvline(0, color=NAVY, lw=0.7)
        ax.set(yticks=[], xlabel="Силуэт объекта", title=title, xlim=(-0.11, 0.66))
    save(fig, "silhouette")


def projection(r):
    fig, axes = plt.subplots(2, 2, figsize=(8.6, 7.2))
    for col, (m, title) in enumerate(METHODS):
        for row in [0, 1]:
            ax = axes[row, col]
            if row == 0:
                coords = np.array(r["pca"])
                ax.set(title=title, xlabel="ГК1 (47,7 %)", ylabel="ГК2 (29,5 %)")
            else:
                coords = np.array([p[4:6] for p in r["points"]])
                ax.set(xlabel="Na₂O, %", ylabel="CaO, %")
            for j, n in enumerate(r[m]["sizes"]):
                a = coords[np.array(r[m]["labels"]) == j + 1]
                ax.scatter(
                    *a.T,
                    s=19,
                    edgecolors="white",
                    linewidth=0.3,
                    color=PALETTE[j],
                    alpha=0.79,
                    label=f"К{j + 1} ({n})",
                    marker=["o", "^"][j],
                )
            ax.scatter(*coords[141], s=112, facecolors="none", edgecolors="#152a39", linewidths=1.3)
            ax.annotate(
                "№ 142",
                xy=coords[141],
                xytext=(-46, -30 if row else 35),
                textcoords="offset points",
                arrowprops={"arrowstyle": "->", "color": NAVY},
                bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.9, "pad": 1},
            )
            ax.legend(loc="upper left" if row == 0 else "upper right")
    save(fig, "projection")


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    cfg = settings()
    if (
        len(cfg["features"]) != 6
        or cfg["transform"] != "alr"
        or cfg["k"] != 2
        or cfg["linkage"] != "ward"
    ):
        raise ValueError("Для рисунков отчёта верните исходный config.json.")
    df = read_data()
    _, z = prepare(df, cfg)
    r = analyze(cfg)
    composition(df, z, cfg)
    quality(r)
    projection(r)


if __name__ == "__main__":
    main()
