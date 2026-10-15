"""Recompute descriptive statistics from listing data."""
import numpy as np
import pandas as pd

STATS = ["n", "mean", "sd", "median", "min", "max", "geomean", "geocv"]


def read_any(path, **kw):
    path = str(path)
    return pd.read_excel(path, **kw) if path.lower().endswith((".xlsx", ".xls")) else pd.read_csv(path, **kw)


def _stats(x):
    x = pd.to_numeric(x, errors="coerce").dropna().to_numpy(float)
    n = len(x)
    r = dict(n=n, mean=np.nan, sd=np.nan, median=np.nan, min=np.nan, max=np.nan, geomean=np.nan, geocv=np.nan)
    if n == 0:
        return r
    r.update(mean=x.mean(), median=np.median(x), min=x.min(), max=x.max())
    if n > 1:
        r["sd"] = x.std(ddof=1)
    if np.all(x > 0):  # geometric statistics undefined with zero/negative values
        lx = np.log(x)
        r["geomean"] = float(np.exp(lx.mean()))
        if n > 1:
            r["geocv"] = float(100 * np.sqrt(np.exp(lx.var(ddof=1)) - 1))
    return r


def recompute(listing, by, value_col="AVAL"):
    """Return a long frame: by-columns + STAT + VALUE."""
    rows = []
    for key, g in listing.groupby(by, sort=False):
        key = key if isinstance(key, tuple) else (key,)
        for s, v in _stats(g[value_col]).items():
            rows.append({**dict(zip(by, key)), "STAT": s, "VALUE": v})
    return pd.DataFrame(rows)
