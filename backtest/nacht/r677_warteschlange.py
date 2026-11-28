# r677 A: Vorab nacht/r677_vorab.json (Commit f79fed7). Eval-Warteschlange wie im Reel (10 Evals, 5 Funded, Rundlauf je Signal) mit V2 3 MNQ + GNF 1 MGC
# auf LucidFlex 50K, gegen ein einzelnes Konto (r639-Regeln); Kontrolle mit Zufallsrichtung. Speichert ausserdem GNF-Trades aller Schwellen fuer r677b (B1).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from collections import Counter
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read())
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("pf_ = lambda"):s50.rindex('if __name__ == "__main__":')])
TAG0 = pd.Timestamp("2000-01-01")
K50 = dict(start=50000, ziel=3000, mll=2000, lock=2100, tag_min=150, cap=2000, preis=175)
MNQ_QTY, MGC_QTY, KOST_MNQ, KOST_MGC = 3, 1, 1.74, 0.42


def signale_v2(T, qty, kal):
    """wie r639 f5_tage (eine Position, Tagessperre 600 $ x qty/3), aber geordnete Einzel-Signale (usd, risiko, kosten_usd) je Tag."""
    sperre = 600.0 * qty / 3.0; tage = {}
    for tag, G in T.sort_values(["tag", "j_ein"]).groupby("tag"):
        offen_bis = -1; geschl = []; L = []
        for r in G.itertuples():
            zu = sum(u for ja, u in geschl if ja <= r.j_ein)
            if zu <= -sperre or r.j_ein < offen_bis: continue
            u = r.pkt * 2 * qty; L.append((u, r.R * 2 * qty, KOST_MNQ * 2 * qty)); geschl.append((r.j_aus, u)); offen_bis = r.j_aus
        tage[int(tag)] = L
    return [tage.get(int(t), []) for t in kal]


def neu(ph="eval"):
    return dict(ph=ph, bal=0.0, peak=0.0, mll=-K50["mll"], lock=False, maxtag=0.0, zt=0, zstart=0.0, tp=0.0, heute=False, tot=False)


def tagesende(a, K):
    """EOD wie r639 lauf. Rueckgabe: 'bestanden' / Auszahlungsbetrag / None."""
    a["peak"] = max(a["peak"], a["bal"])
    if not a["lock"]:
        a["mll"] = max(a["mll"], a["peak"] - K["mll"])
        if a["peak"] >= K["lock"]: a["mll"] = 100.0; a["lock"] = True
    if a["ph"] == "eval":
        a["maxtag"] = max(a["maxtag"], a["tp"])
        if a["bal"] >= K["ziel"] and a["maxtag"] <= 0.4 * a["bal"]: return "bestanden"
    else:
        if a["tp"] >= K["tag_min"]: a["zt"] += 1
        if a["zt"] >= 5 and a["bal"] - a["zstart"] > 0 and 0.5 * a["bal"] >= 500.0:
            b = min(0.5 * a["bal"], K["cap"]); a["bal"] -= b; a["mll"] = 100.0; a["lock"] = True; a["zt"] = 0; a["zstart"] = a["bal"]; return b
    return None


def handle(a, u, rk, pess):
    if not a["heute"]: a["heute"] = True; a["tp"] = 0.0
    if pess and a["bal"] - rk < a["mll"]: return True
    a["bal"] += u; a["tp"] += u; return a["bal"] < a["mll"]


