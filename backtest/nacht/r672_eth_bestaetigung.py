# r672: Vorab nacht/r672_vorab.json (Commit d696f90). ETH-Bestaetigung der BTC-Haeufung aus r671 (US-Vormittag -> Nachmittag mitgehen).
# Gleicher Code wie r671 (Modul-Teil per exec, nur der Datenpfad ETH statt BTC). Keine Nachjustierung.
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r671_btc_zeitstruktur.py").read().rsplit('if __name__ == "__main__":', 1)[0]
alt = "BTCUSDT_1m_klines/BTCUSDT-1m-"; assert src.count(alt) == 1; src = src.replace(alt, "ETHUSDT_1m_klines/ETHUSDT-1m-")
exec(src)
SIG = {"08:30-11:00": 30600, "09:30-11:00": 34200}; AUSG = {"11:00-13:30": 48600, "11:00-16:00": 57600, "11:00-17:00": 61200}

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
    zeiten = sorted({s for s in TB if s is not None and s != 61200}, key=lambda s: (s - 64800) % 86400) + [61200]
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, zeiten); T["jahr"] = JAHR_TAG[T.d.values]; T["wt"] = WT_TAG[T.d.values]
    T = T[T.jahr >= 2018].reset_index(drop=True)
    print(f"ETH 1-Min: {len(t):,} Kerzen {pd.to_datetime(t[0], unit='s').date()} .. {pd.to_datetime(t[-1], unit='s').date()}; Werktags-Sitzungen {(T.wt < 5).sum()}", flush=True)
    a = T.a.values; atrv = T.ATRv.values; jahr = T.jahr.values; werk = T.wt.values < 5; nT = len(T); rng = np.random.default_rng(672)
    k11 = T.k39600.values
    def ls(x_s, st):
        e = k11.astype(np.int64); x = T[f"k{x_s}"].values.astype(np.int64); ok = (e > a) & (x > e) & np.isfinite(atrv) & werk; i = np.flatnonzero(ok)
        sa = np.nan_to_num(atrv) * st; L = np.full(nT, np.nan); S = np.full(nT, np.nan)
        L[i] = handel(e[i], x[i], np.ones(len(i), np.int64), sa[i], MO, MH, ML) / MO[e[i]] - KOST
        S[i] = handel(e[i], x[i], -np.ones(len(i), np.int64), sa[i], MO, MH, ML) / MO[e[i]] - KOST
        return L, S, ok
    BTC = pd.read_csv("nacht/r671_btc_B.csv")
    z = []
    for sn, s0 in SIG.items():
        lang = (tsr(39600) - tsr(s0)) / 82800.0; k0 = T[f"k{s0}"].values
        r = np.where((k0 > a) & (k11 > k0), MC[np.maximum(k11 - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
        for xn, xs in AUSG.items():
            for st in (0.0, 0.5):
                L, S, ok = ls(xs, st)
                for k in (1.0, 1.5):
                    sel = ok & np.isfinite(r) & (np.abs(r) > k * atrv * np.sqrt(lang))
                    for rich, sg in (("mit", 1), ("gegen", -1)):
                        net = np.where(sg * r[sel] > 0, L[sel], S[sel]); bl = blk(jahr[sel], net); lg = (sg * r[sel]) > 0
                        b = BTC[(BTC.Signal == sn) & (BTC.Handel == xn) & (BTC.Richtung == rich) & (BTC.k == k) & (BTC.Stop == st)]
                        z.append(dict(Signal=sn, Handel=xn, Richtung=rich, k=k, Stop=st, N=len(net), PF=round(pf_(net), 3), Bl_pos=sum(x > 0 for x in bl),
                                      Bl_pct=[round(100 * x, 1) for x in bl], Long_PF=round(pf_(net[lg]), 2), Short_PF=round(pf_(net[~lg]), 2),
                                      Jahre_plus=f"{int((pd.Series(net).groupby(jahr[sel]).sum() > 0).sum())}/{len(np.unique(jahr[sel]))}",
                                      Bp_je_Trade=round(10000 * net.mean(), 1), ok=bool(pf_(net) >= 1.15 and sum(x > 0 for x in bl) >= 4),
                                      BTC_PF=float(b.PF.iloc[0]) if len(b) else np.nan, BTC_Bl=int(b.Bl_pos.iloc[0]) if len(b) else -1))
    E = pd.DataFrame(z); E.to_csv("nacht/r672_eth.csv", index=False)
    M = E[E.Richtung == "mit"]; G = E[E.Richtung == "gegen"]
    print("\nTeilfamilie 'mit' (24 Varianten) - ETH neben BTC:"); print(M.drop(columns=["Richtung"]).to_string(index=False))
    haupt = M[(M.Signal == "08:30-11:00") & (M.Handel == "11:00-16:00") & (M.k == 1.5) & (M.Stop == 0.0)].iloc[0]
    a_ok = int(M.ok.sum()) >= 16; b_ok = bool(haupt.PF >= 1.20 and haupt.Bl_pos >= 4)
    print(f"\n(a) Varianten mit PF >= 1,15 und >= 4/5 Bloecken: {int(M.ok.sum())}/24 (noetig 16) -> {a_ok}")
    print(f"(b) Hauptvariante 08:30-11:00 -> 11:00-16:00 k1,5: PF {haupt.PF:.2f}, Bloecke {haupt.Bl_pos}/5 {haupt.Bl_pct} (noetig PF >= 1,20, >= 4/5) -> {b_ok}")
    print(f"Kontrolle Gegenrichtung: Median-PF {G.PF.median():.2f} (soll < 1); 'mit' Median-PF ETH {M.PF.median():.2f} / BTC {M.BTC_PF.median():.2f}")
    print("\nURTEIL:", "BESTAETIGT" if (a_ok and b_ok) else "NICHT BESTAETIGT")
