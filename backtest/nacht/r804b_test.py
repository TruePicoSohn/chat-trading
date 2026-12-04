# r804b: EINMALIGER Test der vorab festgelegten Kontext-Hypothesen (nacht/r804_vorab.json, Commit 0f686ed) auf Lernen NQ 2010-18 und Pruefen MNQ 2019-26.
import numpy as np, pandas as pd
exec(open("nacht/r804a_kontext_analyse.py").read().rsplit('if __name__ == "__main__":', 1)[0])

def tag_long_stop(D, kal, skal):
    """Tages-Long 09:30-Eroeffnung, Not-Stop 1,5 %, raus 15:55-Eroeffnung; $ fuer 3 MNQ nach 1,74 Pkt Kosten (normiert). Fuer ALLE Tage in kal."""
    O, H, L, C, MI, TAG, JAHR = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "JAHR"))
    kurs = pd.Series(D["CROH"]).groupby(JAHR).median(); ks = set(int(x) for x in kal)
    u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]; res = {}
    for t, a, b in zip(u, st, en):
        if int(t) not in ks: continue
        ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 955)]; ex = ii[MI[ii] == 955]
        if len(r) == 0 or MI[r[0]] != 570: continue
        e = O[r[0]]; stop = e * 0.985; hit = r[L[r] <= stop]
        if len(hit): x = (stop - 0.25) if O[hit[0]] > stop else O[hit[0]]
        else: x = O[ex[0]] if len(ex) else C[r[-1]]
        f = kurs[JAHR[a]] / 20000.0 if skal else 1.0
        res[int(t)] = (x - e - 1.74 * f) / f * 2 * 3
    return pd.Series(res)

PER = {"pruefen": ("daten/mnq_1m_db.parquet", False, (2019, 2026)), "lernen": ("daten/nq_1m_db.parquet", True, (2010, 2018))}
ERG = {}; DATA = {}
p("r804b - Kontext-Hypothesen fuer den Kern-Bot V2 | Vorab nacht/r804_vorab.json (Commit 0f686ed)")
for per, (pfad_d, skal, (j0, j1)) in PER.items():
    D = lade(pfad_d); m_ = D["JAHR"] <= j1; D = vorbereiten({k: v[m_] for k, v in D.items()})
    jt = pd.Series(D["JAHR"], index=D["TAG"]).groupby(level=0).first()
    kal = np.array(sorted(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if j0 <= jt.get(t, 0) <= j1))
    T = kand(D, BASIS, skal); T = T[T.tag.isin(kal)].reset_index(drop=True); V = tageskontext(D)
    T["volrang"] = T.tag.map(V.volrang); T["n_uv"] = T.tag.map(V.n_ueberverk)
    abst = T.d * (T.kurs - (T.o930 - T.gap)) / T.atr
    M = {"H1": ((T.bot == "A") | (abst >= 0.25)).to_numpy(), "H2": ((T.bot == "B") | (T.gap.abs() / T.atr >= 0.1)).to_numpy(),
         "H3": ~(T.volrang < 1 / 3).to_numpy(), "H4": ~((T.d == -1) & (T.n_uv >= 4)).to_numpy()}
    TEIL = {"H1": (T.bot == "B").to_numpy(), "H2": (T.bot == "A").to_numpy(), "H3": np.ones(len(T), bool), "H4": (T.d == -1).to_numpy()}
    yb, ob = tagesreihe(T, kal); kb = kennz(yb, ob); ERG.setdefault("BASIS", {})[per] = kb
    p(f"\n=== {per.upper()} {j0}-{j1}: {len(kal)} Tage | Kandidaten {len(T)} | BASIS Sharpe {kb['sharpe']:.2f} | {kb['mon']:+,} $/M | PF {kb['pf']} | "
      f"Trades {kb['n']} | DD {kb['dd']:,} | schlechtester Tag {kb['schlecht']:,}")
    for h in ("H1", "H2", "H3", "H4"):
        y, o = tagesreihe(T, kal, maske=M[h]); k = kennz(y, o); pb = boot_p(yb, y); pr = np.nan
        if per == "pruefen":
            el = np.flatnonzero(TEIL[h]); weg = int((~M[h]).sum()); hits = 0
            for _ in range(500):
                mm = np.ones(len(T), bool); mm[RNG.choice(el, weg, replace=False)] = False
                hits += sh(tagesreihe(T, kal, maske=mm)[0]) >= k["sharpe"]
            pr = (hits + 1) / 501
        ERG.setdefault(h, {})[per] = dict(k, p_boot=pb, p_rand=pr, weg=int((~M[h]).sum()))
        p(f"{h} Sharpe {k['sharpe']:5.2f} ({k['sharpe']-kb['sharpe']:+.2f}) | {k['mon']:+6,} $/M | PF {k['pf']:.2f} | Trades {k['n']:5d} | DD {k['dd']:6,} | Tag {k['schlecht']:6,}"
          f" | gestrichen {int((~M[h]).sum())} | p_boot {pb:.3f}" + (f" p_zufall {pr:.3f}" if np.isfinite(pr) else ""))
    # H5: Tages-Long nach Tiefschlag
    alle = tag_long_stop(D, kal, skal); sig = set(int(t) for t in V.index[V.n_ueberverk >= 4])
    h5 = alle[alle.index.isin(sig)]; nn = len(h5)
    zuf = np.array([alle.sample(nn, random_state=int(RNG.integers(1e9))).mean() for _ in range(2000)])
    p5 = (1 + (zuf >= h5.mean()).sum()) / 2001
    yk, ok_ = tagesreihe(T, kal, maske=M["H4"]); yc = yk + h5.reindex(kal, fill_value=0.0).to_numpy(); kc = kennz(yc, np.r_[ok_[ok_ != 0], h5.to_numpy()])
    v = h5.to_numpy(); pf5 = v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
    ERG.setdefault("H5", {})[per] = dict(n=nn, schnitt=float(v.mean()), pf=round(pf5, 2), p_zufall=p5, sharpe=kc["sharpe"], mon=kc["mon"], dd=kc["dd"], schlecht=kc["schlecht"],
                                         pf_alle=round(alle[alle > 0].sum() / -alle[alle < 0].sum(), 2))
    p(f"H5 Tages-Long nach Tiefschlag: {nn} Trades ({nn / (len(kal) / 252):.1f}/Jahr), Schnitt {v.mean():+.1f} $ (3 MNQ), PF {pf5:.2f}, Treffer {np.mean(v > 0):.0%}, "
      f"schlechtester {v.min():+,.0f} $ | alle Tage PF {ERG['H5'][per]['pf_alle']} | p Zufallstage {p5:.3f}")
    p(f"   Kern mit H4 + H5: Sharpe {kc['sharpe']:.2f} ({kc['sharpe']-kb['sharpe']:+.2f}) | {kc['mon']:+,} $/M | DD {kc['dd']:,} | schlechtester Tag {kc['schlecht']:,}")
    DATA[per] = dict(T=T, kal=kal, M=M, h5=h5, yb=yb, jt=jt)
