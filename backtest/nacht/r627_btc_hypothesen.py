# r627: BTC-Hypothesen nach der Tickanalyse r626, Vorab-Festlegung nacht/r627_vorab.json (vor diesem Lauf committet, 8d80c50).
# H1 MNQ-A -> BTC, H2 MNQ-B -> BTC, H12 beide (eine Position, max. 3/Tag), H3 extreme 60-Min-Bewegung faden, H4 Kapitulations-Kauf (bekannt, Gegenprobe).
# Kosten 2 Bp je Rundturn (Haupt) / 4 Bp (Stress). Entwicklung 2021-23, Test 2024-26 (bis 10/2026). Keine Parameter-Suche.
import io, glob, zipfile, contextlib, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
m = {"__name__": "modul"}; b = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r606_verbessern_ab2021.py").read().rsplit('if __name__ == "__main__":', 1)[0], m)
    exec(open("nacht/r615_btc_kern.py").read().rsplit('if __name__ == "__main__":', 1)[0], b)

def lade():
    teile = []
    for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
        if f[-11:-4] < "2020-11": continue                                                   # 2 Monate Vorlauf fuer 30-Tage-Sigma und ATR
        with zipfile.ZipFile(f) as z: teile.append(pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4]))
    K = pd.concat(teile).apply(pd.to_numeric, errors="coerce").dropna()
    t = K[0].astype("int64").to_numpy(); t = np.where(t > 10**14, t // 1_000_000, t // 1000)
    K = pd.DataFrame({"t": t, "o": K[1].values, "h": K[2].values, "l": K[3].values, "c": K[4].values}).drop_duplicates("t").sort_values("t")
    return K.t.to_numpy(), K.o.values, K.h.values, K.l.values, K.c.values

t, o, h, l, c = lade(); D = b["arrays"](t, o, h, l, c); b["setze"](D)
O, H, L, C, MI, TAG, WT, JA = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "WT", "JA")); ausstieg = b["ausstieg"]
print(f"BTC 1-Min: {len(t):,} Minuten, {pd.to_datetime(t[0], unit='s')} .. {pd.to_datetime(t[-1], unit='s')}", flush=True)

# BTC-ATR je NY-Werktag = Mittel der letzten 14 Spannen 09:30-16:00 (nur fruehere Tage)
u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]; spannen = []; ATR = {}
for tag, a, e_ in zip(u, st, en):
    if WT[a] >= 5: continue
    ATR[tag] = np.mean(spannen[-14:]) if len(spannen) >= 14 else np.nan
    r = np.arange(a, e_); r = r[(MI[r] >= 570) & (MI[r] < 960)]
    if len(r) > 300: spannen.append(H[r].max() - L[r].min())
sel = (MI >= 560) & (MI <= 960); IDX = dict(zip((TAG[sel].astype(np.int64) * 1440 + MI[sel]).tolist(), np.flatnonzero(sel).tolist()))
ix = lambda tag, mi: IDX.get(int(tag) * 1440 + int(mi))

def trade(tag, bot, d, je, sl, tp, ende):
    e = O[je]
    if (e - sl) * d <= 0 or (tp - e) * d <= 0: return None                                     # Einstieg schon jenseits von Stop/Ziel -> auslassen
    p, kx = ausstieg(je, e, d, sl, tp, ende)
    return None if not np.isfinite(p) else dict(tag=tag, jahr=int(JA[je]), bot=bot, d=d, j_ein=je, j_aus=kx, e=e, brutto=p / e * 1e4)

PM = dict(m["BASIS"]); TM = m["kandidaten"](PM, 2021, 2026); mMI = m["MI"]
z1, z2 = [], []
for x in TM.itertuples():
    atr = ATR.get(x.tag, np.nan); ende = ix(x.tag, 955)
    if not np.isfinite(atr) or ende is None: continue
    if x.bot == "A":
        j44, j45 = ix(x.tag, 584), ix(x.tag, 585)
        if j44 is None or j45 != j44 + 1 or j45 >= ende: continue
        R = 0.25 * atr; tr = trade(x.tag, "H1", x.d, j45, C[j44] - x.d * R, C[j44] + x.d * 2 * R, ende)
        if tr: z1.append(tr)
    else:
        je = ix(x.tag, int(mMI[x.j_ein]) + 1)
        if je is None or je >= ende: continue
        R = 0.3 * atr; e = O[je]; tr = trade(x.tag, "H2", x.d, je, e - x.d * R, e + x.d * 2 * R, ende)
        if tr: z2.append(tr)

def eine_position(L, maxT=3):
    out = []; frei = -1; n = {}
    for x in sorted(L, key=lambda q: q["j_ein"]):
        if x["j_ein"] <= frei or n.get(x["tag"], 0) >= maxT: continue
        out.append(x); frei = x["j_aus"]; n[x["tag"]] = n.get(x["tag"], 0) + 1
    return pd.DataFrame(out)

