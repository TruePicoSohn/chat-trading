# Runde 501: Belastungstests Gold-Kern (3 Familien, 2R) auf echten Ticks: Kosten 0,35/0,50/0,70 $, Verzoegerung 0/5/30/60 s; dazu Gold+Silber-Kern.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from ict_bausteine import kerzen, bausteine
from r481_ict_grid import ausfuehren, flat_zeit
from r482_ict_robust import signale as ict_sig
from r483_indikatoren_ticks import indikatoren
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
def sig_kern(asset):
    k = kerzen(asset, 15); b = bausteine(k, 5); S = [list(x) for x in ict_sig(b, "MSS", "Asien", True, 900, 0.5, 10)]
    E, I = indikatoren(k)
    for name, kz, tr in (("AsienRange", "NY", True), ("Vortag", "LondonOpen", False)):
        sg = E[name]; m = (sg != 0) & I["kz"][kz] & np.isfinite(I["atr"]) & (I["adx"] > 20); m[:210] = False
        if tr: m &= ((sg == 1) & (I["c"] > I["e200"])) | ((sg == -1) & (I["c"] < I["e200"]))
        for j in np.flatnonzero(m):
            sec = int(I["t"][j]) + 900; S.append([sec, int(sg[j]), 0, I["c"][j], I["c"][j] - sg[j] * 1.5 * I["atr"][j], sec])
    return np.array(sorted(S), dtype=np.float64)
alle = {}
for asset, kosten_liste in (("XAU", (0.35, 0.50, 0.70)), ("XAG", (0.03, 0.045))):
    s0, c1, hi, lo, *_ = raster(asset); S = sig_kern(asset); sec = S[:, 0].astype(np.int64); flat = flat_zeit(sec)
    for kosten in kosten_liste:
        for verz in (0, 5, 30, 60):
            R, te = ausfuehren(s0, c1, hi, lo, sec + verz, S[:, 1].astype(np.int64), S[:, 2].astype(np.int64), S[:, 3], S[:, 4], np.full(len(S), 2.0), S[:, 5].astype(np.int64) + verz, flat, kosten)
            ok = np.isfinite(R); r = R[ok]; tt = te[ok]; Xt = tt >= int(pd.Timestamp("2026-07-28").timestamp())
            print(f"{asset} Kosten {kosten} Verz. {verz:2d}s: {len(r)} Trades, PF {pf(r):.2f} (Testteil {pf(r[Xt]):.2f}), {r.sum():+.1f} R", flush=True)
            if verz == 0 and kosten == kosten_liste[0]: alle[asset] = pd.DataFrame({"t": tt, "R": r, "risiko": np.abs(S[ok, 3] - S[ok, 4]), "asset": asset})
    del c1, hi, lo
D = pd.concat(alle.values()).sort_values("t"); D["zeit"] = pd.to_datetime(D.t, unit="s"); w = D.set_index("zeit").R.resample("W").sum()
print(f"\nGold+Silber-Kern: {len(D)} Trades ({len(D) / len(w):.1f}/Woche), PF {pf(D.R.to_numpy()):.2f}, {D.R.sum():+.1f} R, Wochen im Plus {(w > 0).mean():.0%}, "
      f"Testteil PF {pf(D[D.zeit >= '2026-07-28'].R.to_numpy()):.2f}")
D.to_csv("nacht/r501_gold_silber_kern_trades.csv", index=False)
