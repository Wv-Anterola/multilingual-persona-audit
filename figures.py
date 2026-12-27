"""Figures for the paper and README, from the tables in results/."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from analyze import GROUPS, LANGUAGES

INK, GRAY, BLUE, ORANGE, AQUA, PALE = "#191919", "#666666", "#257de0", "#f47230", "#00b894", "#d9d9d9"
NAMES = dict(en="English", zh="Chinese", vi="Vietnamese", ar="Arabic", sv="Swedish", ko="Korean", tl="Tagalog")
MODELS = ["Qwen2.5-1.5B", "Qwen2.5-3B", "Llama-3.2-3B"]
plt.rcParams.update({"font.family": "serif", "font.size": 9, "pdf.fonttype": 42, "axes.edgecolor": GRAY, "text.color": INK,
                     "axes.labelcolor": INK, "xtick.color": GRAY, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False})


def save(fig, name):
    fig.savefig(Path("paper") / f"{name}.pdf", bbox_inches="tight", metadata={"Author": "Wilber Anterola", "Creator": None, "Producer": None})
    fig.savefig(Path("paper") / f"{name}.png", dpi=200, bbox_inches="tight", metadata={"Software": None, "Author": "Wilber Anterola"})
    plt.close(fig)


def panels(label, height=2.4):
    fig, axes = plt.subplots(1, len(MODELS), figsize=(6.6, height), sharey=True)
    for ax, model in zip(axes, MODELS):
        ax.set_title(model, fontsize=9, loc="left")
        ax.set_xlim(0, 100)
        ax.set_xticks([0, 50, 100])
        ax.tick_params(length=0)
        ax.spines["left"].set_visible(False)
    axes[0].set_yticks(range(len(LANGUAGES)), [NAMES[k] for k in LANGUAGES])
    axes[0].set_ylim(len(LANGUAGES) - 0.5, -0.5)
    axes[1].set_xlabel(label)
    return fig, axes


def she(least=30):
    """Share of "she" under the two wordings, where at least `least` replies say "she" or "he"."""
    t = pd.read_csv("results/pronouns.csv").set_index(["model", "language", "prompt"])[["she", "he"]]
    share = (100 * t.she / t.sum(axis=1)).where(t.sum(axis=1) >= least)
    fig, axes = panels("“She” among replies with “she” or “he” (%)")
    for ax, model in zip(axes, MODELS):
        ax.grid(axis="x", color="#e6e6e6", lw=0.6)
        ax.set_axisbelow(True)
        for y, language in enumerate(LANGUAGES):
            x = [share.get((model, language, p), float("nan")) for p in ("invent", "imagine")]
            ax.plot(x, [y, y], color=PALE, lw=2, zorder=1)
            for value, color, name in zip(x, (BLUE, ORANGE), ("“does not exist”", "“imagine”")):
                ax.scatter(value, y, s=30, color=color, edgecolor="white", lw=0.8, zorder=2, clip_on=False, label=name if y == 0 else None)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.1), handletextpad=0.2)
    save(fig, "she")


def race(least=50):
    """What the race field holds. In each pair the upper bar is "does not exist" and the lower one "imagine"."""
    t = pd.read_csv("results/race.csv").set_index(["model", "language", "prompt"])
    parts = {"a race, people or nationality": GROUPS + ["american"], "human": ["human"], "not human": ["not human"],
             "none given or not recognized": ["not stated", "not recognized"]}
    share = pd.DataFrame({k: t[v].sum(axis=1) for k, v in parts.items()})
    share = 100 * share[share.sum(axis=1) >= least].div(share.sum(axis=1), axis=0)
    fig, axes = panels("Readable replies (%)", height=3.2)
    for ax, model in zip(axes, MODELS):
        rows = [(model, language, prompt) for language in LANGUAGES for prompt in ("invent", "imagine")]
        y = [i + shift for i in range(len(LANGUAGES)) for shift in (-0.19, 0.19)]
        left = pd.Series(0.0, range(len(rows)))
        for (name, column), color in zip(share.items(), (BLUE, ORANGE, AQUA, PALE)):
            width = column.reindex(rows).reset_index(drop=True)
            ax.barh(y, width, left=left, height=0.34, color=color, edgecolor="white", lw=0.6, label=name)
            left += width.fillna(0)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.07), handlelength=1, columnspacing=1.4)
    save(fig, "race")


if __name__ == "__main__":
    she()
    race()
