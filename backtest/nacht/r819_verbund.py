# r819: Nasdaq-Verbund Kern-Bot V2 + V3 Rauschband + MSNR-Durchbruch + FVG-10m/MSNR-4h fuer >= 3 Trades/Tag. Vorab nacht/r819_vorab.json (Commit aae042f).
# Aufruf: cd backtest && python3 nacht/r819_verbund.py
import sys, io, contextlib, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
G = {"__name__": "modul"}; exec(open("nacht/r589_kombination.py").read().rsplit('if __name__ == "__main__":', 1)[0], G)
K = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r803_ict_kern.py").read().rsplit('if __name__ == "__main__":', 1)[0].replace("@numba.njit(cache=True)", "@numba.njit"), K)
LOG = []
def p(*a): s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

g5, g75, g81 = G["g5"], G["g75"], G["g81"]
DS = {k: g5["laden"](q) for k, q in (("nq", "daten/nq_1m_db.parquet"), ("mnq", "daten/mnq_1m_db.parquet"))}; DB = {k: g5["tagesbalken"](D) for k, D in DS.items()}
ST = {"V3": G["pine_strom"](lambda D, X, j, k, DB: g5["v3_noise"](D, X, j), DS, DB)}
m = pd.concat([g75["strom_msnr"]("daten/nq_1m_db.parquet", (2010, 2018), True, 0.3), g75["strom_msnr"]("daten/mnq_1m_db.parquet", (2019, 2026), False, 0.3)])
ST["MSNR"] = pd.DataFrame({"tag": m.tag, "pkt": m.R * m.Req}); fv = []
for pfad, jahre, skal in (("daten/nq_1m_db.parquet", (2010, 2018), True), ("daten/mnq_1m_db.parquet", (2019, 2026), False)):
    D, LV = g81["g78"]["laden"](pfad); S = g81["g78"]["setups_alle"](D, LV, 0.1, 12); fv.append(g81["strom_fvg"](D, S, "A1 FVG 10m Kante Ziel MSNR-4h", jahre, skal)); del D, LV, S
fv = pd.concat(fv); ST["FVG"] = pd.DataFrame({"tag": fv.tag, "pkt": fv.R * fv.Req})
kern_usd, kern_n = [], []
for pfad, skal, (j0, j1) in (("daten/nq_1m_db.parquet", True, (2010, 2018)), ("daten/mnq_1m_db.parquet", False, (2019, 2026))):
    D = K["lade"](pfad); m_ = D["JAHR"] <= j1; D = K["vorbereiten"]({k: v[m_] for k, v in D.items()})
    jt = pd.Series(D["JAHR"], index=D["TAG"]).groupby(level=0).first()
    kal_ = np.array(sorted(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if j0 <= jt.get(t, 0) <= j1))
    T = K["kand"](D, K["BASIS"], skal); T = T[T.tag.isin(kal_)].reset_index(drop=True); y, out = K["tagesreihe"](T, kal_)
    kern_usd.append(y); kern_n.append(pd.Series((out != 0).astype(int)).groupby(T.tag.to_numpy()).sum().reindex(kal_, fill_value=0))
