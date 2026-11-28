# r678: Vorab nacht/r678_vorab.json (Commit 86bef57). Teilziele fuer alle Bots: P0 wie bisher, P1 3/7 am halben Zielweg (ohne Ziel: 1R), P2 wie P1 + Einstand
# nach TP1, P3 Haelfte am TP1 + Einstand. V2 im Original-Motor (ausstieg im Speicher umhuellt), GNF/W-A Gold/BTC/ETH mit eigenem Teilziel-Motor. Dazu LucidFlex.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read())
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("pf_ = lambda"):s50.rindex('if __name__ == "__main__":')])
TAG0 = pd.Timestamp("2000-01-01"); F = 3.0 / 7.0
VAR = ("P0", "P1", "P2", "P3")


def mische(base, l1, l2be, f=F):
    return {"P0": base, "P1": f * l1 + (1 - f) * base, "P2": f * l1 + (1 - f) * l2be, "P3": 0.5 * l1 + 0.5 * l2be}


@numba.njit
def teil(e, x, d, sd, MO, MH, ML, tpR):
    """Einstieg MO[e], Stop sd, Ausstieg MO[x]; Rueckgabe je Trade: ohne Teilziel, Teil 1 (Ziel tpR x sd), Rest mit Einstand nach TP1. Brutto in Kurseinheiten."""
    out = np.empty((len(e), 3))
    for i in range(len(e)):
        ein = MO[e[i]]; dd = d[i]; st = ein - dd * sd[i]; t1 = ein + dd * tpR * sd[i]
        for v in range(3):
            aus = MO[x[i]]; s_ = st; be_ab = -1
            for r in range(e[i], x[i]):
                if be_ab >= 0 and r >= be_ab: s_ = ein
                if dd > 0:
                    if ML[r] <= s_:
                        aus = s_ if r == e[i] else min(s_, MO[r]); break
                    if v == 1 and MH[r] >= t1:
                        aus = t1 if r == e[i] else max(t1, MO[r]); break
                    if v == 2 and be_ab < 0 and MH[r] >= t1: be_ab = r + 1
                else:
                    if MH[r] >= s_:
                        aus = s_ if r == e[i] else max(s_, MO[r]); break
                    if v == 1 and ML[r] <= t1:
                        aus = t1 if r == e[i] else min(t1, MO[r]); break
                    if v == 2 and be_ab < 0 and ML[r] <= t1: be_ab = r + 1
            out[i, v] = dd * (aus - ein)
    return out


@numba.njit
def wa_be(j0, p, d, sd, x, MO, MH, ML):
    """W-A-Rest mit Ziel 2R und Einstand, sobald 1R erreicht (Stop-Einstieg mitten in Kerze j0: dort nur Stop pruefen, wie r675)."""
    out = np.empty(len(j0))
    for i in range(len(j0)):
        dd = d[i]; st = p[i] - dd * sd[i]; tg = p[i] + dd * 2.0 * sd[i]; t1 = p[i] + dd * sd[i]; be_ab = -1; res = dd * (MO[x[i]] - p[i])
        for r in range(j0[i], x[i]):
            if be_ab >= 0 and r >= be_ab: st = p[i]
            if dd > 0:
                if ML[r] <= st:
                    res = (st if r == j0[i] else min(st, MO[r])) - p[i]; break
                if r > j0[i] and MH[r] >= tg:
                    res = max(tg, MO[r]) - p[i]; break
                if r > j0[i] and be_ab < 0 and MH[r] >= t1: be_ab = r + 1
            else:
                if MH[r] >= st:
                    res = p[i] - (st if r == j0[i] else max(st, MO[r])); break
                if r > j0[i] and ML[r] <= tg:
                    res = p[i] - min(tg, MO[r]); break
                if r > j0[i] and be_ab < 0 and ML[r] <= t1: be_ab = r + 1
        out[i] = res
    return out


