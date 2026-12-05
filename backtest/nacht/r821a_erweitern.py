# r821a: Nasdaq-Verbund erweitern - Kandidaten aus der r578-Bibliothek + VB85/V1-ORB, Auswahl NUR auf 2010-18, Pruefung 2019-26. Vorab nacht/r821_vorab.json (Commit 269b0ad).
# Aufruf: cd backtest && python3 nacht/r821a_erweitern.py
import sys, re, json, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
G = {"__name__": "modul"}; exec(open("nacht/r589_kombination.py").read().rsplit('if __name__ == "__main__":', 1)[0], G)
g5, g81 = G["g5"], G["g81"]; g78 = g81["g78"]; LOG = []
def p(*a): s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
BASIS_FVG = "A1 FVG 10m Kante Ziel MSNR-4h"
T819 = pd.read_parquet("nacht/r819_tage.parquet"); kal = T819.index.to_numpy(); jahr = (G["EPOCHE"] + pd.to_timedelta(kal, unit="D")).year.to_numpy()
L, P_ = jahr <= 2018, jahr >= 2019
ST = {}
for pfad, jahre, skal in (("daten/nq_1m_db.parquet", (2010, 2018), True), ("daten/mnq_1m_db.parquet", (2019, 2026), False)):
    D, LV = g78["laden"](pfad); S = g78["setups_alle"](D, LV, 0.1, 12)
    for nm in S:
        tf = int(re.search(r" (\d+)m ", nm).group(1))
        if tf < 5 or nm == BASIS_FVG: continue
        ST.setdefault(nm, []).append(g81["strom_fvg"](D, S, nm, jahre, skal))
    p(f"{pfad}: {len(S)} Setup-Namen, davon Kandidaten {len(ST)}"); del D, LV, S
ST = {nm: pd.concat(v) for nm, v in ST.items()}
DS = {k: g5["laden"](q) for k, q in (("nq", "daten/nq_1m_db.parquet"), ("mnq", "daten/mnq_1m_db.parquet"))}; DB = {k: g5["tagesbalken"](D) for k, D in DS.items()}
vb = G["pine_strom"](lambda D, X, j, k, DB: g5["vb85"](D, X, DB[k], j), DS, DB); ST["VB 85"] = vb.assign(R=vb.pkt, Req=1.0)
v1 = G["pine_strom"](lambda D, X, j, k, DB: g5["v1_orb"](D, X, j, (pd.Series(D["CROH"]).groupby(D["JAHR"]).median()[j[0]] / 20000.0 if k == "nq" else 1.0)), DS, DB)
ST["V1 ORB"] = v1.assign(R=v1.pkt, Req=1.0); del DS
C = pd.DataFrame({nm: (X.R * X.Req * 2.0).groupby(X.tag).sum().reindex(kal, fill_value=0.0).to_numpy() for nm, X in ST.items()}, index=kal)
NT = pd.Series({nm: int((pd.Series(X.tag.values).map(lambda t: t in set(kal[L]))).sum()) for nm, X in ST.items()})
sh = lambda x: x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else np.nan
pfd = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
zul = [nm for nm in C if NT[nm] >= 100 and pfd(C[nm][L]) >= 1.05 and sh(C[nm][L]) >= 0.3]
p(f"\nKandidaten gesamt {C.shape[1]} | zulaessig (Lernen: >= 100 Trades, PF Tage >= 1,05, Sharpe >= 0,3): {len(zul)}")
V = T819[["Kern", "V3", "MSNR", "FVG"]].copy(); gew = []
for schritt in range(8):
    basis = V.sum(1); s0 = sh(basis[L]); best = None
    for nm in zul:
        if nm in gew: continue
        if np.corrcoef(C[nm][L], basis[L])[0, 1] > 0.5: continue
        s1 = sh((basis + C[nm])[L])
        if best is None or s1 > best[1]: best = (nm, s1)
    if best is None or best[1] - s0 < 0.02: break
    gew.append(best[0]); V[best[0]] = C[best[0]]; p(f"  Aufnahme {schritt + 1}: {best[0]:55s} Lern-Sharpe {s0:.2f} -> {best[1]:.2f} | Lernen PF {pfd(C[best[0]][L]):.2f}, Pruefen PF {pfd(C[best[0]][P_]):.2f}")
