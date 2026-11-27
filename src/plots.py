"""Charts for the Phase 1 exploration."""

from collections import Counter
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import arabic_reshaper
from bidi.algorithm import get_display
from .preprocess import candidates


def rtl(x):
    return get_display(arabic_reshaper.reshape(str(x)))


def plot_exploration(df, lengths, figs):
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.dpi": 140,
        }
    )
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, (c, s) in zip(axes, lengths.items()):
        ax.hist(s, bins=45, color="#147d92")
        ax.set_yscale("log")
        ax.set_title("Summary length" if c == "الملخص" else "Case text length")
        ax.set_xlabel("Arabic tokens")
        ax.set_ylabel("Cases (log scale)")
    fig.tight_layout()
    fig.savefig(figs / "lengths.png")
    plt.close(fig)
    counts = df.Category_English.value_counts().head(10).sort_values()
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.barh(counts.index, counts.values, color="#147d92")
    ax.set_title("Ten largest source categories")
    ax.set_xlabel("Cases")
    fig.tight_layout()
    fig.savefig(figs / "categories.png")
    plt.close(fig)
    common = Counter(
        w for x in df["الملخص"] for w in candidates(x) if " " not in w
    ).most_common(15)[::-1]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh([rtl(w) for w, n in common], [n for w, n in common], color="#147d92")
    ax.set_title("Most frequent summary words after stopword filtering")
    ax.set_xlabel("Occurrences")
    fig.tight_layout()
    fig.savefig(figs / "terms.png")
    plt.close(fig)
