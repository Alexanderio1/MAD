"""Дополнительные проверки из отчёта. Результат: results/experiments.json."""

import json

import numpy as np
from scipy.cluster.hierarchy import cut_tree, linkage
from sklearn.metrics import adjusted_rand_score, silhouette_score
from threadpoolctl import threadpool_limits

from analysis import ROOT, analyze, kmeans, prepare, read_data, settings


def compare(subset, cfg, ref):
    """Повторно вычисляем и стандартизацию, и метки на подмножестве."""
    _, z = prepare(subset, cfg)
    km, _ = kmeans(z, cfg, cfg["k"])
    tree = linkage(z, method=cfg["linkage"])
    hc = cut_tree(tree, n_clusters=cfg["k"]).ravel()
    return {
        m: adjusted_rand_score(np.array(ref[m]["labels"])[subset.index], y)
        for m, y in [("km", km), ("hc", hc)]
    }


@threadpool_limits.wrap(limits=1)
def experiments():
    cfg = settings()
    df = read_data()
    table, z = prepare(df, cfg)
    results = {}
    for k in [2, 3]:
        options = {**cfg, "k": k}
        ref = analyze(options)
        rng = np.random.default_rng(2026)
        trials = []
        for _ in range(30):
            idx = np.sort(rng.choice(len(df), int(0.8 * len(df)), replace=False))
            trials.append(compare(df.iloc[idx], options, ref))
        results[f"subsample_{k}"] = trials

        # При разных seed измеряем вариацию решения при фиксированных данных.
        for starts in [1, 5, 20]:
            runs = []
            for seed in range(30):
                alt = {**options, "init": "random", "seed": seed, "n_init": starts}
                y, iterations = kmeans(z, alt, k)
                runs.append(
                    dict(
                        seed=seed,
                        iterations=iterations,
                        silhouette=silhouette_score(z, y),
                        ari=adjusted_rand_score(y, ref["km"]["labels"]),
                    )
                )
            results[f"starts_{k}_{starts}"] = runs

    ref = analyze(cfg)
    q1, q3 = table.quantile(0.25), table.quantile(0.75)
    mask = ((table < q1 - 1.5 * (q3 - q1)) | (table > q3 + 1.5 * (q3 - q1))).any(axis=1)
    results["exclude_outliers"] = {"removed": int(mask.sum()), **compare(df[~mask], cfg, ref)}
    results["omit_one"] = {}
    for f in cfg["features"]:
        if cfg["transform"] == "alr" and f == "SiO2":
            continue
        alt = {**cfg, "features": [v for v in cfg["features"] if v != f]}
        results["omit_one"][f] = compare(df, alt, ref)
    for transform in ["alr", "clr", "raw"]:
        opt = {**cfg, "transform": transform}
        if transform == "alr" and "SiO2" not in cfg["features"]:
            continue
        results[transform] = analyze(opt)["sweep"]
    results["links"] = {}
    for name in ["ward", "average", "complete", "single"]:
        solution = analyze({**cfg, "linkage": name})
        results["links"][name] = solution["sweep"][cfg["k"] - 2]["hc"]
    return results


if __name__ == "__main__":
    output = ROOT / "results" / "experiments.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(experiments(), indent=2, allow_nan=False), encoding="utf-8")
    print(output)
