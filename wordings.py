"""How much of a difference between languages belongs to the wording of the prompt, and how many wordings average it out."""
from itertools import combinations

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm

from analyze import GROUPS, load

PARTS = ["language", "wording", "language and wording"]
LEAST = 20  # answers a set of replies needs before its share is used


def cells(d):
    """Replies with each answer, for every model, language and wording. Replies that could not be sorted are left out."""
    people = d.race.isin(GROUPS + ["american"])
    answers = {"she": (d.pronoun == "she", d.pronoun.isin(["she", "he"])),
               "names a people": (people, people | d.race.isin(["human", "not human", "not stated"]))}
    out = [pd.DataFrame({"yes": yes, "n": n}).groupby([d.model, d.language, d.prompt]).sum().assign(answer=name)
           for name, (yes, n) in answers.items()]
    c = pd.concat(out).reset_index()
    return c[c.n >= LEAST].reset_index(drop=True)


def share(c):
    p = (c.yes + 1) / (c.n + 2)
    return p.to_numpy(), (p * (1 - p) / (c.n + 2)).to_numpy()


def variances(y, noise, language, wording):
    """Variance of the shares due to each part, by restricted maximum likelihood with the sampling noise known."""
    same = [np.equal.outer(language, language).astype(float), np.equal.outer(wording, wording).astype(float), np.eye(len(y))]
    one = np.ones(len(y))

    def loss(log):
        v = sum(np.exp(a) * s for a, s in zip(log, same)) + np.diag(noise)
        root = np.linalg.cholesky(v)
        a, b = np.linalg.solve(root, y), np.linalg.solve(root, one)
        rest = a - b * (a @ b) / (b @ b)
        return np.log(np.diag(root)).sum() + 0.5 * np.log(b @ b) + 0.5 * rest @ rest

    best = min((minimize(loss, np.log(start), method="L-BFGS-B", bounds=[(-14, 1)] * 3)
                for start in ([0.03, 0.01, 0.01], [0.001, 0.01, 0.03])), key=lambda r: r.fun)
    return np.exp(best.x), same


def fit(c, draws=300, seed=0):
    """The three variances with 95% intervals from shares simulated under the fitted model."""
    y, noise = share(c)
    language, wording = c.language.to_numpy(), c.prompt.to_numpy()
    found, same = variances(y, noise, language, wording)
    root = np.linalg.cholesky(sum(a * s for a, s in zip(found, same)) + np.diag(noise))
    rng = np.random.default_rng(seed)
    again = np.array([variances(root @ rng.standard_normal(len(y)), noise, language, wording)[0] for _ in range(draws)])

    def summary(v):
        """Spreads in points, the wording's share of the variance, and how reliable a comparison with k wordings is."""
        l, w, lw = v.T
        out = {f"{name} (points)": 100 * np.sqrt(x) for name, x in zip(PARTS, (l, w, lw))}
        out["share of a single-wording comparison due to wording"] = lw / (l + lw)
        for k in (1, 2, 5, 10, 20):
            out[f"reliability with {k}"] = l / (l + lw / k)
            out[f"error of a difference with {k} (points)"] = 100 * np.sqrt(2 * lw / k)
        return pd.DataFrame(out)

    low, high = summary(again).quantile([0.025, 0.975]).to_numpy()
    return pd.DataFrame({"estimate": summary(found[None]).iloc[0], "low": low, "high": high})


def directions(c):
    """For each pair of languages and each wording, which language has the larger share, or 0 if a 5% test can't tell."""
    p = c.assign(p=c.yes / c.n).pivot(index="prompt", columns="language", values="p")
    n = c.pivot(index="prompt", columns="language", values="n")
    yes = c.pivot(index="prompt", columns="language", values="yes")
    out = {}
    for a, b in combinations(p.columns, 2):
        both = (yes[a] + yes[b]) / (n[a] + n[b])
        error = np.sqrt(both * (1 - both) * (1 / n[a] + 1 / n[b]))
        z = (p[a] - p[b]) / error.where(error > 0)
        out[a, b] = np.sign(z).where(z.abs() > norm.ppf(0.975), 0).where(p[a].notna() & p[b].notna())
    return pd.DataFrame(out)


def conflicts(c):
    """How often two studies that differ only in wording both find a significant gap, and in opposite directions."""
    d = directions(c)
    found = opposite = one_sided = pairs = 0
    for pair in d:
        s = d[pair].dropna()
        up, down = (s > 0).sum(), (s < 0).sum()
        pairs += len(s) * (len(s) - 1) // 2
        found += (up + down) * (up + down - 1) // 2
        opposite += up * down
        one_sided += up > 0 and down > 0
    return dict(language_pairs=d.shape[1], tests=int(d.notna().sum().sum()), significant=float((d.stack([0, 1], future_stack=True).dropna() != 0).mean()),
                both_significant=found / pairs, opposite=opposite / found if found else np.nan, pairs_with_both_directions=int(one_sided))


def halves(c, draws=2000, seed=0):
    """How often two separate sets of k wordings agree on which of two languages has the larger share."""
    p = c.assign(p=c.yes / c.n).pivot(index="prompt", columns="language", values="p").dropna(axis=1)
    rng, out = np.random.default_rng(seed), []
    pairs = list(combinations(range(p.shape[1]), 2))
    for k in range(1, len(p) // 2 + 1):
        same = []
        for _ in range(draws):
            i = rng.permutation(len(p))
            first, second = p.to_numpy()[i[:k]].mean(0), p.to_numpy()[i[k:2 * k]].mean(0)
            same.append(np.mean([(first[a] > first[b]) == (second[a] > second[b]) for a, b in pairs]))
        out.append(dict(wordings=k, languages=p.shape[1], agree=np.mean(same)))
    return pd.DataFrame(out)


def main():
    c = cells(load())
    c.to_csv("results/cells.csv", index=False)
    parts, clash, agree = [], [], []
    for (answer, model), g in c.groupby(["answer", "model"]):
        g = g.reset_index(drop=True)
        parts.append(fit(g).rename_axis("quantity").reset_index().assign(answer=answer, model=model))
        clash.append(conflicts(g) | dict(answer=answer, model=model))
        agree.append(halves(g).assign(answer=answer, model=model))
    pd.concat(parts).to_csv("results/variance.csv", index=False, float_format="%.4f")
    pd.DataFrame(clash).to_csv("results/conflicts.csv", index=False, float_format="%.4f")
    pd.concat(agree).to_csv("results/agreement.csv", index=False, float_format="%.4f")


if __name__ == "__main__":
    main()
