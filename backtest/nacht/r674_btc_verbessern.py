# r674: Vorab nacht/r674_vorab.json (Commit 884db58). BTC-Grundregel 09:30-11:00 -> 11:00-16:00 (k 1,0, Stop 0,5 ATR) mit 10 vorab festgelegten
# Verbesserungen; zaehlt nur, wenn besser auf BTC UND ETH. Gleiche Aufbereitung wie r671/r672 (Modul-Teil per exec).
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
SRC = open("nacht/r671_btc_zeitstruktur.py").read().rsplit('if __name__ == "__main__":', 1)[0]
ZEITEN = [34200, 36000, 37800, 39600, 57600, 61200]

def markt(sym):
    ns = {"__name__": "modul"}; src = SRC if sym == "BTC" else SRC.replace("BTCUSDT_1m_klines/BTCUSDT-1m-", "ETHUSDT_1m_klines/ETHUSDT-1m-")
    exec(src, ns)
    T = ns["tagestabelle"](ns["ds"], ns["de"], ns["DAYR"], ns["TSR"], ns["MO"], ns["MH"], ns["ML"], ns["MC"], ZEITEN)
    T["jahr"] = ns["JAHR_TAG"][T.d.values]; T["wt"] = ns["WT_TAG"][T.d.values]; T["dabs"] = T.d.values + ns["d0"]
    T["ATR100"] = pd.Series(ns["atr"](T.H.values, T.L.values, T.C.values, 100)).shift(1).to_numpy()
    sma = pd.Series(T.C.values).rolling(20).mean().shift(1).to_numpy(); T["trend"] = np.sign(np.r_[np.nan, T.C.values[:-1]] - sma)
    T = T[T.jahr >= 2018].reset_index(drop=True)
    return dict(T=T, MO=ns["MO"], MH=ns["MH"], ML=ns["ML"], MC=ns["MC"], handel=ns["handel"], blk=ns["blk"], pf=ns["pf_"], tsr=ns["tsr"], KOST=ns["KOST"], BL=ns["BLOECKE"])

def signal(M, sig_end):
    T = M["T"]; a = T.a.values; k0 = T.k34200.values; k1 = T[f"k{sig_end}"].values
    return np.where((k0 > a) & (k1 > k0), M["MC"][np.maximum(k1 - 1, 0)] - M["MO"][np.maximum(k0, 0)], np.nan)

def lauf(M, sig_end=39600, k=1.0, aus=57600, filt=None):
    T = M["T"]; a = T.a.values; atrv = T.ATRv.values; k1 = T[f"k{sig_end}"].values; kx = T[f"k{aus}"].values
    lang = (M["tsr"](sig_end) - M["tsr"](34200)) / 82800.0; r = signal(M, sig_end)
    ok = (k1 > a) & (kx > k1) & np.isfinite(atrv) & (T.wt.values < 5) & np.isfinite(r) & (np.abs(r) > k * atrv * np.sqrt(lang))
    if filt is not None: ok &= filt(r)
    i = np.flatnonzero(ok); d = np.sign(r[i]).astype(np.int64)
    net = M["handel"](k1[i].astype(np.int64), kx[i].astype(np.int64), d, atrv[i] * 0.5, M["MO"], M["MH"], M["ML"]) / M["MO"][k1[i]] - M["KOST"]
    return net, T.jahr.values[i], d

