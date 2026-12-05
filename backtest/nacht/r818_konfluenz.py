# r818: Kern-Bot V2 + Staerke-Bestaetigungen (H1, F07, Rauschband, Luecke, Trend). Vorab nacht/r818_vorab.json (Commit 17ad6f1).
# Aufruf: cd backtest && python3 nacht/r818_konfluenz.py
import numpy as np, pandas as pd
exec(open("nacht/r804a_kontext_analyse.py").read().rsplit('if __name__ == "__main__":', 1)[0])

def rauschband_trend(D):
    """sigma[tag][mi] = Mittel der letzten 14 Tage von |C(mi)/O(09:30)-1| (ohne heute); trend[tag] = +1/-1 Vortagesschluss vs. SMA20 (ohne heute)."""
    MI, TAG, C, O = D["MI"], D["TAG"], D["C"], D["O"]; r = (MI >= 570) & (MI < 960)
    df = pd.DataFrame({"t": TAG[r].astype(np.int64), "mi": MI[r], "c": C[r], "o": O[r]})
    o930 = df[df.mi == 570].groupby("t").o.first(); df["m"] = (df.c / df.t.map(o930) - 1).abs()
    S = df.pivot_table(index="t", columns="mi", values="m").rolling(14, min_periods=10).mean().shift(1)
    dc = df.groupby("t").c.last(); s20 = dc.rolling(20).mean()
    tr = pd.Series(np.where(dc > s20, 1, np.where(dc < s20, -1, 0)), index=dc.index).shift(1).fillna(0)
    return S, tr

def masken(T, D):
    S, tr = rauschband_trend(D); c, _, _ = bedingungen(T); A = (T.bot == "A").to_numpy(); B = ~A; d = T.d.to_numpy()
    mi_band = np.where(A, T.mi.to_numpy() - 1, T.mi.to_numpy())                    # A: Kurs = Schluss 09:44 -> Band der Minute 09:44
    sig = np.array([S.at[t, m] if (t in S.index and m in S.columns) else np.nan for t, m in zip(T.tag.astype(np.int64), mi_band)])
    F1 = d * (T.kurs.to_numpy() / T.o930.to_numpy() - 1) > sig
    H1 = (d * (T.kurs - (T.o930 - T.gap)) / T.atr >= 0.25).to_numpy()
    F8 = ((T.gap.abs() >= 0.1 * T.atr) & (np.sign(T.gap) == d)).to_numpy(); F7 = T.tag.map(tr).fillna(0).to_numpy() == d
    F07 = np.asarray(c["F07"], bool)
    M = {"V1": A | (H1 & F07), "V2": A | F1, "V3": A | F8, "V4": A | F7, "V5": B | F1, "V6": B | F7, "V7": (A & F1) | (B & H1 & F07 & F1)}
    TEIL = {"V1": B, "V2": B, "V3": B, "V4": B, "V5": A, "V6": A, "V7": np.ones(len(T), bool)}
    return M, TEIL, np.isfinite(sig).mean()

PER = {"lernen": ("daten/nq_1m_db.parquet", True, (2010, 2018)), "pruefen": ("daten/mnq_1m_db.parquet", False, (2019, 2026))}
ERG = {}; YS = {}
p("r818 - Kern-Bot V2 + Staerke-Bestaetigungen | Vorab nacht/r818_vorab.json (Commit 17ad6f1)")
for per, (pfad_d, skal, (j0, j1)) in PER.items():
    D = lade(pfad_d); m_ = D["JAHR"] <= j1; D = vorbereiten({k: v[m_] for k, v in D.items()})
    jt = pd.Series(D["JAHR"], index=D["TAG"]).groupby(level=0).first()
    kal = np.array(sorted(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if j0 <= jt.get(t, 0) <= j1))
    T = kand(D, BASIS, skal); T = T[T.tag.isin(kal)].reset_index(drop=True); M, TEIL, abd = masken(T, D)
    yb, ob = tagesreihe(T, kal); kb = kennz(yb, ob); ERG.setdefault("BASIS", {})[per] = kb; YS[(per, "BASIS")] = yb
    p(f"\n=== {per.upper()} {j0}-{j1}: {len(kal)} Tage | Kandidaten {len(T)} (Rauschband vorhanden {abd:.0%}) | BASIS Sharpe {kb['sharpe']:.2f} | {kb['mon']:+,} $/M | "
      f"PF {kb['pf']} | Trades {kb['n']} | DD {kb['dd']:,} | Tag {kb['schlecht']:,}")
    for h in M:
        y, o = tagesreihe(T, kal, maske=M[h]); k = kennz(y, o); YS[(per, h)] = y; pb = boot_p(yb, y); pr = np.nan
        if per == "pruefen":
            el = np.flatnonzero(TEIL[h]); weg = int((~M[h]).sum()); hits = 0
            for _ in range(2000):
                mm = np.ones(len(T), bool); mm[RNG.choice(el, weg, replace=False)] = False; hits += sh(tagesreihe(T, kal, maske=mm)[0]) >= k["sharpe"]
            pr = (hits + 1) / 2001
        ERG.setdefault(h, {})[per] = dict(k, p_boot=pb, p_rand=pr)
        p(f"{h} Sharpe {k['sharpe']:5.2f} ({k['sharpe'] - kb['sharpe']:+.2f}) | {k['mon']:+6,} $/M | PF {k['pf']:.2f} | Trades {k['n']:5d} | DD {k['dd']:6,} | Tag {k['schlecht']:6,}"
          f" | gestrichen {int((~M[h]).sum())} | p_boot {pb:.3f}" + (f" p_zufall {pr:.4f}" if np.isfinite(pr) else ""))