def warteschlange(tage, monate, K, preis, pess, n_eval=10, n_fund=5):
    evals = [neu() for _ in range(n_eval)]; funded = []; parked = []; ie = jf = 0
    st = Counter(kauf=n_eval); kasse = -n_eval * preis; kmin = kasse; mon = Counter()
    for n_, sigs in enumerate(tage):
        heute = []
        for u, rk in sigs:
            for pool in ("e", "f"):
                lst = evals if pool == "e" else funded
                if not lst: continue
                if pool == "e": a = lst[ie % len(lst)]; ie += 1
                else: a = lst[jf % len(lst)]; jf += 1
                if not a["heute"]: heute.append(a)
                if handle(a, u, rk, pess):
                    a["tot"] = True; lst.remove(a)
                    if pool == "e": st["platzt_eval"] += 1; evals.append(neu()); kasse -= preis; st["kauf"] += 1
                    else:
                        st["platzt_funded"] += 1
                        if parked: funded.append(parked.pop(0))
        for a in heute:
            a["heute"] = False
            if a["tot"]: continue
            r = tagesende(a, K)
            if r == "bestanden":
                st["bestanden"] += 1; evals.remove(a); evals.append(neu()); kasse -= preis; st["kauf"] += 1
                (funded if len(funded) < n_fund else parked).append(neu("funded"))
            elif r is not None:
                st["ausz"] += 1; st["ausz_usd"] += 0.9 * r; kasse += 0.9 * r; mon[monate[n_]] += 1
        kmin = min(kmin, kasse)
    return dict(Netto=round(kasse), Evals_gekauft=st["kauf"], Evalkosten=st["kauf"] * preis, Auszahlungen=st["ausz"], Ausgezahlt=round(st["ausz_usd"]),
                Eval_bestanden=st["bestanden"], geplatzt_Eval=st["platzt_eval"], geplatzt_Funded=st["platzt_funded"], Startgeld=round(-kmin),
                Monate_mit_Auszahlung=f"{len(mon)}/{len(set(monate))}")


def einzelkonto(tage, monate, K, preis, pess):
    """wie r639 lauf (ein Konto, Funded bleibt Funded, nur nach Bruch neue Eval), mit Kassenverlauf."""
    a = neu(); st = Counter(kauf=1); kasse = -preis; kmin = kasse; mon = Counter()
    for n_, sigs in enumerate(tage):
        if sigs: a["heute"] = False
        bruch = False
        for u, rk in sigs:
            if handle(a, u, rk, pess): bruch = True; break
        if bruch:
            st["platzt_eval" if a["ph"] == "eval" else "platzt_funded"] += 1; a = neu(); st["kauf"] += 1; kasse -= preis; kmin = min(kmin, kasse); continue
        if not sigs: continue
        r = tagesende(a, K); a["heute"] = False
        if r == "bestanden": st["bestanden"] += 1; a = neu("funded")
        elif r is not None: st["ausz"] += 1; st["ausz_usd"] += 0.9 * r; kasse += 0.9 * r; mon[monate[n_]] += 1
        kmin = min(kmin, kasse)
    return dict(Netto=round(kasse), Evals_gekauft=st["kauf"], Evalkosten=st["kauf"] * preis, Auszahlungen=st["ausz"], Ausgezahlt=round(st["ausz_usd"]),
                Eval_bestanden=st["bestanden"], geplatzt_Eval=st["platzt_eval"], geplatzt_Funded=st["platzt_funded"], Startgeld=round(-kmin),
                Monate_mit_Auszahlung=f"{len(mon)}/{len(set(monate))}")