p(f"Aufgenommen: {len(gew)}")
alt = T819[["Kern", "V3", "MSNR", "FVG"]].sum(1); neu = V.sum(1)
NTD = lambda X: X.groupby("tag").size().reindex(kal, fill_value=0)
N819 = pd.read_parquet("nacht/r819_trades_je_tag.parquet").VERBUND; Nneu = N819 + sum(NTD(ST[nm]) for nm in gew) if gew else N819
dd = lambda x: float((x.cumsum().cummax() - x.cumsum()).max())
for zn, zm in (("Lernen 2010-18", L), ("Pruefen 2019-26", P_)):
    for nm, x, n in (("Verbund r819", alt, N819), ("Verbund erweitert", neu, Nneu)):
        p(f"  {zn:16s} {nm:18s} Sharpe {sh(x[zm]):.2f} | PF (Tage) {pfd(x[zm]):.2f} | {x[zm].sum() / (zm.sum() / 21):+6,.0f} $/Monat | Rueckgang {dd(x[zm]):7,.0f} $ | {n[zm].mean():.2f} Trades/Tag")
if gew:
    p("\nEinzeln im Pruefzeitraum (je 1 MNQ):")
    for nm in gew: p(f"  {nm:55s} Sharpe {sh(C[nm][P_]):5.2f} | PF {pfd(C[nm][P_]):.2f} | {C[nm][P_].sum() / (P_.sum() / 21):+5,.0f} $/Monat | {NTD(ST[nm])[P_].mean():.2f} Trades/Tag")
rng = np.random.default_rng(821); NS = 10000; BLK = 10
def lucid(y):
    st = rng.integers(0, len(y) - BLK, size=(NS, 120 // BLK + 1)); Q = y[(st[:, :, None] + np.arange(BLK)).reshape(NS, -1)[:, :120]]
    E = np.minimum(Q, 1150).cumsum(1); grenze = np.minimum(np.maximum.accumulate(np.maximum(E, 0), 1), 2000) - 2000
    ok = E >= 3000; tot = E <= grenze; t_ok = np.where(ok.any(1), ok.argmax(1), 999); t_tot = np.where(tot.any(1), tot.argmax(1), 999)
    b = (t_ok < t_tot) & (t_ok < 999); return b.mean(), (t_tot < t_ok).mean(), (np.median(t_ok[b]) + 1) if b.any() else np.nan
a_, n_ = alt[P_].to_numpy(), neu[P_].to_numpy(); fak = a_.std() / n_.std()
p(f"\nLucid 50K Eval 2019-26:")
for nm, y in (("r819, 1 MNQ je Baustein", a_), ("erweitert, 1 MNQ je Baustein", n_), (f"erweitert, gleiche Schwankung wie r819 (x{fak:.2f})", n_ * fak)):
    b, w, t = lucid(y); p(f"  {nm:45s} bestanden {b:.0%} | Konto weg {w:.0%} | Tage {t:.0f} | Sharpe {sh(pd.Series(y)):.2f}")
besser = sh(neu[P_]) > sh(alt[P_])
p(f"\n=============== ERGEBNIS r821a: {len(gew)} Bausteine aufgenommen | Pruef-Sharpe {sh(alt[P_]):.2f} -> {sh(neu[P_]):.2f} -> " + ("BESSER" if besser and gew else "NICHT BESSER"))
json.dump({"aufgenommen": gew}, open("nacht/r821a_auswahl.json", "w"), ensure_ascii=False, indent=1)
C[gew].assign(tag=kal).to_parquet("nacht/r821a_neue_tage.parquet") if gew else None
open("nacht/r821a_log.txt", "w").write("\n".join(LOG) + "\n")
