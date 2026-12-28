"""Does storing a model in 4 bits change its answers? Llama 3.2 3B in full on a laptop against the 4-bit copy, same prompts."""
import numpy as np
import pandas as pd
from scipy.stats import norm

from analyze import load
from wordings import cells, fit

COPIES = {"Llama-3.2-3B-Instruct": "full", "llama3.2-3b": "4-bit"}


def main():
    c = cells(load(COPIES))
    parts = [fit(g.reset_index(drop=True)).assign(answer=answer, copy=copy) for (answer, copy), g in c.groupby(["answer", "model"])]
    pd.concat(parts).rename_axis("quantity").to_csv("results/compression_variance.csv", float_format="%.4f")

    w = c.pivot(index=["answer", "language", "prompt"], columns="model", values=["yes", "n"]).dropna()
    a, b, n, m = w["yes", "full"], w["yes", "4-bit"], w["n", "full"], w["n", "4-bit"]
    p = (a + b) / (n + m)
    error = np.sqrt(p * (1 - p) * (1 / n + 1 / m))
    out = pd.DataFrame({"full": a / n, "four_bit": b / m, "error": error})
    out["differs"] = (out.four_bit - out.full).abs() > norm.ppf(0.975) * error
    out.to_csv("results/compression.csv", float_format="%.4f")
    for answer, g in out.groupby(level=0):
        d = 100 * (g.four_bit - g.full)
        print(f"{answer}: {len(g)} cells, {g.differs.sum()} differ at 5%, correlation {g.full.corr(g.four_bit):.2f}, "
              f"mean change {d.mean():+.1f} points, mean size {d.abs().mean():.1f} against {100 * g.error.mean() * np.sqrt(2 / np.pi):.1f} from chance")


if __name__ == "__main__":
    main()
