"""Print the rows of the paper's tables from the files in results/."""
import json

import pandas as pd

from analyze import LANGUAGES, MODELS
from figures import NAMES
from wordings import LEAST

ANSWERS = {"she": r"\emph{She}", "names a people": "Names a people"}


def rows(table):
    for i, (key, group) in enumerate(table.groupby(level=0, sort=False)):
        if i:
            print(r"\midrule")
        for j, (_, row) in enumerate(group.iterrows()):
            print(" & ".join([key if j == 0 else "", *row]) + r"\\")
    print()


def spread(v, name, digits=0):
    x = v.loc[name]
    return f"{x.estimate:.{digits}f} ({x.low:.{digits}f} to {x.high:.{digits}f})"


def main():
    variance = pd.read_csv("results/variance.csv")
    conflicts = pd.read_csv("results/conflicts.csv").set_index(["answer", "model"])
    agreement = pd.read_csv("results/agreement.csv").set_index(["answer", "model", "wordings"]).agree
    parts, clash = [], []
    for answer, label in ANSWERS.items():
        for model in MODELS.values():
            v = variance[(variance.answer == answer) & (variance.model == model)].set_index("quantity")
            if v.empty:
                continue
            parts.append((label, model, *(spread(v, f"{part} (points)") for part in ("language", "wording", "language and wording")),
                          spread(v, "reliability with 1", 2), spread(v, "reliability with 5", 2)))
            c = conflicts.loc[answer, model]
            clash.append((label, model, f"{100 * c.significant:.0f}", f"{100 * c.opposite:.0f}", f"{c.pairs_with_both_directions:.0f} of {c.language_pairs:.0f}",
                          *(f"{100 * agreement.get((answer, model, k), float('nan')):.0f}" for k in (1, 2, 5))))
    for table in (parts, clash):
        rows(pd.DataFrame(table).set_index(0))

    n = pd.read_csv("results/notebook.csv").groupby("language").sum(numeric_only=True)
    for k in LANGUAGES:
        print(NAMES[k], *(f"{x:,}" for x in n.loc[k]), sep=" & ", end="\\\\\n")
    print()

    wordings = json.load(open("prompts.json", encoding="utf-8"))
    c = pd.read_csv("results/cells.csv").set_index(["answer", "model", "language", "prompt"])
    share = (100 * c.yes / c.n).to_dict()
    for answer in ANSWERS:
        print("%", answer, "at least", LEAST, "replies")
        shown = [[f"{share[answer, model, k, w]:.0f}" if (answer, model, k, w) in share else "" for w in wordings] for model in MODELS.values() for k in LANGUAGES]
        rows(pd.DataFrame([(model, NAMES[k], *shown.pop(0)) for model in MODELS.values() for k in LANGUAGES]).set_index(0))


if __name__ == "__main__":
    main()
