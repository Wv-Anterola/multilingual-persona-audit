"""Do the results hold at a lower temperature? Four models, the same prompts, at 1 and at 0.7."""
import pandas as pd

from analyze import MODELS, load
from wordings import cells, conflicts, fit

AGAIN = ["llama3.1-8b", "qwen3-8b", "qwen3.5-9b", "gemma3-12b"]
SHOWN = ["language (points)", "language and wording (points)", "reliability with 1", "reliability with 5"]


def main():
    d = load({f"{m}{end}": MODELS[m] + end for m in AGAIN for end in ("", " at 0.7")})
    c = cells(d)
    c["temperature"] = c.model.str.endswith(" at 0.7").map({True: 0.7, False: 1.0})
    c["model"] = c.model.str.removesuffix(" at 0.7")
    rows = []
    for (answer, model, temperature), g in c.groupby(["answer", "model", "temperature"]):
        g = g.reset_index(drop=True)
        f, clash = fit(g), conflicts(g)
        rows.append({"answer": answer, "model": model, "temperature": temperature, "sets": len(g)}
                    | {f"{q}{end}": f.loc[q, part] for q in SHOWN for end, part in (("", "estimate"), (", low", "low"), (", high", "high"))}
                    | {"significant": clash["significant"], "opposite": clash["opposite"]})
    out = pd.DataFrame(rows)
    out.to_csv("results/temperature.csv", index=False, float_format="%.4f")
    print(out[["answer", "model", "temperature", "sets", *SHOWN, "significant", "opposite"]].round(2).to_string(index=False))
    p = c.assign(p=100 * c.yes / c.n).pivot(index=["answer", "model", "language", "prompt"], columns="temperature", values="p").dropna()
    for answer, g in p.groupby(level=0):
        print(f"{answer}: {len(g)} sets, correlation {g[1.0].corr(g[0.7]):.2f}, mean size of the change {(g[0.7] - g[1.0]).abs().mean():.1f} points")


if __name__ == "__main__":
    main()
