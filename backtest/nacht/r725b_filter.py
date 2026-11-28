# r725b (Vorab nacht/r725_vorab.json, Commit fa33877): 24 Filter - V2 durch Gold, GNF durch MNQ; Kontrolle 500 Zufallsfilter gleicher Groesse.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r725_kreuz_mnq_gold.py").read(); exec(src[:src.index("PAARE = {")])          # Lader, Tabellen TG/TM, bewegung()
TG0, TM0 = tabelle(GOLD), tabelle(MNQ)
# V2-Trades wie r724 (eine Position, Tagessperre -1R), mit Richtung
m67 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m67)
D = m67["lade"]("daten/mnq_1m_db.parquet"); T, _ = m67["trades"](D, dict(m67["F5"], aRange=True, aZiel=2.0), (2021, 2026), False)
rows = []; offen_bis = -1; geschl = {}
for r in T.sort_values("j_ein").itertuples():
    if r.j_ein < offen_bis: continue
    if sum(v for j, v in geschl.get(r.tag, []) if j <= r.j_ein) <= -1.0: continue
    rr = r.pkt / r.R; rows.append(dict(d=int(r.tag), dir=int(r.d), r=rr)); offen_bis = r.j_aus; geschl.setdefault(int(r.tag), []).append((r.j_aus, rr))
V = pd.DataFrame(rows)
gw1 = pd.Series(bewegung(TG0, GOLD, "a", "0930"), index=TG0.index); gw2 = pd.Series(bewegung(TG0, GOLD, "0830", "0930"), index=TG0.index)
# GNF-Trades wie r719 (ALT+NEU, $/oz netto x Einheiten)
Tg = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, [20 * 3600, 30000, 59100, 60900]); Tg = Tg[WT_TAG[Tg.d.values] < 5].reset_index(drop=True)
a_, k20, e_, x_, atrv = Tg.a.values, Tg.k72000.values, Tg.k30000.values, Tg.k59100.values, Tg.ATRv.values
ok = (k20 >= a_) & (e_ > k20) & (x_ > e_) & np.isfinite(atrv) & (atrv > 0); rr_ = np.where(ok, MC[np.maximum(e_ - 1, 0)] - MO[np.maximum(k20, 0)], 0.0); q = np.abs(rr_) / np.where(ok, atrv, np.inf)
i = np.flatnonzero(ok & (q > 0.5)); sd = np.sign(rr_[i]).astype(np.int64); g = handel(e_[i].astype(np.int64), x_[i].astype(np.int64), sd, 0.5 * atrv[i], MO, MH, ML)
Gn = pd.DataFrame(dict(d=(Tg.d.values[i] + d0).astype(int), dir=sd, r=(g - 0.42) * np.where(q[i] > 0.75, 2.0, 1.0)))
mw1 = pd.Series(bewegung(TM0, MNQ, "2000", "0820"), index=TM0.index)       # MNQ 20:00 -> 08:19
mw3 = pd.Series(bewegung(TM0, MNQ, "0930", "1600", True), index=TM0.index)   # MNQ Vortag RTH
J24 = (pd.Timestamp("2024-01-01") - pd.Timestamp("2000-01-01")).days; rng = np.random.default_rng(7251)
print(f"V2-Trades {len(V)}, GNF-Trades {len(Gn)} (alle Jahre; Filter-Test ab 2021)")
for nm, B, sigs in (("V2 durch Gold", V, {"Gold Nacht 18:00-09:29": gw1, "Gold 08:30-09:29": gw2}),
                    ("GNF durch MNQ", Gn[Gn.d >= (pd.Timestamp("2021-01-04") - pd.Timestamp("2000-01-01")).days], {"MNQ Nacht 20:00-08:19": mw1, "MNQ Vortag 09:30-16:00": mw3})):
    print(f"\n{nm}:")
    for sn, S in sigs.items():
        s = S.reindex(B.d).values; basis = B[np.isfinite(s)].copy(); s = s[np.isfinite(s)]
        ent = basis.d.values < J24
        for rel in ("gleich", "gegen"):
            for qq in (0.0, 0.25, 0.5):
                keep = (np.sign(s) == basis.dir.values) if rel == "gleich" else (np.sign(s) == -basis.dir.values)
                keep &= np.abs(s) > qq; ok_all = True; txt = []
                for per, pm in (("Entw", ent), ("Test", ~ent)):
                    v = basis.r.values[pm]; k = keep[pm]; n = k.sum(); m_f = v[k].mean() if n else np.nan
                    zuf = np.array([v[rng.choice(len(v), n, replace=False)].mean() for _ in range(500)]) if n else np.array([np.nan])
                    p95 = np.quantile(zuf, 0.95); ok_all &= (n >= 0.5 * len(v)) and m_f > p95
                    txt.append(f"{per}: {n}/{len(v)} Tr., je Trade {m_f:+.3f} (alle {v.mean():+.3f}, Zufall-95 {p95:+.3f})")
                print(f"  {sn:24s} {rel:6s} q>{qq:.2f}: " + " | ".join(txt) + f"  -> {'BESTANDEN' if ok_all else 'nein'}")
