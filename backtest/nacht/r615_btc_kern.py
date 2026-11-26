# r615: Kern-Bot Fassung 5 auf BTC (Nutzer 26.11.: "ja" zum BTC-Test, nach MT5-Test BTCUSD 11/2026). Daten: Binance BTCUSDT Spot 1-Min 2021-01..2026-10
# (Datenrepo TruePicoSohn/BTC binance/BTCUSDT_1m_klines). Logik = r606 (Pine-Nachbau, Fassung 5), Zeiten New York, "RTH" = 09:30-16:00 nur Mo-Fr.
# VORAB festgelegt (vor jedem Ergebnis):
#   Regeln unveraendert in ATR-Einheiten (A 15 Min / 0,15 / Stop 0,25 / 2R; B bis 12:00 / Stop 0,3 / 2R; Ausstieg 15:55; NUR EINE POSITION; max. 3 Trades/Tag).
#   Grenzen kursproportional: Stop hoechstens 150/23.000 = 0,652 % des Vortagesschlusses, mindestens 4/23.000; Tagessperre 600 $ bei 3 MNQ = 100 NQ-Pkt -> 0,435 % x Kurs
#   (je 1 BTC). Kosten 0,04 % des Einstiegskurses je Trade (CFD-Spread + Schlupf, Annahme). B-Einstieg wie r606 am Level, wenn 1 Tick (0,01) durch.
#   KEINE Optimierung -> beide Zeitraeume sind Tests. URTEIL: BESTANDEN, wenn PF >= 1,15 in 2021-23 UND 2024-26 UND >= 4 von 6 Jahren mit Gewinn UND N >= 100 je Zeitraum.
#   Nur zur Information: nur A / nur B, gleiche Richtung erlaubt, ohne Stop-Grenze, Kosten 0,02 % / 0,06 %, und "wie dein MT5-Test" (Stop hoechstens 150 $, mindestens 4 $).
#   Selbsttest: derselbe Code auf MNQ (absolute Grenzen 150/4, Kosten 1,74 Pkt, Sperre 600 $ bei 3 MNQ) muss r606 (eine Position) Trade fuer Trade treffen.
import sys, glob, zipfile, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
TZ = "America/New_York"; NQ_REF = 23000.0
BASIS = dict(aK=0.15, aMin=15, aStop=0.25, aZiel=2.0, bStop=0.3, bZiel=2.0, bBis=720, ausMin=955, eine=True, maxT=3,
             rMaxRel=150.0 / NQ_REF, rMinRel=4.0 / NQ_REF, lockRel=100.0 / NQ_REF, kostRel=0.0004, rMaxAbs=None, rMinAbs=None, kostAbs=None, lockAbs=None,
             tick=0.01, qty=1.0, wert=1.0)

