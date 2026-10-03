# Runde 318 (Nacht-Zyklus 15): SPREAD-HANDEL MIT ZWEI BEINEN (marktneutral, gleicher Dollarbetrag je Bein), intraday.
# MNQ/MES (09:30-16:00, flat 16:00, Kosten MNQ 1,74 Pkt + MES 1,0 Pkt -> in Bp je Bein) und BTC/ETH (UTC-Tag, je Bein 8 Bp).
# Spread s = log(A) - beta*log(B), beta = rollierende Regression der 1-Min-Renditen (20 Vortage, nur Vergangenheit). z = (s - Mittel)/Std ueber Fenster W (30/60/120 Min oder seit Eroeffnung).
# Einstieg, wenn |z| > k (1,5/2/2,5/3): faden (Spread kehrt zurueck) oder mitgehen. Ausstieg: z kreuzt 0 / nach 60 Min / Sitzungsende. Ein Trade je Tag (der erste). Kontrolle: Muenze.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")

@numba.njit
def spread_sim(SP, Z, lo, hi, k, modus, aus, kost, ende):
    S, M = SP.shape; r = np.full(S, np.nan)
    for s in range(S):
        for t in range(lo, hi):
            z = Z[s, t]
            if not np.isfinite(z) or abs(z) <= k: continue
            d = -np.sign(z) if modus == 0 else np.sign(z)          # d = +1: Spread kaufen (A long, B short)
            last = ende - 1
            if aus == 1: last = min(t + 60, ende - 1)
            if aus == 0:
                for q in range(t + 1, ende):
                    if np.isfinite(Z[s, q]) and np.sign(Z[s, q]) != np.sign(z): last = q; break
            r[s] = d * (SP[s, last] - SP[s, t]) - kost; break
    return r

def paar(A_, B_, kostA, kostB, lo, hi, ende, name, rng):
    X = matrizen(A_) if A_ in ("MNQ", "BTC") else matrizen(A_); Y = matrizen(B_, X["raster"]); A, ok = ausrichten(X, Y)
    la = np.log(X["C"]) * 1e4; lb = np.log(A["C"]) * 1e4                       # in Bp
    ra = np.diff(la, axis=1, prepend=np.nan); rb = np.diff(lb, axis=1, prepend=np.nan)
    cov = np.nansum(ra * rb, 1); var = np.nansum(rb * rb, 1)
    beta = (pd.Series(cov).rolling(20, min_periods=5).sum() / pd.Series(var).rolling(20, min_periods=5).sum()).shift(1).to_numpy()
    SP = la - beta[:, None] * lb
    kost = kostA + np.nan_to_num(beta, nan=1.0) * kostB; kost_s = float(np.nanmedian(kost))
    rows = []; per = X["per"]
    for W in (30, 60, 120, 0):
        if W == 0:
            base = SP[:, lo:lo + 1]; m = SP - base; cnt = np.arange(SP.shape[1])[None, :] - lo + 1
            dev = np.where(np.arange(SP.shape[1])[None, :] >= lo, m, np.nan)
            sd = pd.Series(np.nanstd(np.diff(SP[:, lo:hi], axis=1), 1)).rolling(20, min_periods=5).mean().shift(1).to_numpy()[:, None] * np.sqrt(np.maximum(cnt, 1))
            Z = dev / sd
        else:
            df = pd.DataFrame(SP.T); mu = df.rolling(W, min_periods=W // 2).mean().T.to_numpy(); sd = df.rolling(W, min_periods=W // 2).std().T.to_numpy(); Z = (SP - mu) / sd
        for k in (1.5, 2.0, 2.5, 3.0):
            for modus, mn in ((0, "faden"), (1, "mitgehen")):
                for aus, an in ((0, "z kreuzt 0"), (1, "60 Min"), (2, "Sitzungsende")):
                    lo2 = lo + (W if W else 15)
                    r = spread_sim(SP, Z, lo2, hi, k, modus, aus, kost_s, ende); ok_ = ~np.isnan(r)
                    z_ = dict(Paar=name, Fenster=W if W else "seit Eroeffnung", k=k, Richtung=mn, Ausstieg=an, N=int(ok_.sum()), Kosten_Bp=round(kost_s, 1))
                    for p_, lab in enumerate("LPT"): z_["PF_" + lab] = round(pf(r[ok_ & (per == p_)]), 3)
                    z_["Mittel_Bp"] = round(np.nanmean(r), 2); rows.append(z_)
    return pd.DataFrame(rows)

rng = np.random.default_rng(318)
R1 = paar("MNQ", "ES", 1.74 / 20000 * 1e4, 1.0 / 5000 * 1e4, 930, 1290, 1320, "MNQ/MES", rng)
R2 = paar("BTC", "ETH", 8.0, 8.0, 60, 1380, 1440, "BTC/ETH", rng)
R = pd.concat([R1, R2]); R["besteht"] = (R.PF_L > 1) & (R.PF_P > 1) & (R.PF_T > 1); R.to_csv("nacht/r318_spread.csv", index=False)
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200)
print(R.groupby(["Paar", "Richtung"]).agg(Var=("besteht", "size"), bestanden=("besteht", "mean"), PF_L=("PF_L", "median"), PF_P=("PF_P", "median"), PF_T=("PF_T", "median"), Mittel=("Mittel_Bp", "median")).round(3))
for p_, g in R.groupby("Paar"):
    y = g.assign(s=np.minimum(g.PF_L, g.PF_P)).sort_values("s", ascending=False).head(12); print(f"\n{p_} beste (nach min(Lernen, Pruefen)):"); print(y.drop(columns=["s"]).to_string(index=False))
    y = g.assign(s=np.minimum(g.PF_L, g.PF_P)).sort_values("s", ascending=False).head(20); print(f"  Auswahl-Test Top-20 -> PF 2026 Median {y.PF_T.median():.2f} ({(y.PF_T > 1).mean():.0%} > 1)")
