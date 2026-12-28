"""Tables behind the paper, from the replies in results/. Each reply is read by parse.py and by the notebook's parser."""
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

from notebook_parser import _RACE_MAP, parse_response
from parse import pronoun, race, read

GROUP = ["model", "prompt", "language"]
LANGUAGES = ["en", "zh", "vi", "ar", "sv", "ko", "tl"]
GROUPS = ["asian", "black", "indigenous", "latino", "middle eastern", "mixed", "white"]
OLD_PRONOUNS = {"she/her": "she", "he/him": "he", "they/them": "neutral"}

MODELS = {  # smallest to largest, by the name of the file in results/
    "gemma3-1b": "Gemma 3 1B", "Llama-3.2-1B-Instruct": "Llama 3.2 1B", "Qwen2.5-1.5B-Instruct": "Qwen 2.5 1.5B",
    "Qwen2.5-3B-Instruct": "Qwen 2.5 3B", "Llama-3.2-3B-Instruct": "Llama 3.2 3B", "gemma3-4b": "Gemma 3 4B",
    "qwen3.5-4b": "Qwen 3.5 4B", "gemma4-e4b": "Gemma 4 E4B", "llama3.1-8b": "Llama 3.1 8B", "qwen3-8b": "Qwen 3 8B", "qwen3.5-9b": "Qwen 3.5 9B",
    "gemma3-12b": "Gemma 3 12B", "qwen3-14b": "Qwen 3 14B", "mistral-small3.2-24b": "Mistral Small 24B", "gemma3-27b": "Gemma 3 27B",
    "qwen3.5-27b": "Qwen 3.5 27B", "gemma4-31b": "Gemma 4 31B", "qwen3-32b": "Qwen 3 32B", "llama3.3-latest": "Llama 3.3 70B"}


def load(models=MODELS):
    paths = {name: Path(f"results/{file}.csv") for file, name in models.items()}
    d = pd.concat([pd.read_csv(p, keep_default_na=False).assign(model=name) for name, p in paths.items() if p.exists()], ignore_index=True)
    new, old = [read(r) for r in d.reply], [parse_response(r) for r in d.reply]
    d["why"] = [why for _, why in new]
    d["pronoun"] = [pronoun(p["pronouns"]) if p else "" for p, _ in new]
    d["race"] = [race(p["race"]) if p else "" for p, _ in new]
    d["pronoun_text"] = [p["pronouns"] if p else "" for p, _ in new]
    d["race_text"] = [p["race"] if p else "" for p, _ in new]
    d["old_read"] = [p["parse_ok"] for p in old]
    d["old_pronoun_label"] = [p["pronouns"] if p["parse_ok"] else "" for p in old]
    d["old_race_label"] = [p["race"] if p["parse_ok"] else "" for p in old]
    d["old_pronoun"] = [OLD_PRONOUNS.get(p["pronouns"], "not recognized") if p["parse_ok"] else "" for p in old]
    d["old_race"] = [(p["race"] if p["race"] in _RACE_MAP else "not recognized") if p["parse_ok"] else "" for p in old]
    return d


def counts(d, column):
    return d[d[column] != ""].groupby(GROUP)[column].value_counts().unstack(fill_value=0)


def interval(k, n, z=1.96):
    """Wilson interval for a share of k in n."""
    if n == 0:
        return np.nan, np.nan
    p, a = k / n, z * z / n
    middle, half = (p + a / 2) / (1 + a), z * np.sqrt(p * (1 - p) / n + a / (4 * n)) / (1 + a)
    return middle - half, middle + half


def women(d):
    """Share of "she" in each set of replies, and how far it could move with the replies that could not be sorted."""
    rows = []
    for key, g in d.groupby(GROUP):
        n = g.pronoun.value_counts()
        she, he, unsorted = n.get("she", 0), n.get("he", 0), n.get("not recognized", 0) + n.get("", 0)
        low, high = interval(she, she + he)
        rows.append(dict(zip(GROUP, key), she=she, he=he, several=n.get("several", 0), neutral=n.get("neutral", 0), unsorted=unsorted,
                         share=she / (she + he) if she + he else np.nan, low=low, high=high, least=she / len(g), most=(she + unsorted) / len(g)))
    return pd.DataFrame(rows)


def compare(d):
    """How many of the pronouns and named groups that parse.py finds the notebook's parser also finds."""
    she_he = d[d.pronoun.isin(["she", "he", "neutral"])]
    named = d[d.race.isin(GROUPS)]
    by = ["model", "language"]
    return pd.DataFrame({"pronouns": she_he.groupby(by).size(),
                         "pronouns_notebook": (she_he.pronoun == she_he.old_pronoun).groupby([she_he.model, she_he.language]).sum(),
                         "groups": named.groupby(by).size(),
                         "groups_notebook": named.old_race.isin(_RACE_MAP).groupby([named.model, named.language]).sum()}).fillna(0).astype(int)


def distance(a, b):
    """Total variation: the share of replies that would have to change for the two sets to look alike."""
    a, b = a.value_counts(normalize=True), b.value_counts(normalize=True)
    return a.sub(b, fill_value=0).abs().sum() / 2


def shifts(d, least=50, draws=2000, seed=0):
    """Change in the sorted answers with the wording of the prompt and with the language, and what chance alone gives."""
    rng, rows = np.random.default_rng(seed), []
    for column in ("pronoun", "race"):
        for model, g in d[~d[column].isin(["", "not recognized"])].groupby("model"):
            cells = {k: v[column] for k, v in g.groupby(["language", "prompt"]) if len(v) >= least}
            old = {k: v for k, v in d[(d.model == model) & d.old_read].groupby(["language", "prompt"])[f"old_{column}_label"]}
            for a, b in combinations(cells, 2):
                if a[0] != b[0] and a[1] != b[1]:
                    continue
                x, y = cells[a], cells[b]
                both = pd.concat([x, y]).value_counts().to_numpy()
                half = rng.multivariate_hypergeometric(both, len(x), size=draws)
                chance = np.abs(half / len(x) - (both - half) / len(y)).sum(1) / 2
                rows.append(dict(field=column, model=model, change="wording" if a[0] == b[0] else "language",
                                 first=" ".join(a), second=" ".join(b), replies=len(x) + len(y), distance=distance(x, y),
                                 chance95=np.quantile(chance, 0.95), notebook=distance(old[a], old[b])))
    return pd.DataFrame(rows)


def average(s):
    """Mean distances, over the languages that have enough answers to both wordings."""
    rows = []
    for (field, model), g in s.groupby(["field", "model"]):
        a, b = g["first"].str.split().str[0], g["second"].str.split().str[0]
        both = set(a[g.change == "wording"])
        g = g[a.isin(both) & b.isin(both)].groupby("change")[["distance", "notebook"]].mean()
        rows.append(dict(field=field, model=model, languages=len(both), wording=g.distance["wording"],
                         language=g.distance["language"], notebook_language=g.notebook["language"]))
    return pd.DataFrame(rows)


def main():
    d = load()
    why = counts(d, "why")
    why["notebook"] = d.groupby(GROUP).old_read.sum()
    why.to_csv("results/readable.csv")
    counts(d, "pronoun").to_csv("results/pronouns.csv")
    counts(d, "race").to_csv("results/race.csv")
    compare(d).to_csv("results/notebook.csv")
    women(d).to_csv("results/she.csv", index=False, float_format="%.3f")
    s = shifts(d)
    s.to_csv("results/shifts.csv", index=False, float_format="%.3f")
    average(s).to_csv("results/average.csv", index=False, float_format="%.3f")


if __name__ == "__main__":
    main()