def arrays(t, o, h, l, c):
    ny = pd.to_datetime(t, unit="s", utc=True).tz_convert(TZ)
    return dict(O=np.asarray(o, float), H=np.asarray(h, float), L=np.asarray(l, float), C=np.asarray(c, float), MI=(ny.hour * 60 + ny.minute).to_numpy(),
                TAG=((ny.tz_localize(None).normalize() - pd.Timestamp("2000-01-01")) // pd.Timedelta("1D")).to_numpy(), WT=ny.weekday.to_numpy(), JA=ny.year.to_numpy())

def lade_btc():
    teile = []
    for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
        if f[-11:-4] < "2021-01": continue
        with zipfile.ZipFile(f) as z: teile.append(pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4]))
    K = pd.concat(teile).apply(pd.to_numeric, errors="coerce").dropna()
    t = K[0].astype("int64").to_numpy(); t = np.where(t > 10**14, t // 1_000_000, t // 1000)          # ab 2025 Mikrosekunden, davor Millisekunden
    K = pd.DataFrame({"t": t, "o": K[1].values, "h": K[2].values, "l": K[3].values, "c": K[4].values}).drop_duplicates("t").sort_values("t")
    return arrays(K.t.values, K.o.values, K.h.values, K.l.values, K.c.values)

def setze(D):
    globals().update(D)

def pfad(o, h, l, c): return (o, l, h, c) if o - l <= h - o else (o, h, l, c)

def ausstieg(j_ein, e, d, sl, tp, j_ende, pfad_ein=None):
    for k in range(j_ein, j_ende + 1):
        if k == j_ende: return (O[k] - e) * d, k
        if k == j_ein and pfad_ein is not None: pp = pfad_ein
        else:
            pp = pfad(O[k], H[k], L[k], C[k])
            if k > j_ein:
                if (d == 1 and O[k] <= sl) or (d == -1 and O[k] >= sl): return (O[k] - e) * d, k
                if not np.isnan(tp) and ((d == 1 and O[k] >= tp) or (d == -1 and O[k] <= tp)): return (O[k] - e) * d, k
        a = pp[0]
        for b in pp[1:]:
            if d == 1:
                if b < a and b <= sl: return (sl - e), k
                if not np.isnan(tp) and b > a and b >= tp: return (tp - e), k
            else:
                if b > a and b >= sl: return (e - sl), k
                if not np.isnan(tp) and b < a and b <= tp: return (e - tp), k
            a = b
    return np.nan, j_ende

def kandidaten(P, j0, j1, nurA=False, nurB=False):
    tr = []; spannen = []; schluss = []; vor = None; u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]
    for tag, a, b in zip(u, st, en):
        ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)] if WT[a] < 5 else ii[:0]
        atr = np.mean(spannen[-14:]) if len(spannen) >= 14 else np.nan
        if len(r) and np.isfinite(atr) and vor is not None and j0 <= JA[r[0]] <= j1:
            ref = schluss[-1]; rMax = P["rMaxAbs"] if P["rMaxAbs"] else P["rMaxRel"] * ref; rMin = P["rMinAbs"] if P["rMinAbs"] is not None else P["rMinRel"] * ref
            lock = P["lockAbs"] if P["lockAbs"] else P["lockRel"] * ref * P["wert"] * P["qty"]
            kost = lambda e: P["kostAbs"] if P["kostAbs"] is not None else P["kostRel"] * e
            ex = ii[MI[ii] == P["ausMin"]]; ende = int(ex[0]) if len(ex) else int(r[-1])
            ja = ii[MI[ii] == 570 + P["aMin"] - 1]
            if not nurB and len(ja) and MI[r[0]] == 570 and ja[0] + 1 < ende:
                j = int(ja[0]); mv = C[j] - O[r[0]]
                if abs(mv) > P["aK"] * atr:
                    d = int(np.sign(mv)); R = P["aStop"] * atr
                    if rMin <= R <= rMax:
                        sl = C[j] - d * R; tp = C[j] + d * P["aZiel"] * R if P["aZiel"] > 0 else np.nan; e = O[j + 1]
                        p, kx = ausstieg(j + 1, e, d, sl, tp, ende)
                        tr.append(dict(tag=tag, bot="A", d=d, j_ein=j + 1, j_aus=kx, pkt=p - kost(e), R=abs(e - sl), lock=lock, ref=ref))
            if not nurA:
                vorher = ii[MI[ii] == 569]; fen = ii[(MI[ii] >= 570) & (MI[ii] < P["bBis"])]; RB = min(max(P["bStop"] * atr, rMin), rMax)
                for lv, d in ((vor[0], 1), (vor[1], -1)):
                    if len(vorher) and ((d == 1 and C[vorher[0]] >= lv) or (d == -1 and C[vorher[0]] <= lv)): continue
                    hit = fen[H[fen] >= lv] if d == 1 else fen[L[fen] <= lv]
                    if len(hit) == 0: continue
                    k = int(hit[0]); se = lv
                    if (d == 1 and H[k] < se + P["tick"]) or (d == -1 and L[k] > se - P["tick"]): continue
                    pp = pfad(O[k], H[k], L[k], C[k])
                    if (d == 1 and O[k] >= se) or (d == -1 and O[k] <= se): e0 = O[k]; pe = list(pp)
                    else:
                        q = next(q for q in range(1, 4) if (d == 1 and pp[q] >= se) or (d == -1 and pp[q] <= se)); e0 = se; pe = [se] + list(pp[q:])
                    if k >= ende: continue
                    sl = se - d * RB; tp = se + d * P["bZiel"] * RB if P["bZiel"] > 0 else np.nan
                    p, kx = ausstieg(k, e0, d, sl, tp, ende, pfad_ein=pe)
                    tr.append(dict(tag=tag, bot="B", d=d, j_ein=k, j_aus=kx, pkt=p - kost(e0), R=abs(e0 - sl), lock=lock, ref=ref))
        if len(r): spannen.append(H[r].max() - L[r].min()); vor = (H[r].max(), L[r].min()); schluss.append(C[r[-1]])
    return pd.DataFrame(tr).dropna()

def regeln(T, P):
    aus = []
    for tag, G in T.sort_values(["tag", "j_ein"]).groupby("tag"):
        offen = []; ang = []; n = 0
        for x in G.itertuples():
            offen = [o for o in offen if o.j_aus > x.j_ein]; geschl = sum(u for ja, u in ang if ja <= x.j_ein)
            if geschl <= -x.lock or n >= P["maxT"]: continue
            if P["eine"] and offen: continue
            if (not P["eine"]) and any(o.d != x.d for o in offen): continue
            usd = x.pkt * P["wert"] * P["qty"]; aus.append(dict(tag=tag, bot=x.bot, d=x.d, usd=usd, j_ein=x.j_ein, j_aus=x.j_aus)); offen.append(x); ang.append((x.j_aus, usd)); n += 1
    return pd.DataFrame(aus, columns=["tag", "bot", "d", "usd", "j_ein", "j_aus"])