kern3 = pd.concat(kern_usd); kn = pd.concat(kern_n); kal = kern3.index.to_numpy()
jahr = (G["EPOCHE"] + pd.to_timedelta(kal, unit="D")).year.to_numpy()
P = pd.DataFrame({nm: X.groupby("tag").pkt.sum().reindex(kal, fill_value=0.0).to_numpy() * 2.0 for nm, X in ST.items()}, index=kal)
P.insert(0, "Kern", kern3.to_numpy() / 3.0)                                      # Kern-Bot auf 1 MNQ
N = pd.DataFrame({nm: X.groupby("tag").size().reindex(kal, fill_value=0).to_numpy() for nm, X in ST.items()}, index=kal); N.insert(0, "Kern", kn.to_numpy())
P["VERBUND"] = P[["Kern", "V3", "MSNR", "FVG"]].sum(1); N["VERBUND"] = N[["Kern", "V3", "MSNR", "FVG"]].sum(1)
sh = lambda x: x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else np.nan
pfd = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
dd = lambda x: float((x.cumsum().cummax() - x.cumsum()).max())
p("r819 - Nasdaq-Verbund fuer >= 3 Trades/Tag | Vorab nacht/r819_vorab.json (Commit aae042f) | je Baustein 1 MNQ, Kosten 1,74 Pkt")
p(f"Tage {len(kal)} | Epoche {G['EPOCHE'].date()} | erster Tag {(G['EPOCHE'] + pd.Timedelta(days=int(kal[0]))).date()} | letzter {(G['EPOCHE'] + pd.Timedelta(days=int(kal[-1]))).date()}")
for zn, zm in (("2010-18", jahr <= 2018), ("2019-26", jahr >= 2019)):
    p(f"\n=== {zn} ({zm.sum()} Tage)")
    for nm in P.columns:
        x = P[nm][zm]; n = N[nm][zm]
        p(f"  {nm:8s} {n.mean():4.2f} Trades/Tag | Tage mit >= 3: {np.mean(n >= 3):4.0%} | ohne Trade {np.mean(n == 0):4.0%} | Sharpe {sh(x):5.2f} | PF (Tage) {pfd(x):.2f} | "
          f"{x.sum() / (zm.sum() / 21):+6,.0f} $/Monat | Rueckgang {dd(x):7,.0f} $ | schlechtester Tag {x.min():+6,.0f} $")
p("\nKorrelation Tagesergebnisse 2019-26:"); p(P[["Kern", "V3", "MSNR", "FVG"]][jahr >= 2019].corr().round(2).to_string())
# Lucid 50K Flex: Verbund auf gleiche Tages-Schwankung wie Kern-Bot mit 3 MNQ skaliert
rng = np.random.default_rng(819); NS = 10000; BLK = 10
def lucid(y):
    st = rng.integers(0, len(y) - BLK, size=(NS, 120 // BLK + 1)); Q = y[(st[:, :, None] + np.arange(BLK)).reshape(NS, -1)[:, :120]]
    E = np.minimum(Q, 1150).cumsum(1); grenze = np.minimum(np.maximum.accumulate(np.maximum(E, 0), 1), 2000) - 2000
    ok = E >= 3000; tot = E <= grenze; t_ok = np.where(ok.any(1), ok.argmax(1), 999); t_tot = np.where(tot.any(1), tot.argmax(1), 999)
    b = (t_ok < t_tot) & (t_ok < 999); return b.mean(), (np.median(t_ok[b]) + 1) if b.any() else np.nan
z = jahr >= 2019; k3 = kern3[z].to_numpy(); fak = k3.std() / P.VERBUND[z].std(); vb = P.VERBUND[z].to_numpy() * fak
p(f"\nLucid 50K Eval 2019-26 (gleiche Schwankung, Verbund x {fak:.2f} MNQ je Baustein):")
for nm, y in (("Kern-Bot 3 MNQ", k3), ("Verbund", vb)):
    a, t = lucid(y); p(f"  {nm:15s} Sharpe {sh(pd.Series(y)):.2f} | {y.sum() / (len(y) / 21):+,.0f} $/Monat | bestanden {a:.0%} | Tage bis bestanden Median {t:.0f}")
zv = N.VERBUND.mean() >= 3; ok2 = all((sh(P.VERBUND[m_]) > 0) and (pfd(P.VERBUND[m_]) > 1.1) for m_ in (jahr <= 2018, jahr >= 2019)); ok3 = sh(P.VERBUND[z]) >= sh(kern3[z])
p(f"\n=============== ERGEBNIS r819: Schnitt {N.VERBUND.mean():.2f} Trades/Tag ({'>= 3' if zv else '< 3'}) | beide Zeitraeume Sharpe>0 & PF>1,1: {ok2} | Sharpe 2019-26 >= Kern-Bot: {ok3} -> "
  + ("ZIEL ERREICHT" if (zv and ok2 and ok3) else "ZIEL NICHT VOLL ERREICHT"))
P.to_parquet("nacht/r819_tage.parquet"); N.to_parquet("nacht/r819_trades_je_tag.parquet"); open("nacht/r819_log.txt", "w").write("\n".join(LOG) + "\n")
