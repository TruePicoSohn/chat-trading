# Runde 356: KEY-LEVEL-FILTER AUF DEN PLAN (5 Jahre, 1m). Je Baustein: alle Trades / nur an Level (<=1,5 bzw. <=4 Pkt vom Einstieg) / nur ohne Level, und je Level-Typ.
# Level wie levels.py (Vortag VAH/VAL/POC/PDH/PDL, Vorwoche pwVAH/pwVAL/pwPOC, Sitzungs-/Wochen-VWAP bis zur Vorminute). Kennzahlen aus metriken.py.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from metriken import kennzahlen
src = open("nacht/r341.py").read(); exec(src.split("namen = list(ROWS)")[0])
LV = pd.read_parquet("nacht/levels_mnq.parquet").set_index("t"); LVN = ["VAH", "VAL", "POC", "PDH", "PDL", "pwVAH", "pwVAL", "pwPOC", "VWAP Sitzung", "VWAP Woche"]
def einstieg(r):
    mi_, o = G[r[1]][0], G[r[1]][1]; i = int(np.searchsorted(mi_, r[2])); return o[min(i, len(o) - 1)]
def tstempel(r):
    return int(pd.Timestamp(f"{r[1]} {r[2] // 60:02d}:{r[2] % 60:02d}", tz="America/New_York").tz_convert("UTC").value // 10**9)
alt = ["L", "P", "C", "B", "W", "N3", "I", "NFP"]; rows = []; ALLE = list(TAGE_)
for k in alt + ["Plan"]:
    rr = sum((ROWS[b] for b in alt[:-1]), []) if k == "Plan" else ROWS[k]
    rr = [r for r in rr if r[1] in G]                                    # nur Tage mit Minutendaten
    px = np.array([einstieg(r) for r in rr]); tsx = np.array([tstempel(r) for r in rr]); L_ = LV.reindex(tsx)[LVN].to_numpy()
    dist = np.abs(L_ - px[:, None]); dist = np.where(np.isnan(dist), 1e9, dist); j = dist.argmin(1); dm = dist[np.arange(len(j)), j]
    FIL = {"alle": np.ones(len(rr), bool), "an Level <=1,5": dm <= 1.5, "an Level <=4": dm <= 4, "an Level <=10": dm <= 10, "kein Level (>10)": dm > 10}
    for n_, l in enumerate(LVN): FIL[f"nur {l} (<=4)"] = (j == n_) & (dm <= 4)
    for fn, m in FIL.items():
        if m.sum() < 15: continue
        sel = [r for r, mm in zip(rr, m) if mm]; z = kennzahlen([r[5] for r in sel], [r[1] for r in sel], ALLE, f"{'Plan gesamt' if k == 'Plan' else 'Baustein ' + k} | {fn}")
        z["Anteil_Trades"] = f"{m.mean():.0%}"; per = np.array([0 if r[1] < "2024-01-01" else (1 if r[1] < "2026-01-01" else 2) for r in sel]); v = np.array([r[5] for r in sel])
        for q, lab in enumerate("LPT"): z[f"PF_{lab}"] = round(v[(per == q) & (v > 0)].sum() / max(-v[(per == q) & (v <= 0)].sum(), 1e-9), 2)
        rows.append(z)
R = pd.DataFrame(rows); R.to_csv("nacht/r356_plan_keylevel.csv", index=False); pd.set_option("display.width", 330); pd.set_option("display.max_rows", 300); pd.set_option("display.max_colwidth", 50)
print(R[["Strategie", "Zeitraum", "Anteil_Trades", "Trades_je_Tag", "Winrate", "Profitfaktor", "PF_L", "PF_P", "PF_T", "PnL_je_Tag", "max_Gewinnserie", "max_Verlustserie", "bester_Tag", "schlechtester_Tag", "max_Plus_Tage_Serie", "max_Einkommen_Serie", "max_Minus_Tage_Serie", "max_Rueckgang"]].to_string(index=False))
