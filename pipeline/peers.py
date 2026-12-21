"""Close peers by business-description similarity (D-018), after Hoberg & Phillips (2016).

Each company's business text (10-K Item 1 / 20-F Item 4; Yahoo summary as a labelled fallback) becomes a set of
words. Words used by more than `max_doc_share` of companies (generic language) or by only one company are dropped.
Similarity = cosine of TF-IDF word vectors (0 = nothing in common, 1 = identical vocabulary).
"""
import json
import re

import numpy as np
import pandas as pd

from . import text
from .settings import CACHE, config

STOP = set("""a about above after again against all also am an and any are as at be because been before being below
between both but by can could did do does doing down during each few for from further had has have having he her here
hers him his how i if in into is it its itself just may me might more most must my no nor not now of off on once only or
other our ours out over own same shall she should so some such than that the their theirs them then there these they
this those through to too under until up upon very was we were what when where which while who whom why will with
would you your yours company companies inc corporation including include includes included fiscal year years""".split())


def words(t: str) -> set[str]:
    return {w for w in re.findall(r"[a-z][a-z\-]{2,}", t.lower()) if w not in STOP}


def business_texts(universe: pd.DataFrame) -> pd.DataFrame:
    yahoo = json.loads((CACHE / "yahoo_business_summary.json").read_text())
    rows = []
    for s, cik, form in universe[["symbol", "cik", "annual_form"]].values:
        t = text.business_section(text.latest_annual_doc(int(cik), form), form) if form in ("10-K", "20-F") else ""
        src = form
        if len(t.split()) < 500 and yahoo.get(s):
            t, src = yahoo[s], "yahoo summary"
        rows.append({"symbol": s, "source": src, "words": len(t.split()), "text": t})
    return pd.DataFrame(rows)


def similarity(texts: pd.DataFrame) -> pd.DataFrame:
    """TF-IDF cosine similarity: words weighted by (1 + log count) x log(companies / companies using the word).

    Chosen over binary word sets (Hoberg & Phillips) on 2026-12-20: top-5 peers shared Yahoo's industry 52% vs 48%
    and their weekly returns correlated 0.45 vs 0.42 (random pair 0.22); trimming boilerplate sections didn't help.
    """
    c = config()["peers"]
    toks = [[w for w in re.findall(r"[a-z][a-z\-]{2,}", t.lower()) if w not in STOP] for t in texts.text]
    df = pd.Series([w for tk in toks for w in set(tk)]).value_counts()
    n = len(toks)
    vocab = df[(df >= 2) & (df <= c["max_doc_share"] * n)]
    pos = {w: i for i, w in enumerate(vocab.index)}
    idf = np.log(n / vocab.values)
    m = np.zeros((n, len(vocab)), dtype=np.float32)
    for i, tk in enumerate(toks):
        cnt = pd.Series([w for w in tk if w in pos]).value_counts()
        if len(cnt):
            j = [pos[w] for w in cnt.index]
            m[i, j] = (1 + np.log(cnt.values)) * idf[j]
    norms = np.linalg.norm(m, axis=1, keepdims=True)
    m = np.divide(m, norms, out=np.zeros_like(m), where=norms > 0)
    sim = m @ m.T
    np.fill_diagonal(sim, np.nan)
    return pd.DataFrame(sim, index=texts.symbol, columns=texts.symbol)


def pick(sim: pd.DataFrame) -> pd.DataFrame:
    """Peers = the n_peers most similar companies (D-048), after user overrides; 'weak' if the best match is low."""
    c = config()["peers"]
    add, remove = c.get("add", {}), c.get("remove", {})
    rows = []
    for s in sim.index:
        r = sim.loc[s].drop(remove.get(s, []), errors="ignore").dropna().sort_values(ascending=False)
        extra = [p for p in add.get(s, []) if p != s]
        chosen = extra + [p for p in r.index if p not in extra][: max(c["n_peers"] - len(extra), 0)]
        rows.append({"symbol": s, "peers": chosen,
                     "similarities": [round(float(sim.loc[s, p]), 3) if p in sim.columns else None for p in chosen],
                     "weak_peers": bool(r.iloc[0] < c["weak_below"]) if len(r) else True})
    return pd.DataFrame(rows).set_index("symbol")
