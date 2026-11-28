# r707: Portfolio MNQ V2 + Gold GNF ALT+NEU + BTC US-Vormittag + Oel WTI Vorwochen-Ausbruch (Vorab nacht/r707_vorab.json).
# Beschreibend: Tagesergebnisse aller Bausteine 2021-01-01..2026-10-31, Kennzahlen je Baustein und gesamt.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
A_, B_ = "2021-01-01", "2026-10-31"
TAG0 = pd.Timestamp("2000-01-01")
RISIKO = 300.0     # $ je Trade fuer BTC und Oel (Kontrakte abgerundet, mindestens 1)


def mnq_v2():
    """wie r683: r667-Handel auf MNQ-Minuten, V2, eine Position, Tagessperre 600 $ bei 3 MNQ."""
    m67 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m67)
    Dmin = m67["lade"]("daten/mnq_1m_db.parquet")
    V2m, tj = m67["trades"](Dmin, dict(m67["F5"], aRange=True, aZiel=2.0), (2021, 2026), False)
    qty = 3; sperre = 600.0; rows = []
    for tag, G in V2m.sort_values(["tag", "j_ein"]).groupby("tag"):
        offen_bis = -1; geschl = []
        for r in G.itertuples():
            zu = sum(u for ja, u in geschl if ja <= r.j_ein)
            if zu <= -sperre or r.j_ein < offen_bis: continue
            u = r.pkt * 2 * qty; rows.append(dict(datum=TAG0 + pd.Timedelta(days=int(tag)), usd=u, risiko=r.R * 2 * qty)); geschl.append((r.j_aus, u)); offen_bis = r.j_aus
    return pd.DataFrame(rows)


def gold():
    """wie r683: GNF je Tag (q = Nacht/ATR20, mit = $/oz netto), ALT 1 MGC (q > 0,5) + NEU 1 MGC (q > 0,75)."""
    G = pd.read_parquet("nacht/r677_gnf_alle.parquet").drop_duplicates("tag")
    mgc = (G.q > 0.5).astype(int) + (G.q > 0.75).astype(int); G = G[mgc > 0]; mgc = mgc[mgc > 0]
    return pd.DataFrame(dict(datum=TAG0 + pd.to_timedelta(G.tag.astype(int), unit="D"), usd=G.mit.values * 10 * mgc.values, risiko=G.risiko.values * 10 * mgc.values))


def btc():
    """r674-Grundregel; netto in Anteilen vom Kurs -> MBT (0,1 BTC), Kontrakte aus 300 $ Risiko."""
    m = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r674_btc_verbessern.py").read().split('\nif __name__ == "__main__":')[0], m)
    M = m["markt"]("BTC"); T = M["T"]
    net, j, d = m["lauf"](M)
    # gleiche Auswahl wie lauf(): Index der Tage nachbauen
    a = T.a.values; atrv = T.ATRv.values; k1 = T["k39600"].values; kx = T["k57600"].values
    lang = (M["tsr"](39600) - M["tsr"](34200)) / 82800.0; r = m["signal"](M, 39600)
    ok = (k1 > a) & (kx > k1) & np.isfinite(atrv) & (T.wt.values < 5) & np.isfinite(r) & (np.abs(r) > 1.0 * atrv * np.sqrt(lang))
    i = np.flatnonzero(ok); assert len(i) == len(net)
    preis = M["MO"][k1[i]]; stop_mbt = 0.5 * atrv[i] * 0.1
    n = np.maximum(1, np.floor(RISIKO / stop_mbt))
    return pd.DataFrame(dict(datum=TAG0 + pd.to_timedelta(T.dabs.values[i], unit="D"), usd=net * preis * 0.1 * n, risiko=stop_mbt * n, n=n))


def oel():
    """r681 T3 Vorwochen-Ausbruch WTI, Stop 0,25 ATR20, Ziel 2R; MCL (100 bbl), Kontrakte aus 300 $ Risiko."""
    m81 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r681_maerkte.py").read().rsplit('if __name__ == "__main__":', 1)[0], m81)
    cfg = m81["MK"]["ROHOEL"]
    with contextlib.redirect_stdout(io.StringIO()): D = m81["lade"]("ROHOEL")
    MO_, MH_, ML_, MC_ = D["MO"], D["MH"], D["ML"], D["MC"]
    m75 = {"__name__": "modul"}; exec(open("nacht/r675_htf_niveaus.py").read().rsplit('if __name__ == "__main__":', 1)[0], m75)
    Dw = dict(MO=MO_, MH=MH_, ML=ML_, MC=MC_, TSR=D["TSR"], DAYR=D["DAYR"], d0=D["d0"], bar=60, kost=cfg["kost"], rel=True, tick=1e-4)
    Sw, lev = m75["sitzungen"](Dw, "ROHOEL"); up, dn, runH, runL = lev["W"]
    basis = ((Sw.wt < 5) & (Sw.jahr >= cfg["start"]) & np.isfinite(Sw.ATR) & (Sw.kX < Sw.b) & (Sw.kE > Sw.a) & (Sw.kX > Sw.kE)).to_numpy()
    tU, tD = up * 1e-4, dn * 1e-4; upok = basis & np.isfinite(up) & (runH < up + tU); dnok = basis & np.isfinite(dn) & (runL > dn - tD); sw = np.flatnonzero(upok | dnok)
    st, R = 0.25, 2.0
    s_, side, d, j0, p, gL, gS = m75["ereignisse"](MO_, MH_, ML_, MC_, D["TSR"], sw.astype(np.int64), Sw.a.values[sw].astype(np.int64), Sw.kE.values[sw].astype(np.int64),
                                                 Sw.kX.values[sw].astype(np.int64), Sw.b.values[sw].astype(np.int64), np.nan_to_num(up[sw]), np.nan_to_num(dn[sw]),
                                                 upok[sw], dnok[sw], np.nan_to_num(tU[sw]), np.nan_to_num(tD[sw]), Sw.ATR.values[sw] * st, True, R, 60)
    L, S = gL - cfg["kost"] * p, gS - cfg["kost"] * p; net = np.where(d > 0, L, S)
    stop_mcl = Sw.ATR.values[s_] * st * 100; n = np.maximum(1, np.floor(RISIKO / stop_mcl))
    pf = net[net > 0].sum() / -net[net < 0].sum()
    print(f"  Oel-Kontrolle: {len(net)} Trades ab {cfg['start']}, PF {pf:.3f} (r681: 315 / 1,110)", flush=True)
    return pd.DataFrame(dict(datum=Sw.datum.values[s_], usd=net * 100 * n, risiko=stop_mcl * n, n=n))


