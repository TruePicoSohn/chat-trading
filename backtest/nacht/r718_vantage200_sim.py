# r718: Live-Konto Vantage mit 200 $ Start - Kern-Bot V2 (NAS100) + Gold ALT+NEU (XAUUSD) mit den Regeln der Vantage-EAs:
# Risiko 2 % (Kern) bzw. 1 % + 1 % (Gold) vom Konto, Mindest-Lot (0,01) erlaubt bis 25 % Risiko, Konto-Stopp unter 40 % vom Start.
# Grundlage: Trades 2021-2026 aus r707 (V2 auf MNQ-Minuten, GNF r677), 0,01 Lot NAS100 = 0,1 MNQ, 0,01 Lot XAUUSD = 0,1 MGC.
# Block-Bootstrap (20 Handelstage) ueber 12 Monate, 10.000 Pfade. Beschreibend.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r707_portfolio.py").read().split('\nif __name__ == "__main__":')[0], m)
K = m["mnq_v2"](); G = m["gold"](); G = G[G.datum >= "2021-01-01"]
K["einheit_usd"] = K.usd / 30.0; K["einheit_r"] = K.risiko / 30.0; K["teile"] = 1
gq = pd.read_parquet("nacht/r677_gnf_alle.parquet").drop_duplicates("tag"); gq["datum"] = m["TAG0"] + pd.to_timedelta(gq.tag.astype(int), unit="D")
G = G.merge(gq[["datum", "q"]], on="datum", how="left"); G["teile"] = (G.q > 0.5).astype(int) + (G.q > 0.75).astype(int)
G["einheit_usd"] = G.usd / 10.0 / G.teile; G["einheit_r"] = G.risiko / 10.0 / G.teile
tage = pd.bdate_range("2021-01-04", min(K.datum.max(), G.datum.max())); idx = {d: i for i, d in enumerate(tage)}
TK = [[] for _ in tage]; TG = [[] for _ in tage]
for r in K.itertuples():
    if r.datum in idx: TK[idx[r.datum]].append((r.einheit_usd, r.einheit_r, 1))
for r in G.itertuples():
    if r.datum in idx: TG[idx[r.datum]].append((r.einheit_usd, r.einheit_r, int(r.teile)))

def einheiten(eq, risiko_einheit, ziel_pct, cap=25.0):
    n = int(np.floor(eq * ziel_pct / 100.0 / risiko_einheit))
    if n >= 1: return n
    return 1 if risiko_einheit / eq * 100.0 <= cap else 0

def pfad(tag_idx, kern=True, gold=True, start=200.0, stopp=0.4):
    eq = start; minimum = eq
    for t in tag_idx:
        if eq < stopp * start: break
        for liste, ist_gold in ((TK[t], False), (TG[t], True)):
            if (ist_gold and not gold) or (not ist_gold and not kern): continue
            for usd, rr, teile in liste:
                if eq < stopp * start: break
                if not ist_gold: n = einheiten(eq, rr, 2.0)
                else:
                    n = sum(einheiten(eq, rr, 1.0) for _ in range(teile))
                    if n * rr / eq * 100.0 > max(25.0, teile * 1.0): n = einheiten(eq, rr, 1.0)
                    if n * rr / eq * 100.0 > max(25.0, 1.0): n = 0
                eq += n * usd; minimum = min(minimum, eq)
    return eq, eq < stopp * start, minimum

rng = np.random.default_rng(718); N = 10000; L = 252
for nm, kz, gz in (("Kern V2 + Gold", True, True), ("nur Kern V2", True, False), ("nur Gold", False, True)):
    E = []; S = []; MN = []
    for _ in range(N):
        st = rng.integers(0, len(tage) - 20, size=13); ti = (st[:, None] + np.arange(20)[None, :]).ravel()[:L]
        e, s, mn = pfad(ti, kz, gz); E.append(e); S.append(s); MN.append(mn)
    E = np.array(E); S = np.array(S); MN = np.array(MN)
    print(f"{nm:16s}: nach 12 Monaten Median {np.median(E):7.0f} $ | 5 % {np.quantile(E, .05):6.0f} | 95 % {np.quantile(E, .95):7.0f} | "
          f"Konto-Stopp (unter 80 $) {100 * S.mean():4.1f} % | zwischendurch unter 100 $ {100 * (MN < 100).mean():4.1f} %")
print(f"Historie 2021-2026: Kern-Trades {len(K)}, Gold-Tage {len(G)}; je Einheit (0,01 Lot): Kern-Risiko Median {K.einheit_r.median():.1f} $, Gold-Risiko Median {G.einheit_r.median():.1f} $")