if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30)
    # ---------- GNF aller Schwellen (fuer B1) und GNF 0,75 fuer A
    zeiten = [72000, 30000, 59100, 60900]
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, zeiten); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    atrv = T.ATRv.values; a_ = T.a.values; k0, k1, kx = T.k72000.values, T.k30000.values, T.k59100.values
    r = np.where((k0 > a_) & (k1 > k0), MC[np.maximum(k1 - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
    ok = (k1 > a_) & (kx > k1) & np.isfinite(atrv) & np.isfinite(r) & (r != 0); i = np.flatnonzero(ok); d = np.sign(r[i]).astype(np.int64)
    sa = np.nan_to_num(atrv[i]) * 0.5
    Lg = handel(k1[i].astype(np.int64), kx[i].astype(np.int64), d, sa, MO, MH, ML) - KOST_MGC
    Sg = handel(k1[i].astype(np.int64), kx[i].astype(np.int64), -d, sa, MO, MH, ML) - KOST_MGC
    G = pd.DataFrame(dict(tag=T.d.values[i] + d0, jahr=JAHR_TAG[T.d.values[i]], q=np.abs(r[i]) / atrv[i], mit=Lg, gegen=Sg, risiko=sa + KOST_MGC))
    G.to_parquet("nacht/r677_gnf_alle.parquet", index=False); print(f"GNF-Tage gespeichert: {len(G)}", flush=True)
    gnf = G[G.q > 0.75].set_index("tag")
    # ---------- V2-Signale: Z1 Tick-Zeit (r666), Z2 MNQ-Minuten 2021-26 (r667)
    m6 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r666_f5_neue_erkenntnisse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m6)
    KAL1 = m6["KAL"]; V2t = m6["kandidaten2"](m6["P5"], a_rangestop=2.0)
    m67 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m67)
    Dmin = m67["lade"]("daten/mnq_1m_db.parquet"); V2m, tag_jahr = m67["trades"](Dmin, dict(m67["F5"], aRange=True, aZiel=2.0), (2021, 2026), False)
    KAL2 = np.array(sorted(set(int(t) for t in np.unique(Dmin["TAG"][Dmin["MI"] == 600]) if 2021 <= tag_jahr.get(t, 0) <= 2026)))
    m39 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r639_f5_kontogroesse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m39)
    rows = []; rng = np.random.default_rng(677)
    for zn, kal, V2 in (("Z1 Tick-Zeit 2024-11..2026-11", KAL1, V2t), ("Z2 MNQ-Minuten 2021-01..2026-11", KAL2, V2m)):
        sv = signale_v2(V2, MNQ_QTY, kal); monate = [str((TAG0 + pd.Timedelta(days=int(t))).to_period("M")) for t in kal]
        tage3 = []
        for n_, t in enumerate(kal):
            L = []
            if int(t) in gnf.index: g_ = gnf.loc[int(t)]; L.append((float(g_.mit) * 10 * MGC_QTY, float(g_.risiko) * 10 * MGC_QTY, KOST_MGC * 2 * 10 * MGC_QTY))
            tage3.append(L + sv[n_])
        tage = [[(u, rk) for u, rk, _ in L] for L in tage3]
        n_sig = sum(len(L) for L in tage); tage_mit = sum(1 for L in tage if L)
        print(f"\n{zn}: {len(kal)} Handelstage, {n_sig} Signale, Tage mit Signal {tage_mit} ({100 * tage_mit / len(kal):.0f} %)", flush=True)
        # Selbsttest Einzelkonto gegen r639 lauf
        for pess in (True, False):
            ref = m39["lauf"](tage, K50, pess); me = einzelkonto(tage, monate, K50, 175, pess)
            assert ref["ausz"] == me["Auszahlungen"] and ref["platzt"] == me["geplatzt_Eval"] + me["geplatzt_Funded"] and abs(ref["ausz_usd"] - me["Ausgezahlt"]) < 1, (ref, me)
        print("  Selbsttest Einzelkonto = r639 lauf: ok", flush=True)
        for pess in (True, False):
            pn = "voller Stop" if pess else "Trade-Ende"
            for art, fn in (("Einzelkonto", einzelkonto), ("Warteschlange 10/5", warteschlange)):
                res = fn(tage, monate, K50, 130, pess)
                zuf = []
                for _ in range(50):
                    fl = [[(u, rk) if rng.random() < 0.5 else (-u - 2 * c, rk) for u, rk, c in L] for L in tage3]
                    zuf.append(fn(fl, monate, K50, 130, pess)["Netto"])
                zuf = np.array(zuf)
                rows.append(dict(Zeitraum=zn[:2], Pruefung=pn, Art=art, **res, Netto_bei_175=res["Netto"] - 45 * res["Evals_gekauft"],
                                 Zufall_Netto_Median=int(np.median(zuf)), Zufall_Netto_95=int(np.quantile(zuf, 0.95)), Zufall_im_Plus=f"{int((zuf > 0).sum())}/50"))
    R = pd.DataFrame(rows); R.to_csv("nacht/r677_warteschlange.csv", index=False)
    print("\n" + R.to_string(index=False))
