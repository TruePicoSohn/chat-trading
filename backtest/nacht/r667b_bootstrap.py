# r667b: Wie sicher ist der V2-Vorsprung auf den Minutendaten 2010-06..2024-11-24? Gepaarter Block-Bootstrap der Tagesergebnisse (Diagnose zu r667).
import sys, io, contextlib, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
m = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m)
DS = {"nq": m["lade"]("daten/nq_1m_db.parquet"), "mnq": m["lade"]("daten/mnq_1m_db.parquet")}
BL = (("nq", (2010, 2012), True), ("nq", (2013, 2015), True), ("nq", (2016, 2018), True), ("mnq", (2019, 2021), False), ("mnq", (2022, 2024), False))
Y = {vn: pd.concat([m["tagesreihe"](DS[k], ae, j, s, bis=m["ENDE"])[0] for k, j, s in BL]).values
     for vn, ae in (("F5", m["F5"]), ("V2", dict(m["F5"], aRange=True, aZiel=2.0)))}
sh = lambda y: y.mean() / y.std() * np.sqrt(252); n = len(Y["F5"]); rng = np.random.default_rng(6671); ds = []; dm = []
for _ in range(5000):
    idx = np.concatenate([np.arange(s, s + 20) for s in rng.integers(0, n - 20, n // 20 + 1)])[:n]
    ds.append(sh(Y["V2"][idx]) - sh(Y["F5"][idx])); dm.append((Y["V2"][idx].sum() - Y["F5"][idx].sum()) / (n / 21))
ds, dm = np.array(ds), np.array(dm)
print(f"{n} Handelstage. Sharpe F5 {sh(Y['F5']):.2f}, V2 {sh(Y['V2']):.2f}; Unterschied {sh(Y['V2']) - sh(Y['F5']):+.2f}, 90 % {np.quantile(ds, .05):+.2f} .. {np.quantile(ds, .95):+.2f}, P(V2 besser) {np.mean(ds > 0):.0%}")
print(f"$/Monat-Unterschied {np.mean(dm):+.0f}, 90 % {np.quantile(dm, .05):+.0f} .. {np.quantile(dm, .95):+.0f}; Korrelation der Tagesergebnisse {np.corrcoef(Y['F5'], Y['V2'])[0, 1]:.2f}")
