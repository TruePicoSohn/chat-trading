# r619: Nutzer-MT5-Bericht NAS100ft (Kern-Bot-EA, M1, 2026-01-01..11-25, eine Position) -> Trades in Index-Punkten -> als MNQ (2 $/Pkt je Kontrakt) durch das
# MFFU-Builder-50K-Kontomodell (wie r616: Eval +3.000, MLL 2.000 EOD, Tagesverlust 1.000, Auszahlung ab 2.600 / max 2.000 / 80 %, 70 $ je Versuch, neues Konto nach Bruch).
import sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, openpyxl
src = open("nacht/r616_mffu_gold_bericht.py").read(); exec(src[src.index("def konten("):src.index("L, A, G = konten(kal, tr)")])
P = "/root/.claude/uploads/753563d0-4c33-5f8a-8539-feba54a2882c/fded1665-nasdaq_1_min_chart.xlsx"
rows = [r for r in openpyxl.load_workbook(P, data_only=True).active.iter_rows(values_only=True)]
i0 = next(i for i, r in enumerate(rows) if r[0] == "Trades"); kopf = [str(x) for x in rows[i0 + 1]]
T = pd.DataFrame([r for r in rows[i0 + 2:] if r[0] and r[2] not in (None, "balance")], columns=kopf).dropna(subset=["Richtung"]).reset_index(drop=True)
T["Zeit"] = pd.to_datetime(T.Zeit); T[["Preis", "Gewinn", "Volumen"]] = T[["Preis", "Gewinn", "Volumen"]].astype(float)
E, X = T.iloc[0::2].reset_index(drop=True), T.iloc[1::2].reset_index(drop=True)
pkt = np.where(E.Typ == "buy", 1, -1) * (X.Preis.values - E.Preis.values)
assert np.allclose(pkt * E.Volumen.values / 0.01, X.Gewinn.values, atol=1.0)
ny = X.Zeit - pd.Timedelta(hours=7); tage = (ny.dt.normalize() - pd.Timestamp("2000-01-01")).dt.days.values
kal = np.array([(t - pd.Timestamp("2000-01-01")).days for t in pd.bdate_range(ny.min().normalize(), ny.max().normalize())])
dat = lambda x: (pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(x))).strftime("%Y-%m-%d")
print(f"{len(pkt)} Trades, {pkt.sum():,.1f} Punkte je Kontrakt, {dat(kal[0])} .. {dat(kal[-1])} ({len(kal) / 21:.1f} Monate)")
for n in (1, 2, 3):
    tr = {}
    for t, p in zip(tages if False else tage, pkt): tr.setdefault(int(t), []).append(p * 2.0 * n)
    L, A, G = konten(kal, tr); s = sum(a for _, a, _ in A); g = L[L.Ergebnis == "geplatzt"]
    print(f"\n=== {n} MNQ: ohne Kontoregeln {pkt.sum() * 2 * n:,.0f} $ | Konten {L.Konto.max()}, geplatzt {len(g)} (Eval {int((g.Phase == 'eval').sum())}, Funded {int((g.Phase == 'funded').sum())}), "
          f"Evals bestanden {int((L.Ergebnis == 'bestanden').sum())} | Auszahlungen {len(A)} = {s:,.0f} $ | Gebuehren {G:,.0f} $ | NETTO {s - G:+,.0f} $")
    for k, a, t in A: print(f"   Auszahlung {dat(t)}: {a:,.0f} $ (Konto {k})")
    L2 = L.copy(); L2["Start"] = L2.Start.map(dat); L2["Ende"] = L2.Ende.map(dat); print(L2.to_string(index=False))