def kennz(net, tag, kal, haelfte):
    y = pd.Series(net).groupby(np.asarray(tag)).sum().reindex(kal, fill_value=0.0); sh = lambda z: z.mean() / z.std() * np.sqrt(252) if z.std() > 0 else np.nan
    return dict(Trades=len(net), PF=round(pf_(net), 3), Summe=round(net.sum(), 2), Treffer=f"{100 * (net > 0).mean():.0f} %", Sharpe=round(sh(y), 2),
                Sharpe_H1=round(sh(y[kal < haelfte]), 2), Sharpe_H2=round(sh(y[kal >= haelfte]), 2), Rueckgang=round(float((y.cumsum() - y.cumsum().cummax()).min()), 2))


def huelle(ns):
    orig = ns["ausstieg"]; store = {}
    def w(j_ein, e, d, sl, tp, j_ende, pfad_ein=None, be_R=None):
        p, kx = orig(j_ein, e, d, sl, tp, j_ende, pfad_ein=pfad_ein, be_R=be_R)
        dist = abs(tp - e) * 0.5 if not np.isnan(tp) else abs(e - sl); tp1 = e + d * dist
        l1, _ = orig(j_ein, e, d, sl, tp1, j_ende, pfad_ein=pfad_ein, be_R=be_R); l2, _ = orig(j_ein, e, d, sl, tp, j_ende, pfad_ein=pfad_ein, be_R=dist)
        store[(int(j_ein), int(d))] = (p, l1, l2); return p, kx
    ns["ausstieg"] = w; return store


def v2_varianten(T, store, f):
    S = np.array([store[(int(j), int(d))] for j, d in zip(T.j_ein, T.d)]); out = {}
    for v, val in mische(S[:, 0], S[:, 1], S[:, 2], f).items(): X = T.copy(); X["pkt"] = T.pkt.values + (val - S[:, 0]); out[v] = X
    return out


def v2_tage(T, qty, kal):
    """wie r639 f5_tage (eine Position, Tagessperre; Annahme nach P0-Ergebnissen); Rueckgabe je Tag Liste (usd, risiko) und Trade-Indizes."""
    sperre = 600.0 * qty / 3.0; tage = {}; idx = []
    for tag, G in T.sort_values(["tag", "j_ein"]).groupby("tag"):
        offen_bis = -1; geschl = []; L = []
        for r in G.itertuples():
            zu = sum(u for ja, u in geschl if ja <= r.j_ein)
            if zu <= -sperre or r.j_ein < offen_bis: continue
            L.append(r.Index); geschl.append((r.j_aus, r.pkt * 2 * qty)); offen_bis = r.j_aus
        tage[int(tag)] = L; idx += L
    return tage, idx


