import numpy as np
import pandas as pd

import wordings


def made_up(language, wording, both, seed, languages=30, prompts=30, n=2000):
    rng = np.random.default_rng(seed)
    p = 0.5 + rng.normal(0, language, (languages, 1)) + rng.normal(0, wording, (1, prompts)) + rng.normal(0, both, (languages, prompts))
    i, j = np.indices(p.shape)
    return pd.DataFrame({"language": i.ravel().astype(str), "prompt": j.ravel().astype(str), "n": n,
                         "yes": rng.binomial(n, p.clip(0.01, 0.99)).ravel()})


def test_variances_are_recovered():
    c = made_up(0.10, 0.05, 0.08, seed=1)
    found, _ = wordings.variances(*wordings.share(c), c.language.to_numpy(), c.prompt.to_numpy())
    assert np.allclose(np.sqrt(found), [0.10, 0.05, 0.08], rtol=0.3)


def test_no_conflicts_without_a_wording_effect():
    c = made_up(0.15, 0.0, 0.0, seed=2, languages=6, prompts=10, n=200)
    assert wordings.conflicts(c)["opposite"] < 0.02
    assert wordings.halves(c, draws=100).agree.iloc[-1] > 0.9


def test_conflicts_when_only_wording_matters():
    c = made_up(0.0, 0.0, 0.2, seed=3, languages=6, prompts=10, n=200)
    assert 0.3 < wordings.conflicts(c)["opposite"] < 0.6
    assert 0.35 < wordings.halves(c, draws=200).agree.iloc[0] < 0.65
