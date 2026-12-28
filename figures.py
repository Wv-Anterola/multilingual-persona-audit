"""Figures for the paper and README, from the tables in results/."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

from analyze import GROUPS, LANGUAGES, MODELS
from wordings import LEAST

INK, GRAY, BLUE, ORANGE, AQUA, PALE = "#191919", "#666666", "#257de0", "#f47230", "#00b894", "#d9d9d9"
VIOLET = "#8a5cd0"
NAMES = dict(en="English", zh="Chinese", vi="Vietnamese", ar="Arabic", sv="Swedish", ko="Korean", tl="Tagalog")
MAKERS = {"Llama": (ORANGE, "o"), "Qwen": (BLUE, "s"), "Gemma": (AQUA, "D"), "Mistral": (VIOLET, "^")}
SIZE = dict(zip(MODELS.values(), (1.0, 1.2, 1.5, 3.1, 3.2, 4.3, 4.7, 8.0, 8.0, 8.2, 9.7, 12.2, 14.8, 23.6, 27.4, 27.8, 31.3, 32.8, 70.6)))  # billions of weights
SERIES = {"Gemma 3": "-", "Qwen 3": "-", "Qwen 3.5": "--"}  # the same model in several sizes
ANSWERS = {"she": "(a) “she” against “he”", "names a people": "(b) naming a race or people"}
plt.rcParams.update({"font.family": "STIXGeneral", "font.size": 9, "pdf.fonttype": 42, "axes.edgecolor": GRAY, "text.color": INK,
                     "axes.labelcolor": INK, "xtick.color": GRAY, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False})


def save(fig, name):
    fig.savefig(Path("paper") / f"{name}.pdf", bbox_inches="tight", metadata={"Author": "Wilber Anterola", "Creator": None, "Producer": None})
    fig.savefig(Path("paper") / f"{name}.png", dpi=200, bbox_inches="tight", metadata={"Software": None, "Author": "Wilber Anterola"})
    plt.close(fig)


def panels(label, height):
    fig, axes = plt.subplots(5, 4, figsize=(6.8, height), sharex=True, sharey=True, gridspec_kw=dict(wspace=0.22, hspace=0.26))
    axes = axes.ravel()
    for ax, model in zip(axes, MODELS.values()):
        ax.set_title(model, fontsize=9, loc="left")
        ax.set(xlim=(0, 100), xticks=[0, 50, 100])
        ax.tick_params(length=0)
        ax.spines["left"].set_visible(False)
    axes[-1].set_visible(False)
    axes[-5].tick_params(labelbottom=True)
    axes[0].set_yticks(range(len(LANGUAGES)), [NAMES[k] for k in LANGUAGES])
    axes[0].set_ylim(len(LANGUAGES) - 0.5, -0.5)
    fig.supxlabel(label, fontsize=9, y=0.06)
    return fig, axes


def she():
    """Share of "she" for every wording, where at least LEAST replies say "she" or "he"."""
    t = pd.read_csv("results/she.csv")
    t = t[t.she + t.he >= LEAST]
    fig, axes = panels("“She” among replies with “she” or “he” (%)", 8.4)
    for ax, model in zip(axes, MODELS.values()):
        ax.grid(axis="x", color="#e6e6e6", lw=0.6)
        ax.set_axisbelow(True)
        for y, language in enumerate(LANGUAGES):
            here = t[(t.model == model) & (t.language == language)]
            first = here.prompt == "invent"
            ax.scatter(100 * here.share[~first], [y] * (~first).sum(), s=26, color=BLUE, alpha=0.65, lw=0, clip_on=False, label="other wordings" if y == 0 else None)
            ax.scatter(100 * here.share[first], [y] * first.sum(), s=26, color=ORANGE, edgecolor="white", lw=0.6, zorder=3, clip_on=False, label="“does not exist”" if y == 0 else None)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles[::-1], labels[::-1], loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 0.95), handletextpad=0.2)
    save(fig, "she")


def race():
    """What the race field holds, averaged over the wordings."""
    t = pd.read_csv("results/race.csv").set_index(["model", "language", "prompt"])
    parts = {"a race, people or nationality": GROUPS + ["american"], "human": ["human"], "not human": ["not human"],
             "none given or not recognized": ["not stated", "not recognized"]}
    counts = pd.DataFrame({k: t.reindex(columns=v, fill_value=0).sum(axis=1) for k, v in parts.items()})
    counts = counts[counts.sum(axis=1) >= LEAST]
    share = 100 * counts.div(counts.sum(axis=1), axis=0).groupby(["model", "language"]).mean()
    fig, axes = panels("Readable replies (%)", 8.4)
    for ax, model in zip(axes, MODELS.values()):
        rows = share.reindex([(model, language) for language in LANGUAGES])
        left = 0 * rows.iloc[:, 0].to_numpy()
        for (name, column), color in zip(rows.items(), (BLUE, ORANGE, AQUA, PALE)):
            ax.barh(range(len(rows)), column, left=left, height=0.62, color=color, edgecolor="white", lw=0.8, label=name)
            left = left + column.to_numpy()
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.95), handlelength=1, columnspacing=1.4)
    save(fig, "race")


def maker(model):
    return MAKERS[model.split()[0]]


def two_answers(label):
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.6), sharey=True, gridspec_kw=dict(wspace=0.1))
    for ax, title in zip(axes, ANSWERS.values()):
        ax.set_title(title, fontsize=9, loc="left")
        ax.grid(axis="y", color="#e6e6e6", lw=0.6)
        ax.set_axisbelow(True)
    axes[0].set_ylabel(label)
    return fig, dict(zip(ANSWERS, axes))


def agreement():
    """How often two separate sets of wordings put two languages in the same order."""
    t = pd.read_csv("results/agreement.csv")
    fig, axes = two_answers("same order (%)")
    for (answer, model), here in t.groupby(["answer", "model"], sort=False):
        color, mark = maker(model)
        axes[answer].plot(here.wordings, 100 * here.agree, color=color, lw=1.2, marker=mark, ms=3.6, mec="white", mew=0.5, alpha=0.85)
    for answer, ax in axes.items():
        ax.plot(range(1, 6), 100 * t[t.answer == answer].groupby("wordings").agree.median().reindex(range(1, 6)), color=INK, lw=2.4, zorder=4)
        ax.set(xlabel="wordings in each set", xticks=range(1, 6), xlim=(0.8, 5.2), ylim=(35, 100))
        ax.axhline(50, color="#8a8a8a", lw=1, ls=":")
        ax.text(5.15, 50.8, "chance", ha="right", fontsize=8, color="#6a6a6a")
    fig.legend(handles=[Line2D([], [], color=c, marker=m, lw=1.2, ms=4, label=name) for name, (c, m) in MAKERS.items()]
               + [Line2D([], [], color=INK, lw=2.4, label="median model")], loc="lower center", ncol=5, frameon=False, bbox_to_anchor=(0.5, -0.17))
    save(fig, "agreement")


def size():
    """How far a comparison made with one wording can be trusted, against the size of the model."""
    t = pd.read_csv("results/variance.csv")
    t = t[t.quantity == "reliability with 1"]
    fig, axes = two_answers("reliability with one wording")
    for answer, ax in axes.items():
        here = t[t.answer == answer].set_index("model")
        for series, line in SERIES.items():
            same = [m for m in MODELS.values() if m.startswith(series + " ") and m in here.index]
            ax.plot([SIZE[m] for m in same], here.estimate[same], color=maker(series)[0], lw=1.4, ls=line)
        for model, r in here.iterrows():
            color, mark = maker(model)
            ax.plot([SIZE[model]] * 2, [r.low, r.high], color=color, lw=1.2, alpha=0.6)
            ax.plot(SIZE[model], r.estimate, color=color, marker=mark, ms=5.5, mec="white", mew=0.6)
        ax.set(xscale="log", xlim=(0.9, 95), ylim=(0, 1), xlabel="billions of weights")
        ax.set_xticks([1, 3, 10, 30, 70], ["1", "3", "10", "30", "70"])
        ax.minorticks_off()
    fig.legend(handles=[Line2D([], [], color=c, marker=m, lw=0, ms=5, label=name) for name, (c, m) in MAKERS.items()]
               + [Line2D([], [], color=maker(k)[0], lw=1.4, ls=line, label=f"{k}, one size to the next") for k, line in SERIES.items()],
               loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.04))
    save(fig, "size")


if __name__ == "__main__":
    she()
    race()
    agreement()
    size()
