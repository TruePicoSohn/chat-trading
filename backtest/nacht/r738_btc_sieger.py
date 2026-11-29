# r738 (Vorab nacht/r738_vorab.json, Commit a664689): BTC-Landschaft r671 B - beste Varianten der letzten 2 Jahre + Walk-forward "Sieger nehmen".
import sys, itertools, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; exec(open("nacht/r671_btc_zeitstruktur.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
TB, nm_, tsr, KOST = g["TB"], g["nm_"], g["tsr"], g["KOST"]
zeiten = sorted({s for s in TB if s is not None and s != 61200}, key=lambda s: (s - 64800) % 86400) + [61200]
T = g["tagestabelle"](g["ds"], g["de"], g["DAYR"], g["TSR"], g["MO"], g["MH"], g["ML"], g["MC"], zeiten)
T["jahr"] = g["JAHR_TAG"][T.d.values]; T["wt"] = g["WT_TAG"][T.d.values]; T = T[T.jahr >= 2018].reset_index(drop=True)
datum = pd.to_datetime(T.d.values + g["d0"], unit="D", origin="2000-01-01").values
a = T.a.values; atrv = T.ATRv.values; werk = T.wt.values < 5; nT = len(T); MO, MH, ML, MC = g["MO"], g["MH"], g["ML"], g["MC"]
kcol = lambda s: a if s is None else T[f"k{s}"].values; LS = {}
def ls(e_s, x_s, st):
    key = (e_s, x_s, st)
    if key not in LS:
        e = kcol(e_s).astype(np.int64); x = kcol(x_s).astype(np.int64); ok = ((e >= a) if e_s is None else (e > a)) & (x > e) & np.isfinite(atrv) & werk; i = np.flatnonzero(ok)
        sa = np.nan_to_num(atrv) * st; L = np.full(nT, np.nan); S = np.full(nT, np.nan)
        L[i] = g["handel"](e[i], x[i], np.ones(len(i), np.int64), sa[i], MO, MH, ML) / MO[e[i]] - KOST
        S[i] = g["handel"](e[i], x[i], -np.ones(len(i), np.int64), sa[i], MO, MH, ML) / MO[e[i]] - KOST
        LS[key] = (L, S, ok)
    return LS[key]
VAR = {}
for i_, j_, l_ in itertools.combinations(range(len(TB)), 3):
    s0, s1, x = TB[i_], TB[j_], TB[l_]; lang = (tsr(s1) - tsr(s0)) / 82800.0; k0, k1 = kcol(s0), kcol(s1)
    r = np.where((k0 >= a) & (k1 > k0), MC[np.maximum(k1 - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
    for st in (0.0, 0.5):
        L, S, ok = ls(s1, x, st)
        for k in (0.5, 1.0, 1.5):
            sel = ok & np.isfinite(r) & (np.abs(r) > k * atrv * np.sqrt(lang))
            if sel.sum() < 20: continue
            for rich, sg in (("mit", 1), ("gegen", -1)):
                net = np.where(sg * r[sel] > 0, L[sel], S[sel])
                VAR[f"{nm_(s0)}-{nm_(s1)} -> {nm_(s1)}-{nm_(x)} {rich} k{k} st{st}"] = pd.Series(net, index=datum[sel])
print(f"Varianten {len(VAR)}, Daten {pd.Timestamp(datum.min()).date()}..{pd.Timestamp(datum.max()).date()}")
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-12) if len(v) else np.nan
# (a) beschreibend
z = []
for nm, s in VAR.items():
    j = s["2024-11-01":"2026-10-31"]; v = s[:"2024-10-31"]
    if len(j) >= 30: z.append(dict(Variante=nm, PF_letzte2J=pf(j.values), N=len(j), Rendite_letzte2J=100 * j.sum(), PF_davor=pf(v.values), N_davor=len(v)))
A = pd.DataFrame(z).sort_values("PF_letzte2J", ascending=False); pd.set_option("display.width", 220)
print("\n(a) Top 15 BTC-Varianten 11/2024-10/2026 (nach Kosten 0,08 %):"); print(A.head(15).round(2).to_string(index=False))
print(f"   Varianten mit PF >= 1,5 in den letzten 2 Jahren: {(A.PF_letzte2J >= 1.5).sum()} von {len(A)}; davon mit PF davor < 1: {((A.PF_letzte2J >= 1.5) & (A.PF_davor < 1)).sum()}")
# (b) Walk-forward
rng = np.random.default_rng(738); stich = pd.date_range("2020-01-01", "2026-07-01", freq="6MS"); rows = []
for t0 in stich:
    lb, fw = (t0 - pd.DateOffset(months=24), t0), (t0, t0 + pd.DateOffset(months=6))
    sc = {nm: pf(s[lb[0]:lb[1] - pd.Timedelta(days=1)].values) for nm, s in VAR.items() if len(s[lb[0]:lb[1] - pd.Timedelta(days=1)]) >= 30}
    top = sorted(sc, key=sc.get, reverse=True)[:10]
    def fwd(names): v = np.concatenate([VAR[n][fw[0]:fw[1] - pd.Timedelta(days=1)].values for n in names]); return pf(v), v.sum() / len(names)
    pt, rt = fwd(top); alle = list(sc); pa, ra = fwd(alle)
    zuf = [fwd(list(rng.choice(alle, 10, replace=False)))[0] for _ in range(200)]
    rows.append(dict(Halbjahr=f"{t0:%Y-%m}", PF_Top10=pt, Rendite_Top10_pct=100 * rt, PF_alle=pa, PF_Zufall_Median=np.median(zuf), Top10_ueber_Zufall=pt > np.median(zuf),
                     bester_Rueckblick_PF=sc[top[0]]))
W = pd.DataFrame(rows); print("\n(b) Walk-forward: Top 10 der letzten 24 Monate, gehandelt im naechsten Halbjahr:"); print(W.round(2).to_string(index=False))
ok = (W.PF_Top10 > 1).mean() >= 0.7 and W.PF_Top10.mean() >= 1.15 and W.Top10_ueber_Zufall.mean() > 0.5
print(f"Folge-PF > 1 in {100 * (W.PF_Top10 > 1).mean():.0f} % der Halbjahre, Mittel {W.PF_Top10.mean():.2f}, ueber Zufall in {100 * W.Top10_ueber_Zufall.mean():.0f} % "
      f"-> 'Sieger nehmen' {'TAUGT' if ok else 'taugt NICHT'}")
A.to_csv("nacht/r738_top_letzte2J.csv", index=False); W.to_csv("nacht/r738_walkforward.csv", index=False)
