# Runde 494: Walk-Forward mit FAMILIEN statt Einzelvarianten (Familie = Markt|Baustein|Einstieg|Killzone, alle Parameter gemittelt).
# Jeden Monat: Familien nach mittlerem R je Trade (ueber alle ihre Varianten) im Lernfenster (3 / 6 Monate / alles davor) ranken, beste F Familien
# im Folgemonat handeln; jede Familie zaehlt als 1 Einheit (R ihrer Varianten / Anzahl Varianten). Kontrolle: F zufaellige Familien (300x).
import numpy as np, pandas as pd
T = pd.concat([pd.read_parquet(f"daten/hf/r493_trades_{a}.parquet") for a in ("XAU", "XAG")], ignore_index=True)
T["zeit"] = pd.to_datetime(T.t, unit="s"); T["monat"] = T.zeit.dt.to_period("M"); T["fam"] = T.asset + "|" + T.fam; T["var"] = T.asset + "|" + T["var"]
nvar = T.groupby("fam")["var"].nunique(); T["w"] = 1.0 / T.fam.map(nvar); T["Rw"] = T.R * T.w
monate = sorted(T.monat.unique()); FM = T.groupby(["fam", "monat"]).agg(R=("R", "sum"), n=("R", "size"), Rw=("Rw", "sum"))
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
rng = np.random.default_rng(494)
for fenster in (3, 6, 99):
    for F in (2, 3, 5, 8):
        oos = []; zuf = np.zeros(300)
        for i, m in enumerate(monate):
            if i < 3: continue
            fen = monate[max(0, i - fenster):i]; S = FM[FM.index.get_level_values(1).isin(fen)].groupby(level=0).sum()
            S = S[S.n >= 30]; S["rj"] = S.R / S.n; wahl = S.sort_values("rj", ascending=False).head(F).index
            oos.append(T[(T.monat == m) & T.fam.isin(wahl)])
            for z in range(300): zuf[z] += T[(T.monat == m) & T.fam.isin(rng.choice(S.index.to_numpy(), min(F, len(S)), replace=False))].Rw.sum()
        O = pd.concat(oos).sort_values("t"); tag = O.groupby(O.zeit.dt.date).Rw.sum(); w = O.set_index("zeit").Rw.resample("W").sum(); mon = O.groupby("monat").Rw.sum()
        print(f"Fenster {fenster if fenster < 99 else 'alles'}, F={F}: Einheiten-R {O.Rw.sum():+.1f} | PF (Tage) {pf(tag.to_numpy()):.2f} | Zufall Median {np.median(zuf):+.1f}, "
              f"p = {(np.sum(zuf >= O.Rw.sum()) + 1) / 301:.3f} | Wochen im Plus {(w > 0).mean():.0%} | Monate " + " ".join(f"{str(k)[2:]}:{v:+.1f}" for k, v in mon.items()), flush=True)
        if fenster == 6 and F == 3: O.to_csv("nacht/r494_wf_F3_6M.csv", index=False)