bL, bP = ERG["BASIS"]["lernen"], ERG["BASIS"]["pruefen"]; rows = []
for h in [k for k in ERG if k != "BASIS"]:
    L_, P_ = ERG[h]["lernen"], ERG[h]["pruefen"]
    rows.append(dict(id=h, sh_L=L_["sharpe"], sh_P=P_["sharpe"], mon_P=P_["mon"], pf_P=P_["pf"], dd_P=P_["dd"], tag_P=P_["schlecht"], p=max(P_["p_boot"], P_["p_rand"]),
                     besser_L=L_["sharpe"] > bL["sharpe"], besser_P=P_["sharpe"] > bP["sharpe"], geld_ok=P_["mon"] >= 0.75 * bP["mon"]))
R = pd.DataFrame(rows); m = len(R); o = np.argsort(R.p.values); adj = np.empty(m); run = 1.0
for rank in range(m - 1, -1, -1):
    i = o[rank]; run = min(run, R.p.values[i] * m / (rank + 1)); adj[i] = run
R["p_bh"] = adj; R["bestanden"] = R.besser_L & R.besser_P & R.geld_ok & (R.p_bh <= 0.10)
R.to_csv("nacht/r818_ergebnisse.csv", index=False)
p(f"\n=== URTEIL (Basis Sharpe Lernen {bL['sharpe']:.2f} | Pruefen {bP['sharpe']:.2f}, {bP['mon']:+,} $/M, DD {bP['dd']:,})"); p(R.round(3).to_string(index=False))
gut = list(R.id[R.bestanden]); p("BESTANDEN:", gut if gut else "keine")
# Lucid 50K Flex Eval (wie r806) fuer Basis, V1-Referenz H1 und bestandene Varianten - Pruefzeitraum
rng = np.random.default_rng(818); N = 10000; BLK = 10
def lucid(y):
    st = rng.integers(0, len(y) - BLK, size=(N, 120 // BLK + 1)); P = y[(st[:, :, None] + np.arange(BLK)).reshape(N, -1)[:, :120]]
    E = np.minimum(P, 1150).cumsum(1); grenze = np.minimum(np.maximum.accumulate(np.maximum(E, 0), 1), 2000) - 2000
    ok = E >= 3000; tot = E <= grenze; t_ok = np.where(ok.any(1), ok.argmax(1), 999); t_tot = np.where(tot.any(1), tot.argmax(1), 999)
    b = (t_ok < t_tot) & (t_ok < 999); return b.mean(), np.median(t_ok[b]) + 1 if b.any() else np.nan
p("\nLucid 50K Flex Eval (3 MNQ, Pruefzeitraum 2019-26, Block-Bootstrap 10.000x):")
for h in ["BASIS"] + [k for k in ERG if k != "BASIS"]:
    a, t = lucid(YS[("pruefen", h)].to_numpy()); p(f"  {h:6s} bestanden {a:.0%} | Tage bis bestanden Median {t:.0f}" + ("  <- BESTANDEN" if h in gut else ""))
open("nacht/r818_log.txt", "w").write("\n".join(LOG) + "\n")