def kz(M, res):
    net, j, d = res; bl = M["blk"](j, net); pf = M["pf"]
    js = pd.Series(net).groupby(j).sum()
    return dict(N=len(net), PF=round(pf(net), 3), Bl_pos=sum(b > 0 for b in bl), Bl_pct=[round(100 * b, 1) for b in bl], Long_PF=round(pf(net[d > 0]), 2),
                Short_PF=round(pf(net[d < 0]), 2), Jahre_plus=f"{int((js > 0).sum())}/{len(js)}", Bp=round(10000 * net.mean(), 1), Summe_pct=round(100 * net.sum()))

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30)
    MK = {s: markt(s) for s in ("BTC", "ETH")}; print("Daten geladen", {s: len(M["T"]) for s, M in MK.items()}, flush=True)
    andere = {"BTC": "ETH", "ETH": "BTC"}
    sig_tag = {s: pd.Series(np.sign(signal(M, 39600)), index=M["T"].dabs.values) for s, M in MK.items()}
    def filters(s):
        M = MK[s]; T = M["T"]; nacht = M["MC"][np.maximum(T.k34200.values - 1, 0)] - M["MO"][T.a.values]; vr = T.ATRv.values / T.ATR100.values
        oth = sig_tag[andere[s]].reindex(T.dabs.values).to_numpy()
        return {"V1_tagestrend": dict(filt=lambda r: np.sign(r) == T.trend.values), "V2_nacht_gleich": dict(filt=lambda r: np.sign(r) == np.sign(nacht)),
                "V3_nacht_gegen": dict(filt=lambda r: np.sign(r) == -np.sign(nacht)), "V4_frueher_1030": dict(sig_end=37800), "V5_frueher_1000": dict(sig_end=36000),
                "V6_aus_1700": dict(aus=61200), "V7_ruhig": dict(filt=lambda r: vr <= 1), "V8_bewegt": dict(filt=lambda r: vr > 1),
                "V9_krypto_einig": dict(filt=lambda r: np.sign(r) == oth), "V10_schwelle_hoch": dict(k=1.5)}
    rows = []; basis = {}
    for s, M in MK.items():
        basis[s] = kz(M, lauf(M)); rows.append(dict(Markt=s, Variante="Grundregel", **basis[s]))
        for nm, kw in filters(s).items(): rows.append(dict(Markt=s, Variante=nm, **kz(M, lauf(M, **kw))))
    R = pd.DataFrame(rows); R.to_csv("nacht/r674_varianten.csv", index=False)
    print("\n" + R.to_string(index=False))
    print("\nURTEIL je Verbesserung (besser auf BTC UND ETH: PF hoeher, Bloecke nicht weniger, >= 50 % der Trades):")
    gut = []
    for nm in [v for v in R.Variante.unique() if v != "Grundregel"]:
        oks = []
        for s in ("BTC", "ETH"):
            z = R[(R.Markt == s) & (R.Variante == nm)].iloc[0]; b = basis[s]
            oks.append(z.PF > b["PF"] and z.Bl_pos >= b["Bl_pos"] and z.N >= 0.5 * b["N"])
        print(f"  {nm}: BTC {oks[0]}, ETH {oks[1]} -> {'ZAEHLT' if all(oks) else 'nein'}")
        if all(oks): gut.append(nm)
    # Gegenseitig ausschliessende Paare: jeweils nur die bessere (hoeherer kleinster PF ueber beide Maerkte)
    for paar in (("V2_nacht_gleich", "V3_nacht_gegen"), ("V4_frueher_1030", "V5_frueher_1000"), ("V7_ruhig", "V8_bewegt")):
        drin = [p for p in paar if p in gut]
        if len(drin) == 2:
            mn = {p: min(R[(R.Variante == p)].PF) for p in drin}; weg = min(mn, key=mn.get); gut.remove(weg)
    print("Zaehlende Verbesserungen:", gut if gut else "keine")
    if gut:
        print("\nKOMBINATION (in-sample):")
        for s, M in MK.items():
            F = filters(s); kw = {}; fl = []
            for nm in gut:
                for key, v in F[nm].items():
                    if key == "filt": fl.append(v)
                    else: kw[key] = v
            if fl: kw["filt"] = lambda r, fl=fl: np.logical_and.reduce([f(r) for f in fl])
            print(f"  {s}:", kz(M, lauf(M, **kw)), " | Grundregel:", {k: basis[s][k] for k in ("N", "PF", "Bl_pos", "Bp")})