def kennz(Z, tage):
    Z = Z[(Z.datum >= A_) & (Z.datum <= B_)]
    t = pd.Series(0.0, index=tage); g = Z.groupby("datum").usd.sum(); t.loc[g.index.intersection(t.index)] += g[g.index.intersection(t.index)]
    mon = t.groupby(t.index.to_period("M")).sum(); eq = t.cumsum(); pos, neg = Z.usd[Z.usd > 0].sum(), -Z.usd[Z.usd < 0].sum()
    jahr = t.groupby(t.index.year).sum()
    return t, dict(Trades=len(Z), je_Monat=round(len(Z) / len(mon), 1), PF=round(pos / neg, 2) if neg > 0 else np.nan, Treffer=f"{100 * (Z.usd > 0).mean():.0f} %",
                   Risiko_Median=round(Z.risiko.median()), USD_Monat=round(mon.mean()), Median_Monat=round(mon.median()), Plus_Monate=f"{100 * (mon > 0).mean():.0f} %",
                   schlechtester_Monat=round(mon.min()), bester_Monat=round(mon.max()), MaxRueckgang=round((eq.cummax() - eq).max()),
                   Sharpe=round(t.mean() / t.std() * np.sqrt(252), 2) if t.std() > 0 else np.nan, **{f"J{y}": round(v) for y, v in jahr.items()})


if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40)
    tage = pd.bdate_range(A_, B_)
    BAU = {}
    BAU["MNQ V2 (3 MNQ)"] = mnq_v2(); print("MNQ fertig", len(BAU["MNQ V2 (3 MNQ)"]), flush=True)
    BAU["Gold ALT+NEU (1+1 MGC)"] = gold(); print("Gold fertig", flush=True)
    BAU["BTC US-Vormittag (MBT, 300 $)"] = btc(); print("BTC fertig", flush=True)
    BAU["Oel Vorwochen-Ausbruch (MCL, 300 $)"] = oel(); print("Oel fertig", flush=True)
    rows = []; TS = {}
    for nm, Z in BAU.items():
        TS[nm], k = kennz(Z, tage); rows.append(dict(Baustein=nm, **k))
    namen = list(BAU)
    for nm, teile in (("KERN: MNQ V2 + Gold", namen[:2]), ("KERN + BTC", namen[:3]), ("ALLES: MNQ V2 + Gold + BTC + Oel", namen)):
        Z = pd.concat([BAU[x] for x in teile]); _, k = kennz(Z, tage); rows.append(dict(Baustein=nm, **k))
    R = pd.DataFrame(rows); R.to_csv("nacht/r707_portfolio.csv", index=False)
    print(f"\nZeitraum {A_} bis {B_} ({len(tage)} Werktage, {len(pd.period_range(A_, B_, freq='M'))} Monate); Betraege netto nach Kosten, ohne Prop-Regeln")
    print(R.T.to_string(header=False))
    C = pd.DataFrame(TS); C.columns = ["MNQ", "Gold", "BTC", "Oel"]
    print("\nKorrelation der Tagesergebnisse:"); print(C.corr().round(2).to_string())
    print("\nKorrelation der Monatsergebnisse:"); print(C.groupby(C.index.to_period("M")).sum().corr().round(2).to_string())
    print("\nBTC-Kontrakte je Trade (Median/Max):", BAU["BTC US-Vormittag (MBT, 300 $)"].n.median(), BAU["BTC US-Vormittag (MBT, 300 $)"].n.max(),
          "| Oel MCL je Trade (Median/Max):", BAU["Oel Vorwochen-Ausbruch (MCL, 300 $)"].n.median(), BAU["Oel Vorwochen-Ausbruch (MCL, 300 $)"].n.max())
    # Gegenkontrolle MNQ gegen r703 (V2 Grenze 150, 2024-11-24..2026-11-23: 2.410 $/Monat)
    Z = BAU["MNQ V2 (3 MNQ)"]; z = Z[(Z.datum >= "2024-11-24") & (Z.datum <= "2026-11-23")]
    print(f"Kontrolle MNQ V2 2024-11-24..2026-11-23: {z.usd.sum() / ((pd.Timestamp('2026-11-23') - pd.Timestamp('2024-11-24')).days / 30.44):.0f} $/Monat (r703 Ticks-Minuten: 2.410)")