def kennz(X, j0, j1):
    tj = pd.Series(JA, index=TAG).groupby(level=0).first(); wt = pd.Series(WT, index=TAG).groupby(level=0).first()
    kal = np.array([t for t in tj.index if j0 <= tj[t] <= j1 and wt[t] < 5]); y = X.groupby("tag").usd.sum().reindex(kal, fill_value=0.0); u = X.usd.values
    out = {"Trades": len(X), "PF": round(u[u > 0].sum() / max(-u[u < 0].sum(), 1e-9), 2), "Sharpe": round(y.mean() / y.std() * np.sqrt(252), 2) if y.std() > 0 else np.nan,
           "$/Monat (1 BTC)": round(y.sum() / (len(kal) / 21.0)), "max. Rueckgang $": round((y.cumsum() - y.cumsum().cummax()).min()), "Treffer %": round(100 * (u > 0).mean(), 1) if len(u) else np.nan}
    for j in range(j0, j1 + 1): out[f"$ {j}"] = round(y[tj.reindex(kal).values == j].sum())
    return out

def selbsttest():
    """Derselbe Code auf MNQ (absolute Grenzen wie r606) muss r606 'eine Position' 2021-26 Trade fuer Trade treffen."""
    g = {"__name__": "modul"}; exec(open("nacht/r606_verbessern_ab2021.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
    P6 = dict(g["BASIS"], eine=True); T6 = g["kandidaten"](P6, 2021, 2026); X6 = g["g2"]["regeln"](T6, P6)
    setze({k: g[k] for k in ("O", "H", "L", "C", "MI", "TAG", "WT")} | {"JA": g["JA"]})
    P = dict(BASIS, rMaxAbs=150.0, rMinAbs=4.0, kostAbs=1.74, lockAbs=600.0, tick=0.25, qty=3, wert=2.0)
    T = kandidaten(P, 2021, 2026); X = regeln(T, P)
    ok = len(T) == len(T6) and np.allclose(T.pkt.values, T6.pkt.values) and len(X) == len(X6) and np.allclose(X.usd.values, X6.usd.values)
    print(f"SELBSTTEST MNQ: Kandidaten {len(T)} vs r606 {len(T6)}, angenommen {len(X)} vs {len(X6)}, Summe {X.usd.sum():.0f} vs {X6.usd.sum():.0f} $ -> {'OK' if ok else 'ABWEICHUNG'}")
    assert ok, "Port weicht von r606 ab"

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30)
    selbsttest()
    setze(lade_btc()); tg = pd.Series(TAG).nunique()
    print(f"BTC-Daten: {len(O)} Minuten, {tg} Tage, {pd.Timestamp('2000-01-01') + pd.Timedelta(days=int(TAG.min()))} .. {pd.Timestamp('2000-01-01') + pd.Timedelta(days=int(TAG.max()))}")
    VAR = [("HAUPTTEST Fassung 5 (eine Position, Grenzen kursproportional, Kosten 0,04 %)", {}, {}),
           ("Info: nur A", {}, dict(nurA=True)), ("Info: nur B", {}, dict(nurB=True)), ("Info: gleiche Richtung erlaubt", dict(eine=False), {}),
           ("Info: ohne Stop-Grenze", dict(rMaxRel=1.0), {}), ("Info: Kosten 0,02 %", dict(kostRel=0.0002), {}), ("Info: Kosten 0,06 %", dict(kostRel=0.0006), {}),
           ("Info: wie dein MT5-Test (Stop max. 150 $, min. 4 $, gleiche Richtung)", dict(rMaxAbs=150.0, rMinAbs=4.0, eine=False), {})]
    z = []
    for nm, ae, kw in VAR:
        P = dict(BASIS, **ae); T = kandidaten(P, 2021, 2026, **kw); X = regeln(T, P)
        for zr, j0, j1 in (("2021-23", 2021, 2023), ("2024-26", 2024, 2026), ("2021-26", 2021, 2026)):
            Xz = X[X.tag.map(pd.Series(JA, index=TAG).groupby(level=0).first()).between(j0, j1)]
            z.append({"Variante": nm, "Zeitraum": zr, **kennz(Xz, j0, j1)})
        print(nm, "fertig", flush=True)
    R = pd.DataFrame(z); print(R.drop(columns=[c for c in R.columns if c.startswith("$ 20")]).to_string(index=False)); R.to_csv("nacht/r615_btc_kern.csv", index=False)
    H6 = R[R.Variante.str.startswith("HAUPTTEST")].set_index("Zeitraum"); jahre = {j: H6.loc["2021-26", f"$ {j}"] for j in range(2021, 2027)}
    print("\nHAUPTTEST je Jahr ($ je 1 BTC):", jahre)
    ok = H6.loc["2021-23", "PF"] >= 1.15 and H6.loc["2024-26", "PF"] >= 1.15 and sum(v > 0 for v in jahre.values()) >= 4 and H6.loc["2021-23", "Trades"] >= 100 and H6.loc["2024-26", "Trades"] >= 100
    print(f"VORAB-URTEIL: {'BESTANDEN' if ok else 'NICHT bestanden'}")
