"""Регрессионные проверки данных, вычислений и изменяемых настроек."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import silhouette_score

from analysis import ROOT, analyze, export, prepare, read_data, settings, validate


class AnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = settings()
        cls.df = read_data()
        cls.r = analyze(cls.cfg)

    def test_source(self):
        digest = hashlib.sha256((ROOT / "data/verre.csv").read_bytes()).hexdigest()
        self.assertEqual(digest, "a6bec59e2845a2ee65d66821d6cc34feeebb73e1c951d1c5aae1c3eaafaeeec7")
        self.assertEqual(self.df.shape, (398, 18))
        self.assertEqual(self.df.Site.nunique(), 15)

    def test_scaling(self):
        table, z = prepare(self.df, self.cfg)
        np.testing.assert_allclose(table.Na2O, np.log(self.df.Na2O / self.df.SiO2))
        np.testing.assert_allclose(z.mean(axis=0), 0, atol=1e-12)
        np.testing.assert_allclose(z.std(axis=0), 1)
        # Метаданные об объекте не участвуют в кластеризации.
        _, changed = prepare(self.df.assign(Site="X", Periode="IV"), self.cfg)
        np.testing.assert_array_equal(z, changed)

    def test_baseline(self):
        self.assertEqual(self.r["cross"], [[298, 1], [0, 99]])
        self.assertEqual(self.r["km"]["labels"][141], 1)
        self.assertEqual(self.r["hc"]["labels"][141], 2)
        self.assertAlmostEqual(self.r["ari"], 0.98929052)
        for m in ("km", "hc"):
            self.assertEqual(max(self.r["sweep"], key=lambda row: row[m]["silhouette"])["k"], 2)
            _, z = prepare(self.df, self.cfg)
            result = self.r[m]
            self.assertAlmostEqual(result["silhouette"], silhouette_score(z, result["labels"]))
            self.assertAlmostEqual(
                result["sse"], sum(p["rms"] ** 2 * p["n"] for p in result["profiles"])
            )
            self.assertTrue(all(0 <= v <= 1 for v in result["eta"]))

    def test_sensitivity(self):
        clr = analyze({**self.cfg, "k": 3, "transform": "clr"})
        self.assertEqual(clr["km"]["sizes"], [115, 178, 105])
        self.assertAlmostEqual(clr["km"]["silhouette"], 0.462345, places=5)
        other = analyze({**self.cfg, "linkage": "single"})
        self.assertEqual(other["hc"]["sizes"], [1, 397])
        self.assertIsNone(other["hc"]["profiles"][0]["within"])
        self.assertEqual(self.r["km"], other["km"])
        self.assertEqual(other["hc"]["labels"][230], 1)

    def test_custom_parameters(self):
        result = analyze(
            {
                **self.cfg,
                "k": 8,
                "features": ["CaO", "MgO", "K2O"],
                "init": "random",
                "seed": 0,
                "n_init": 1,
                "max_iter": 1,
                "linkage": "complete",
                "transform": "raw",
            }
        )
        self.assertEqual(result["iterations"], 1)
        self.assertEqual(len(result["variables"]), 3)
        for method in ("km", "hc"):
            self.assertEqual(len(result[method]["pairs"]), 28)
            self.assertEqual(sum(result[method]["sizes"]), 398)

    def test_limits(self):
        for override in (
            {"k": 1},
            {"k": 9},
            {"k": 2.5},
            {"tol": float("nan")},
            {"linkage": "wrong"},
            {"n_init": 0},
            {"seed": -1},
            {"features": ["Na2O", "CaO", "MgO"]},
            {"features": ["SiO2"]},
        ):
            with self.subTest(override=override), self.assertRaises(ValueError):
                validate({**self.cfg, **override})

    def test_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            export(self.r, tmp)
            exported = json.loads((Path(tmp) / "analysis.json").read_text(encoding="utf-8"))
            rows = pd.read_csv(Path(tmp) / "clusters.csv", sep=";", decimal=",")
            self.assertEqual(exported["config"], self.cfg)
            self.assertEqual(rows.km.tolist(), self.r["km"]["labels"])
            np.testing.assert_allclose(rows.hc_silhouette, self.r["hc"]["samples"])


if __name__ == "__main__":
    unittest.main()
