# Runde 485: Portfolio aus den robusten Tick-Kandidaten (r482 ICT, r483 Indikatoren) -> Trade-Listen als CSV (dauerhaft im Repo),
# Kombination ueber Maerkte (je Markt hoechstens 1 Position gleichzeitig), Wochen-Statistik in R.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from ict_bausteine import kerzen, bausteine
from r481_ict_grid import ausfuehren, flat_zeit, KOSTEN
from r482_ict_robust import signale as ict_signale
from r483_indikatoren_ticks import indikatoren

KAND = [  # (Name, Asset, Art, Parameter)
    ("Gold FVG Asien+Trend 2R", "XAU", "ict", dict(art="FVG-Ruecklauf", kz="Asien", trend=True, tf=15, rr=2.0)),
    ("Gold MSS Asien+Trend 1R", "XAU", "ict", dict(art="MSS", kz="Asien", trend=True, tf=15, rr=1.0)),
    ("Silber FVG +Trend 2R", "XAG", "ict", dict(art="FVG-Ruecklauf", kz="alle", trend=True, tf=15, rr=2.0)),
    ("Silber VI 1R", "XAG", "ict", dict(art="VI-Ruecklauf", kz="alle", trend=False, tf=15, rr=1.0)),
    ("Gold AsienRange in NY +Trend+ADX 2R", "XAU", "ind", dict(name="AsienRange", kz="NY", trend=True, adx=True, tf=15, rr=2.0)),
    ("Gold Vortag LondonOpen +ADX 1R", "XAU", "ind", dict(name="Vortag", kz="LondonOpen", trend=False, adx=True, tf=15, rr=1.0)),
    ("Gold EMA9/21 Asien +ADX 3R", "XAU", "ind", dict(name="EMA9/21", kz="Asien", trend=False, adx=True, tf=15, rr=3.0)),
    ("Gold BB-Umkehr NY +Trend+ADX 2R", "XAU", "ind", dict(name="BB-Umkehr", kz="NY", trend=True, adx=True, tf=15, rr=2.0)),
]

def trades(asset, art, P, s0, c1, hi, lo):
    kosten = KOSTEN[asset]
    if art == "ict":
        b = bausteine(kerzen(asset, P["tf"]), 5); S = np.array(ict_signale(b, P["art"], P["kz"], P["trend"], P["tf"] * 60, 0.5, 10))
        sec = S[:, 0].astype(np.int64); d = S[:, 1].astype(np.int64); typ = S[:, 2].astype(np.int64); ref, stop, gl = S[:, 3], S[:, 4], S[:, 5].astype(np.int64)
    else:
        E, I = indikatoren(kerzen(asset, P["tf"])); sg = E[P["name"]]
        m = (sg != 0) & I["kz"][P["kz"]] & np.isfinite(I["atr"]); m[:210] = False
        if P["trend"]: m &= ((sg == 1) & (I["c"] > I["e200"])) | ((sg == -1) & (I["c"] < I["e200"]))
        if P["adx"]: m &= I["adx"] > 20
        idx = np.flatnonzero(m); d = sg[idx].astype(np.int64); ref = I["c"][idx]; stop = ref - d * 1.5 * I["atr"][idx]
        sec = (I["t"][idx] + P["tf"] * 60).astype(np.int64); typ = np.zeros(len(idx), np.int64); gl = sec
    flat = flat_zeit(sec)
    R, te = ausfuehren(s0, c1, hi, lo, sec, d, typ, ref, stop, np.full(len(sec), P["rr"]), gl, flat, kosten)
    ok = np.isfinite(R); risiko = np.abs(ref - stop)[ok]
    return pd.DataFrame({"t_ein": te[ok], "R": R[ok], "risiko_preis": risiko, "dir": d[ok]})

if __name__ == "__main__":
    alle = []
    for asset in ("XAU", "XAG"):
        s0, c1, hi, lo, *_ = raster(asset)
        for name, a, art, P in [k for k in KAND if k[1] == asset]:
            t = trades(asset, art, P, s0, c1, hi, lo); t["strategie"] = name; t["asset"] = asset; alle.append(t)
            pf = t.R[t.R > 0].sum() / -t.R[t.R < 0].sum()
            print(f"{name}: {len(t)} Trades, PF {pf:.2f}, WR {(t.R > 0).mean():.0%}, {t.R.sum():+.1f} R", flush=True)
        del c1, hi, lo
    T = pd.concat(alle).sort_values("t_ein").reset_index(drop=True); T["zeit"] = pd.to_datetime(T.t_ein, unit="s")
    T.to_csv("nacht/r485_portfolio_trades.csv", index=False)
    # Portfolio-Wochen (alle Strategien je 1 R, Ueberlappung erlaubt)
    w = T.set_index("zeit").R.resample("W").sum(); m = T.set_index("zeit").R.resample("ME").sum()
    pf = T.R[T.R > 0].sum() / -T.R[T.R < 0].sum(); eq = T.R.cumsum()
    print(f"\nPORTFOLIO: {len(T)} Trades ({len(T) / max(1, len(w)):.1f}/Woche), PF {pf:.2f}, {T.R.sum():+.1f} R, Wochen im Plus {(w > 0).mean():.0%} ({(w > 0).sum()}/{len(w)}), "
          f"Monate im Plus {(m > 0).sum()}/{len(m)}, max. Rueckgang {(eq.cummax() - eq).max():.1f} R, schlechteste Woche {w.min():+.1f} R")
    print("Korrelation der Strategien (Wochen-R):"); print(T.pivot_table(index=pd.Grouper(key="zeit", freq="W"), columns="strategie", values="R", aggfunc="sum").fillna(0).corr().round(2).to_string())
