"""Общий расчёт для веб-приложения, пакетного запуска и отчёта."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import cut_tree, dendrogram, linkage
from scipy.spatial.distance import pdist, squareform
from scipy.stats import shapiro
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import (
    adjusted_rand_score,
    calinski_harabasz_score,
    davies_bouldin_score,
    normalized_mutual_info_score,
    silhouette_samples,
)
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parent
FEATURES = ["Na2O", "CaO", "K2O", "MgO", "Al2O3", "SiO2"]
CHEMISTRY = FEATURES + ["P2O5", "FeO", "MnO", "Cl"]
PERIODS = ["I", "II", "III", "IV"]
K_VALUES = range(2, 9)


def settings(file=ROOT / "config.json"):
    return validate(json.loads(Path(file).read_text(encoding="utf-8")))


def validate(cfg):
    limits = {"k": (2, 8), "n_init": (1, 100), "max_iter": (1, 3000), "seed": (0, 2**32 - 1)}
    variants = {
        "linkage": ("ward", "average", "complete", "single"),
        "init": ("k-means++", "random"),
        "transform": ("alr", "clr", "raw"),
    }
    if not isinstance(cfg, dict) or set(cfg) != set(limits) | set(variants) | {"features", "tol"}:
        raise ValueError("Проверьте состав параметров по config.json.")
    for key, (low, high) in limits.items():
        if type(cfg[key]) is not int or not low <= cfg[key] <= high:
            raise ValueError(f"{key} должно быть целым числом от {low} до {high}.")
    for key, choices in variants.items():
        if cfg[key] not in choices:
            raise ValueError(f"Параметр {key} должен быть одним из {', '.join(choices)}.")
    if type(cfg["tol"]) not in (int, float) or not 1e-9 <= cfg["tol"] <= 1:
        raise ValueError("Допуск tol должен быть в пределах от 0,000000001 до 1.")
    selected = cfg["features"]
    if not isinstance(selected, list) or any(f not in FEATURES for f in selected):
        raise ValueError("Некорректный набор оксидов.")
    ordered = [f for f in FEATURES if f in selected]
    if len(ordered) != len(selected) or len(ordered) < 3:
        raise ValueError("Выберите от трёх до шести разных оксидов.")
    if cfg["transform"] == "alr" and "SiO2" not in selected:
        raise ValueError("Для ALR требуется знаменатель SiO₂.")
    return {**cfg, "features": ordered}


def read_data():
    return pd.read_csv(ROOT / "data" / "verre.csv")


def prepare(df, cfg):
    """Логарифмы отношений устраняют общий масштаб состава. Далее z-оценки."""
    table = df[cfg["features"]]
    if not np.isfinite(table).all().all() or (table <= 0).any().any():
        raise ValueError("Нужны заполненные положительные концентрации.")
    if cfg["transform"] == "alr":
        table = np.log(table.drop(columns="SiO2").div(table.SiO2, axis=0))
    elif cfg["transform"] == "clr":
        logs = np.log(table)
        table = logs.sub(logs.mean(axis=1), axis=0)
    return table, StandardScaler().fit_transform(table)


def describe(table):
    rows = []
    for key, col in table.items():
        x = col.dropna()
        q1, q3 = x.quantile([0.25, 0.75])
        margin = 1.5 * (q3 - q1)
        w, p = shapiro(x)
        rows.append(
            dict(
                name=key,
                n=len(x),
                zeros=int((x == 0).sum()),
                mean=x.mean(),
                sd=x.std(),
                minimum=x.min(),
                q1=q1,
                median=x.median(),
                q3=q3,
                maximum=x.max(),
                outliers=int(((x < q1 - margin) | (x > q3 + margin)).sum()),
                w=w,
                p=p,
            )
        )
    return rows


def kmeans(z, cfg, k):
    model = KMeans(
        n_clusters=k,
        init=cfg["init"],
        n_init=cfg["n_init"],
        max_iter=cfg["max_iter"],
        tol=cfg["tol"],
        random_state=cfg["seed"],
        algorithm="lloyd",
    ).fit(z)
    return model.labels_, model.n_iter_


def ordered_labels(df, labels):
    """Нумеруем группы от меньшего среднего Na₂O к большему только для показа."""
    order = np.argsort([df.Na2O.to_numpy()[labels == i].mean() for i in np.unique(labels)])
    return np.argsort(order)[labels]


def scores(z, y, distances):
    values = silhouette_samples(distances, y, metric="precomputed")
    return dict(
        silhouette=values.mean(),
        ch=calinski_harabasz_score(z, y),
        db=davies_bouldin_score(z, y),
        negative=int((values < 0).sum()),
        sizes=np.bincount(y).tolist(),
    ), values


def details(df, z, y, distances, values):
    groups = [np.flatnonzero(y == i) for i in np.unique(y)]
    centers = np.array([z[g].mean(axis=0) for g in groups])
    # Описательная доля межгрупповой вариации каждой рабочей координаты.
    eta2 = 1 - ((z - centers[y]) ** 2).sum(axis=0) / ((z - z.mean(axis=0)) ** 2).sum(axis=0)
    profiles = []
    for i, g in enumerate(groups):
        radii = np.linalg.norm(z[g] - centers[i], axis=1)
        profiles.append(
            dict(
                n=len(g),
                mean=df.iloc[g][FEATURES].mean().tolist(),
                center=centers[i].tolist(),
                radius=radii.mean(),
                rms=np.sqrt((radii**2).mean()),
                max_radius=radii.max(),
                within=pdist(z[g]).mean() if len(g) > 1 else None,
                silhouette=values[g].mean(),
                negative=int((values[g] < 0).sum()),
                periods=[int((df.Periode.iloc[g] == p).sum()) for p in PERIODS],
            )
        )
    pairs = []
    for i, a in enumerate(groups):
        for j in range(i + 1, len(groups)):
            cross = distances[np.ix_(a, groups[j])]
            pairs.append(
                dict(
                    a=i + 1,
                    b=j + 1,
                    centers=np.linalg.norm(centers[i] - centers[j]),
                    between=cross.mean(),
                    closest=cross.min(),
                )
            )
    known = df.Periode.isin(PERIODS).to_numpy()
    periods = df.Periode[known]
    return dict(
        labels=(y + 1).tolist(),
        samples=values.tolist(),
        profiles=profiles,
        pairs=pairs,
        eta=eta2.tolist(),
        sse=float(((z - centers[y]) ** 2).sum()),
        period_ari=adjusted_rand_score(periods, y[known]),
        period_nmi=normalized_mutual_info_score(periods, y[known]),
    )


def tree_view(tree):
    """Сокращённая дендрограмма с размерами оставшихся ветвей."""
    d = dendrogram(tree, truncate_mode="lastp", p=12, no_plot=True)
    return dict(
        x=d["icoord"],
        y=d["dcoord"],
        counts=[int(tree[i - len(tree) - 1, 3]) if i > len(tree) else 1 for i in d["leaves"]],
    )


@threadpool_limits.wrap(limits=1)
def analyze(cfg):
    cfg = validate(cfg)
    df = read_data()
    table, z = prepare(df, cfg)
    distances = squareform(pdist(z))
    pca = PCA(n_components=2, svd_solver="full")
    coords = pca.fit_transform(z)
    tree = linkage(z, method=cfg["linkage"], metric="euclidean")
    partitions = cut_tree(tree, n_clusters=list(K_VALUES))
    sweep = []
    result = {}
    for idx, k in enumerate(K_VALUES):
        raw, iterations = kmeans(z, cfg, k)
        km = ordered_labels(df, raw)
        hc = ordered_labels(df, partitions[:, idx])
        row = dict(k=k, iterations=iterations, ari=adjusted_rand_score(km, hc))
        for method, labels in [("km", km), ("hc", hc)]:
            row[method], values = scores(z, labels, distances)
            if k == cfg["k"]:
                result[method] = {**row[method], **details(df, z, labels, distances, values)}
        if k == cfg["k"]:
            result.update(
                ari=row["ari"], iterations=iterations, cross=pd.crosstab(km, hc).values.tolist()
            )
        sweep.append(row)
    return dict(
        config=cfg,
        features=FEATURES,
        variables=table.columns.tolist(),
        sweep=sweep,
        points=df[["rownames", "Site", "Sample", "Periode"] + FEATURES].values.tolist(),
        pca=coords.tolist(),
        variance=pca.explained_variance_ratio_.tolist(),
        tree=tree_view(tree),
        stats=describe(df[CHEMISTRY]),
        transformed=describe(table),
        corr=table.corr().values.tolist(),
        **result,
    )


def export(result, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "analysis.json").write_text(
        json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2), encoding="utf-8"
    )
    df = read_data()
    for method in ("km", "hc"):
        df[method] = result[method]["labels"]
        df[method + "_silhouette"] = result[method]["samples"]
    df.to_csv(directory / "clusters.csv", sep=";", decimal=",", index=False, encoding="utf-8-sig")