if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30); rows = []
    # ---------------- GNF Gold (k 0,75)
    zeiten = [72000, 30000, 59100, 60900]
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, zeiten); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    atrv = T.ATRv.values; a_ = T.a.values; k0, k1, kx = T.k72000.values, T.k30000.values, T.k59100.values
    r = np.where((k0 > a_) & (k1 > k0), MC[np.maximum(k1 - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
    ok = (k1 > a_) & (kx > k1) & np.isfinite(atrv) & np.isfinite(r) & (np.abs(r) > 0.75 * atrv); i = np.flatnonzero(ok)
    R_ = teil(k1[i].astype(np.int64), kx[i].astype(np.int64), np.sign(r[i]).astype(np.int64), atrv[i] * 0.5, MO, MH, ML, 1.0) - 0.42
    gtag = T.d.values[i] + d0; kal_g = np.sort(T.d.values[np.isfinite(atrv)] + d0); hg = (pd.Timestamp("2018-01-01") - TAG0).days
    GNF = {}
    for v, net in mische(R_[:, 0], R_[:, 1], R_[:, 2]).items(): rows.append(dict(Bot="GNF Gold ($/oz)", Var=v, **kennz(net, gtag, kal_g, hg)))
    for v, net in mische(R_[:, 0], R_[:, 1], R_[:, 2], 0.5).items(): GNF[v] = pd.Series(net, index=gtag)          # 2 MGC: 1 am TP1, 1 laeuft
    GNF1 = pd.Series(R_[:, 0], index=gtag)                                                                          # 1 MGC: unteilbar
    print("GNF fertig", flush=True)
    # ---------------- W-A Gold (0,5 ATR / 2R)
    m75 = {"__name__": "modul"}; exec(open("nacht/r675_htf_niveaus.py").read().rsplit('if __name__ == "__main__":', 1)[0], m75)
    Dg = dict(MO=MO, MH=MH, ML=ML, MC=MC, TSR=TSR, DAYR=DAYR, d0=int(d0), bar=5, kost=0.42, rel=False, tick=0.10)
    S, lev = m75["sitzungen"](Dg, "GOLD"); up, dn, runH, runL = lev["W"]
    basis = ((S.wt < 5) & (S.jahr >= 2009) & np.isfinite(S.ATR) & (S.kX < S.b) & (S.kE > S.a) & (S.kX > S.kE)).to_numpy(); tU = np.full(len(S), 0.10)
    upok = basis & np.isfinite(up) & (runH < up + tU); dnok = basis & np.isfinite(dn) & (runL > dn - tU); sel = np.flatnonzero(upok | dnok)
    s_, side, dW, j0, pW, gL, gS = m75["ereignisse"](MO, MH, ML, MC, TSR, sel.astype(np.int64), S.a.values[sel].astype(np.int64), S.kE.values[sel].astype(np.int64),
                                                   S.kX.values[sel].astype(np.int64), S.b.values[sel].astype(np.int64), np.nan_to_num(up[sel]), np.nan_to_num(dn[sel]),
                                                   upok[sel], dnok[sel], tU[sel], tU[sel], S.ATR.values[sel] * 0.5, True, 2.0, 5)
    sdW = S.ATR.values[s_] * 0.5; xW = S.kX.values[s_].astype(np.int64)
    base = np.where(dW > 0, gL, gS)
    l1 = np.array([m75["handel"](int(j0[q]), float(pW[q]), int(dW[q]), float(sdW[q]), 1.0, int(xW[q]), True, MO, MH, ML) for q in range(len(j0))])
    l2 = wa_be(j0.astype(np.int64), pW.astype(np.float64), dW.astype(np.int64), sdW.astype(np.float64), xW, MO, MH, ML)
    wtag = ((pd.to_datetime(S.datum.values[s_]) - TAG0) // pd.Timedelta("1D")).to_numpy()
    for v, net in mische(base - 0.42, l1 - 0.42, l2 - 0.42).items(): rows.append(dict(Bot="W-A Gold ($/oz)", Var=v, **kennz(net, wtag, kal_g, hg)))
    print("W-A Gold fertig", flush=True)
    # ---------------- V2 MNQ: Tick-Zeit (r666) und Minuten 2021-26 (r667)
    m6 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r666_f5_neue_erkenntnisse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m6)
    st6 = huelle(m6); V2t = m6["kandidaten2"](m6["P5"], a_rangestop=2.0).reset_index(drop=True); KAL1 = m6["KAL"]
    m67 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m67)
    st67 = huelle(m67["g"]); Dmin = m67["lade"]("daten/mnq_1m_db.parquet")
    V2m, tag_jahr = m67["trades"](Dmin, dict(m67["F5"], aRange=True, aZiel=2.0), (2021, 2026), False); V2m = V2m.reset_index(drop=True)
    KAL2 = np.array(sorted(set(int(t) for t in np.unique(Dmin["TAG"][Dmin["MI"] == 600]) if 2021 <= tag_jahr.get(t, 0) <= 2026)))
    print(f"V2-Trades: Tick {len(V2t)} (Teilziel-Treffer {sum((int(j), int(d)) in st6 for j, d in zip(V2t.j_ein, V2t.d))}), Minuten {len(V2m)} "
          f"(Treffer {sum((int(j), int(d)) in st67 for j, d in zip(V2m.j_ein, V2m.d))})", flush=True)
    m39 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r639_f5_kontogroesse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m39)
    GR, lauf = m39["GROESSEN"], m39["lauf"]; L_rows = []
    for zn, V2, store, kal, hz in (("Tick 2024-26", V2t, st6, KAL1, (pd.Timestamp("2025-11-23") - TAG0).days), ("Min 2021-26", V2m, st67, KAL2, (pd.Timestamp("2024-01-01") - TAG0).days)):
        tage0, idx = v2_tage(V2, 3, kal); VV = v2_varianten(V2, store, F)
        for v in VV: X = VV[v].loc[idx]; rows.append(dict(Bot=f"V2 MNQ {zn} (Pkt/Kontrakt)", Var=v, **kennz(X.pkt.values, X.tag.values, kal, hz)))
        # LucidFlex
        for gr, mnq, mgc, f_v2 in (("150K", 7, 2, F), ("50K", 3, 1, 1.0 / 3.0)):
            VVg = v2_varianten(V2, store, f_v2); tageG, idxG = v2_tage(V2, mnq, kal)
            for v in ("P0", "P1", "P2"):
                X = VVg[v]; gser = GNF[v] if mgc == 2 else GNF1; risk_g = 0.5 * 10 * mgc
                tg = []
                for t in kal:
                    L = []
                    if int(t) in gser.index:
                        g_ = float(np.atleast_1d(gser.loc[int(t)])[0]); L.append((g_ * 10 * mgc, abs(R_[:, 0]).max() * 0 + 10 * mgc * float(np.nan_to_num(atrv[i][gtag == int(t)][0]) * 0.5 + 0.42)))
                    L += [(X.pkt[q] * 2 * mnq, X.R[q] * 2 * mnq) for q in tageG.get(int(t), [])]
                    tg.append(L)
                for pess in (True, False):
                    stt = lauf(tg, GR[gr], pess)
                    L_rows.append(dict(Zeitraum=zn, Konto=gr, Var=v, Pruefung="voller Stop" if pess else "Trade-Ende", Netto=round(stt["netto"]), Auszahlungen=stt["ausz"],
                                       Ausgezahlt=round(stt["ausz_usd"]), Evals=stt["evals"], geplatzt=stt["platzt"]))
    print("V2 + Lucid fertig", flush=True)
    # ---------------- BTC / ETH Grundregel
    m74 = {"__name__": "modul"}; exec(open("nacht/r674_btc_verbessern.py").read().rsplit('if __name__ == "__main__":', 1)[0], m74)
    for s in ("BTC", "ETH"):
        M = m74["markt"](s); Tt = M["T"]; a2 = Tt.a.values; atr2 = Tt.ATRv.values; kE, kX = Tt.k39600.values, Tt.k57600.values; rr = m74["signal"](M, 39600)
        lang = (M["tsr"](39600) - M["tsr"](34200)) / 82800.0
        okb = (kE > a2) & (kX > kE) & np.isfinite(atr2) & (Tt.wt.values < 5) & np.isfinite(rr) & (np.abs(rr) > atr2 * np.sqrt(lang)); ib = np.flatnonzero(okb)
        RB = teil(kE[ib].astype(np.int64), kX[ib].astype(np.int64), np.sign(rr[ib]).astype(np.int64), atr2[ib] * 0.5, M["MO"], M["MH"], M["ML"], 1.0) / M["MO"][kE[ib]][:, None] - 0.0008
        kal_b = np.sort(Tt.dabs.values[Tt.wt.values < 5]); hb = (pd.Timestamp("2022-07-01") - TAG0).days
        for v, net in mische(RB[:, 0], RB[:, 1], RB[:, 2]).items(): rows.append(dict(Bot=f"{s}-Regel (Anteil)", Var=v, **kennz(net, Tt.dabs.values[ib], kal_b, hb)))
        del M
    R = pd.DataFrame(rows); R.to_csv("nacht/r678_teilziele.csv", index=False); LR = pd.DataFrame(L_rows); LR.to_csv("nacht/r678_lucid.csv", index=False)
    print("\nKENNZAHLEN je Bot und Variante:"); print(R.to_string(index=False))
    print("\nURTEIL je Bot (besser = Sharpe in beiden Haelften hoeher als P0):")
    for b, g in R.groupby("Bot", sort=False):
        p0 = g[g.Var == "P0"].iloc[0]
        print(f"  {b}: " + " | ".join(f"{z.Var} {'BESSER' if (z.Sharpe_H1 > p0.Sharpe_H1 and z.Sharpe_H2 > p0.Sharpe_H2) else 'nein'}" for z in g[g.Var != 'P0'].itertuples()))
    print("\nLUCIDFLEX Einzelkonto:"); print(LR.to_string(index=False))