# H3/H4: z = 60-Min-Rendite / (sqrt(60) x Std der 1-Min-Renditen der letzten 30 Tage)
lc = np.log(C); lr = np.r_[np.nan, np.diff(lc)]; lr[np.r_[False, np.diff(t) != 60]] = np.nan
sig = pd.Series(lr).rolling(43200, min_periods=30000).std().shift(1).to_numpy()
z = np.full(len(t), np.nan); ok = (t[60:] - t[:-60]) == 3600; z[60:][ok] = (lc[60:][ok] - lc[:-60][ok]) / (np.sqrt(60) * sig[60:][ok])

def halte(sig_idx, richtung, bot):
    out = []; frei = -1
    for i in sig_idx:
        if i + 1 >= len(t) or i + 1 <= frei or t[i + 1] != t[i] + 60: continue
        je = i + 1; jx = int(np.searchsorted(t, t[je] + 3600))
        if jx >= len(t) or t[jx] != t[je] + 3600: continue
        d = richtung(z[i]); out.append(dict(tag=int(TAG[je]), jahr=int(JA[je]), bot=bot, d=d, j_ein=je, j_aus=jx, e=O[je], brutto=d * (O[jx] - O[je]) / O[je] * 1e4)); frei = jx
    return pd.DataFrame(out)
im = (JA >= 2021) & (JA <= 2026)
H3 = halte(np.flatnonzero(im & (np.abs(z) >= 3)), lambda q: -int(np.sign(q)), "H3"); H4 = halte(np.flatnonzero(im & (z <= -4)), lambda q: 1, "H4")

def kennz(X, kost, j0, j1):
    X = X[(X.jahr >= j0) & (X.jahr <= j1)]; n = X.brutto.values - kost
    if len(X) == 0: return dict(N=0)
    tage = np.arange(int((pd.Timestamp(f"{j0}-01-01") - pd.Timestamp("2000-01-01")).days), int((pd.Timestamp(min(f"{j1}-12-31", "2026-10-31")) - pd.Timestamp("2000-01-01")).days) + 1)
    usd = n / 1e4 * X.e.values * 0.1; y = pd.Series(usd).groupby(X.tag.values).sum().reindex(tage, fill_value=0.0)
    return dict(N=len(X), PF=round(n[n > 0].sum() / -n[n < 0].sum(), 2) if (n < 0).any() else np.inf, brutto_Bp=round(X.brutto.mean(), 2), netto_Bp=round(n.mean(), 2),
                Treffer=round(100 * (n > 0).mean(), 1), Sharpe=round(y.mean() / y.std() * np.sqrt(365), 2) if y.std() > 0 else np.nan,
                usd_Monat_01BTC=round(y.sum() / (len(tage) / 30.44), 1), maxDD_01BTC=round((y.cumsum() - y.cumsum().cummax()).min()))

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    HY = {"H1 MNQ-A -> BTC": eine_position(z1), "H2 MNQ-B -> BTC": eine_position(z2), "H12 MNQ-Kern -> BTC (eine Pos.)": eine_position(z1 + z2),
          "H3 60-Min-Extrem faden": H3, "H4 Kapitulations-Kauf (bekannt)": H4}
    zeilen = []; urteil = {}
    for nm, X in HY.items():
        X.to_csv(f"nacht/r627_trades_{nm.split()[0]}.csv", index=False)
        k = {(kst, zr): kennz(X, kst, *zr) for kst in (0.0, 2.0, 4.0) for zr in ((2021, 2023), (2024, 2026))}
        for (kst, zr), v in k.items(): zeilen.append(dict(Hypothese=nm, Kosten_Bp=kst, Zeitraum=f"{zr[0]}-{zr[1] % 100:02d}", **v))
        jahre = {j: kennz(X, 2.0, j, j) for j in range(2021, 2027)}; plus = sum(1 for v in jahre.values() if v.get("N", 0) and v["netto_Bp"] > 0)
        best = (all(k[(2.0, zr)].get("PF", 0) >= 1.15 and k[(2.0, zr)]["N"] >= 100 and k[(4.0, zr)]["PF"] > 1.0 for zr in ((2021, 2023), (2024, 2026))) and plus >= 4)
        wie = best and all(k[(2.0, zr)]["Sharpe"] >= 1.0 for zr in ((2021, 2023), (2024, 2026)))
        urteil[nm] = (best, wie, plus, {j: (v.get("N"), v.get("netto_Bp"), v.get("PF")) for j, v in jahre.items()})
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r627_btc_hypothesen.csv", index=False); print(R.to_string(index=False))
    print("\nJahre (2 Bp): N / netto Bp je Trade / PF")
    for nm, (best, wie, plus, j) in urteil.items():
        print(f"  {nm}: {j}  -> Jahre im Plus {plus}/6 | {'BESTANDEN' if best else 'nicht bestanden'}{' | WIE MNQ' if wie else ''}")
    # Referenz MNQ Kern-Bot F5 (r606-Rechnung, 3 MNQ, eine Position)
    PE = dict(m["BASIS"], eine=True); TE = m["kandidaten"](PE, 2021, 2026)
    for zr in ((2021, 2023), (2024, 2026)): print(f"Referenz MNQ F5 {zr}: {m['kennz'](TE, PE, zr)}")