# ---- Urteil
bL, bP = ERG["BASIS"]["lernen"], ERG["BASIS"]["pruefen"]; rows = []
for h in ("H1", "H2", "H3", "H4"):
    L_, P_ = ERG[h]["lernen"], ERG[h]["pruefen"]
    rows.append(dict(id=h, sh_L=L_["sharpe"], sh_P=P_["sharpe"], mon_P=P_["mon"], pf_P=P_["pf"], dd_P=P_["dd"], tag_P=P_["schlecht"], p=max(P_["p_boot"], P_["p_rand"]),
                     besser_L=L_["sharpe"] > bL["sharpe"], besser_P=P_["sharpe"] > bP["sharpe"], geld_ok=P_["mon"] >= 0.75 * bP["mon"]))
L5, P5 = ERG["H5"]["lernen"], ERG["H5"]["pruefen"]
rows.append(dict(id="H5", sh_L=L5["sharpe"], sh_P=P5["sharpe"], mon_P=P5["mon"], pf_P=P5["pf"], dd_P=P5["dd"], tag_P=P5["schlecht"], p=P5["p_zufall"],
                 besser_L=L5["sharpe"] > bL["sharpe"], besser_P=P5["sharpe"] > bP["sharpe"], geld_ok=P5["schnitt"] > 0))
R = pd.DataFrame(rows); m = len(R); o = np.argsort(R.p.values); adj = np.empty(m); run = 1.0
for rank in range(m - 1, -1, -1):
    i = o[rank]; run = min(run, R.p.values[i] * m / (rank + 1)); adj[i] = run
R["p_bh"] = adj; R["bestanden"] = R.besser_L & R.besser_P & R.geld_ok & (R.p_bh <= 0.10)
R.to_csv("nacht/r804_ergebnisse.csv", index=False)
p(f"\n=== URTEIL (Basis Sharpe Lernen {bL['sharpe']:.2f} | Pruefen {bP['sharpe']:.2f}, {bP['mon']:+,} $/M, DD {bP['dd']:,})"); p(R.round(3).to_string(index=False))
gut = list(R.id[R.bestanden]); p("BESTANDEN:", gut if gut else "keine")
# ---- Kombination (beschreibend): alle Filter-Hypothesen, die bestanden haben (+ H5 falls bestanden)
f_gut = [h for h in gut if h != "H5"]
if f_gut or "H5" in gut:
    for per in ("lernen", "pruefen"):
        X = DATA[per]; mk = np.ones(len(X["T"]), bool)
        for h in f_gut: mk &= X["M"][h]
        if "H5" in gut: mk &= X["M"]["H4"]
        y, o_ = tagesreihe(X["T"], X["kal"], maske=mk)
        if "H5" in gut: y = y + X["h5"].reindex(X["kal"], fill_value=0.0).to_numpy()
        k = kennz(y, o_); p(f"\nKOMBINATION {'+'.join(gut)} {per}: Sharpe {k['sharpe']:.2f} | {k['mon']:+,} $/M | DD {k['dd']:,} | schlechtester Tag {k['schlecht']:,}")
        J = pd.Series(X["jt"].reindex(X["kal"]).to_numpy(), index=X["kal"])
        p("   je Jahr (Basis -> Kombination): " + " | ".join(f"{yy}: {X['yb'][J == yy].sum():+,.0f} -> {y[J == yy].sum():+,.0f}" for yy in sorted(J.unique())))
open("nacht/r804b_log.txt", "w").write("\n".join(LOG) + "\n")
