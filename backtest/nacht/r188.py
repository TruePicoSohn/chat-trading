# Runde 188: SCALPING auf BTC (CME Micro-Bitcoin MBT, echte Ticks 2025-01..2026-09) - Kopie von r186 mit BTC-Werten; Lernen 2025, Pruefen 2026.
# Kosten: 4 $ Gebuehr je Runde + 1 Tick (5 Pkt = 0,50 $) Schlupf je Seite. Monatliche Kontraktwechsel-Tage (Preissprung) ausgeschlossen.
# (Original-Kopf r186:) SCALPING auf MNQ 2026 (ganzer Tag), Ausfuehrung auf 1-Sekunden-Kerzen aus echten Ticks (Stop zuerst), Einstieg Market +1 Tick,
# Ziel nur wenn 1 Tick durch, Stop -1 Tick, Zeitstopp 15 Min, Kosten 2,48 $. Jedes Signal einzeln, beide Richtungen (mit / gegen) + Muenzwurf.
# Setups (Signal am Ende der Minute bzw. Sekunde):
#  S1 VWAP-Beruehrung im Trend (Kurs kommt von oben/unten an den Sitzungs-VWAP, 15-Min-Trend in Richtung) | S2 1-Min-Eroeffnungsausbruch 09:30-09:31 (NY)
#  S3 EMA9/21-Ruecksetzer 1m (Trend EMA9>EMA21, Tief beruehrt EMA9, Schluss darueber) | S4 Momentum-Schub: >= 8 Pkt in 10 Sek
#  S5 Runde Marke (xx00 / xx50) erste Beruehrung je Stunde | S6 Stop-Run: neues 15-Min-Hoch/Tief um 1-3 Ticks, Minute schliesst zurueck
#  S7 3 gleichfarbige 1m-Kerzen in Folge | S8 Bollinger 1m (20, 2) Beruehrung | S9 Sweep des 5-Min-Hochs/Tiefs mit Rueckeroberung
#  S10 Grosse 1m-Kerze (Spanne >= 2x Schnitt der letzten 20)
# Hinweis: VWAP ohne Volumen (Sekunden-Daten ohne Volumen) = Naeherung. Pruefung auf rohen Ticks: r187.
# Ziel/Stop in Punkten: 2/2, 4/4, 4/8, 6/6, 8/4, 8/8, 10/5, 12/6. Lernen Jan-Mai, Pruefen Jun-Sep. Kontraktwechsel-Tage ausgeschlossen.
import numpy as np, pandas as pd, numba
TICK = 5.0; ROLL_ALT = {"2026-03-15", "2026-03-16", "2026-03-17", "2026-03-18", "2026-06-15", "2026-06-16", "2026-09-14", "2026-09-15", "2026-09-16"}
PAARE = [(25, 25), (50, 50), (50, 100), (100, 100), (100, 50), (150, 150), (200, 100), (300, 150)]
@numba.njit(cache=True)
def scalp(t, o, h, l, c, st, d, tp_p, sl_p, maxs):
    n = len(t); out = np.full(len(st), np.nan)
    for q in range(len(st)):
        i = np.searchsorted(t, st[q])
        if i >= n or t[i] - st[q] > 5: continue
        dq = d[q]; e = o[i] + dq * TICK; sl = e - dq * sl_p; tp = e + dq * tp_p; j = i; x = np.nan
        while j < n:
            if j > i and t[j] - t[j - 1] > 600: x = c[j - 1] - dq * TICK; break   # korrigiert r187: Kurs VOR der Luecke
            if t[j] - t[i] >= maxs: x = o[j] - dq * TICK; break
            if (dq == 1 and l[j] <= sl) or (dq == -1 and h[j] >= sl): x = (min(o[j], sl) if dq == 1 else max(o[j], sl)) - dq * TICK; break
            if (dq == 1 and h[j] >= tp + TICK) or (dq == -1 and l[j] <= tp - TICK): x = tp; break
            j += 1
        if x == x: out[q] = (x - e) * dq * 0.1 - 4.0
    return out
z = np.load("nacht/r188_mbt_sek.npz"); t, o, h, l, c = z["t"], z["o"], z["h"], z["l"], z["c"]
g = t // 60; ix = np.flatnonzero(np.r_[g[1:] != g[:-1], True]); ia = np.r_[0, ix[:-1] + 1]
M = pd.DataFrame({"t": g[ix] * 60, "o": o[ia], "h": np.maximum.reduceat(h, ia), "l": np.minimum.reduceat(l, ia), "c": c[ix]})
ny = pd.to_datetime(M.t, unit="s", utc=True).dt.tz_convert("America/New_York"); M["mi"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy()
M["sess"] = (ny + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d").to_numpy()
M["sitz"] = np.select([(M.mi >= 1080) | (M.mi < 120), M.mi < 480, M.mi < 570, M.mi < 720, M.mi < 960], ["Asien", "London", "Vorboerse", "NY-Vormittag", "NY-Nachmittag"], "Pause")
rt = pd.read_csv('nacht/r188_rolltage.csv').iloc[:, 0].tolist()[:24] if False else None
import datetime as _dt
_r = ['2025-01-08', '2025-01-27', '2025-02-03', '2025-03-03', '2025-03-31', '2025-04-28', '2025-05-05', '2025-06-02', '2025-06-30', '2025-07-28', '2025-08-01', '2025-09-01', '2025-09-29', '2025-11-03', '2025-12-01', '2025-12-29', '2026-02-02', '2026-03-02', '2026-03-30', '2026-04-27', '2026-06-01', '2026-06-29', '2026-08-03', '2026-08-31']
ROLL = set(_r) | set((pd.to_datetime(pd.Series(_r)) + pd.offsets.BDay(1)).dt.strftime('%Y-%m-%d')); print('ausgeschlossene Kontraktwechsel-Tage (Basis-Sprung vs. Binance, r188):', len(ROLL))
tp_ = (M.h + M.l + M.c) / 3; M["vwap"] = tp_.groupby(M.sess).cumsum() / M.groupby("sess").cumcount().add(1)          # gleichgewichtet (Volumen fehlt in Sek.-Daten)
M["e9"] = M.c.ewm(span=9, adjust=False).mean(); M["e21"] = M.c.ewm(span=21, adjust=False).mean(); M["tr15"] = np.sign(M.c - M.c.shift(15))
M["h15"] = M.h.shift(1).rolling(15).max(); M["l15"] = M.l.shift(1).rolling(15).min(); M["h5"] = M.h.shift(1).rolling(5).max(); M["l5"] = M.l.shift(1).rolling(5).min()
mid = M.c.rolling(20).mean(); sd = M.c.rolling(20).std(); M["bbo"] = mid + 2 * sd; M["bbu"] = mid - 2 * sd; M["rng"] = M.h - M.l; M["rng20"] = M.rng.shift(1).rolling(20).mean()
col = np.sign(M.c - M.o); M["drei"] = (col == col.shift(1)) & (col == col.shift(2)) & (col != 0)
S = []
def add(name, mask, dr):
    k = np.flatnonzero(mask & (M.sitz != "Pause").to_numpy() & ~M.sess.isin(ROLL).to_numpy()); dr = np.asarray(dr)[k] if np.ndim(dr) else np.full(len(k), dr)
    ok = dr != 0; S.append(pd.DataFrame({"setup": name, "st": M.t.to_numpy()[k][ok] + 60, "dr": dr[ok].astype(int), "sitz": M.sitz.to_numpy()[k][ok], "tag": M.sess.to_numpy()[k][ok]}))
C, O, H, L, V = M.c.to_numpy(), M.o.to_numpy(), M.h.to_numpy(), M.l.to_numpy(), M.vwap.to_numpy(); tr = M.tr15.to_numpy()
add("S1 VWAP-Beruehrung im Trend", ((L <= V) & (C > V) & (tr > 0)) | ((H >= V) & (C < V) & (tr < 0)), np.where(tr > 0, 1, -1))
add("S2 1-Min-Eroeffnungsausbruch", (M.mi == 571).to_numpy() & (np.abs(C - M.c.shift(1).to_numpy()) > 0), np.sign(C - M.o.shift(1).to_numpy()))
e9, e21 = M.e9.to_numpy(), M.e21.to_numpy()
add("S3 EMA9/21-Ruecksetzer", ((e9 > e21) & (L <= e9) & (C > e9)) | ((e9 < e21) & (H >= e9) & (C < e9)), np.where(e9 > e21, 1, -1))
# S4 aus Sekunden: Bewegung >= 8 Pkt in 10 Sek
cs = pd.Series(c, index=t); c10 = cs.reindex(t - 10, method="ffill").to_numpy(); mv = c - c10
k4 = np.flatnonzero(np.abs(mv) >= 150); k4 = k4[np.r_[True, np.diff(t[k4]) > 60]]
ny4 = pd.to_datetime(t[k4], unit="s", utc=True).tz_convert("America/New_York"); mi4 = (ny4.hour * 60 + ny4.minute).to_numpy()
s4 = np.select([(mi4 >= 1080) | (mi4 < 120), mi4 < 480, mi4 < 570, mi4 < 720, mi4 < 960], ["Asien", "London", "Vorboerse", "NY-Vormittag", "NY-Nachmittag"], "Pause")
tg4 = (ny4 + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").to_numpy(); m4 = (s4 != "Pause") & ~np.isin(tg4, list(ROLL))
S.append(pd.DataFrame({"setup": "S4 Momentum-Schub 150 Pkt/10 Sek", "st": t[k4][m4] + 1, "dr": np.sign(mv[k4][m4]).astype(int), "sitz": s4[m4], "tag": tg4[m4]}))
rd = np.floor(O / 500) * 500; hit_up = H >= rd + 500; hit_dn = (L <= rd) & (O > rd)   # korrigiert r187: Marke aus der Eroeffnung
first = pd.Series(hit_up | hit_dn).groupby([M.sess, M.mi // 60]).cumsum().to_numpy() == 1
add("S5 Runde Marke (500er)", (hit_up | hit_dn) & first, np.where(hit_up, 1, -1))
h15, l15 = M.h15.to_numpy(), M.l15.to_numpy()
add("S6 Stop-Run 15-Min-Hoch/Tief", ((H > h15) & (H <= h15 + 15) & (C < h15)) | ((L < l15) & (L >= l15 - 15) & (C > l15)), np.where((H > h15) & (C < h15), 1, -1))
add("S7 Drei gleichfarbige Kerzen", M.drei.to_numpy(), np.sign(C - O))
add("S8 Bollinger-Beruehrung", (H >= M.bbo.to_numpy()) | (L <= M.bbu.to_numpy()), np.where(H >= M.bbo.to_numpy(), 1, -1))
h5, l5 = M.h5.to_numpy(), M.l5.to_numpy()
add("S9 Sweep 5-Min-Extrem + Rueckeroberung", ((H > h5) & (C < h5)) | ((L < l5) & (C > l5)), np.where((H > h5) & (C < h5), 1, -1))
add("S10 Grosse 1m-Kerze", (M.rng.to_numpy() >= 2 * M.rng20.to_numpy()), np.sign(C - O))
SG = pd.concat(S, ignore_index=True); print(SG.groupby("setup").size().to_string(), flush=True)
rows = []; rng = np.random.default_rng(0)
for (tp_p, sl_p) in PAARE:
    for rn in ("mit", "gegen"):
        v = scalp(t, o, h, l, c, SG.st.to_numpy(np.int64), (SG.dr.to_numpy() * (1 if rn == "mit" else -1)).astype(np.int64), float(tp_p), float(sl_p), 900)
        SG[f"{tp_p}/{sl_p}|{rn}"] = v
    SG[f"{tp_p}/{sl_p}|zufall"] = np.where(rng.random(len(SG)) < 0.5, SG[f"{tp_p}/{sl_p}|mit"], SG[f"{tp_p}/{sl_p}|gegen"])
SG.to_parquet("nacht/r188_trades.parquet"); SG["lern"] = SG.tag < "2026-01-01"
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
for (su, si), X in list(SG.groupby(["setup", "sitz"])) + [((su, "alle"), X) for su, X in SG.groupby("setup")]:
    for (tp_p, sl_p) in PAARE:
        for rn in ("mit", "gegen", "zufall"):
            v = X[f"{tp_p}/{sl_p}|{rn}"]; a = v[X.lern].dropna(); b = v[~X.lern].dropna()
            if len(a) >= 50 and len(b) >= 30:
                rows.append((su, si, f"Ziel {tp_p} / Stop {sl_p}", rn, len(a), (a > 0).mean(), pf(a.to_numpy()), a.mean(), len(b), (b > 0).mean(), pf(b.to_numpy()), b.mean()))
R = pd.DataFrame(rows, columns=["setup", "sitzung", "ziel_stop", "richtung", "n_A", "treffer_A", "pf_A", "usd_A", "n_B", "treffer_B", "pf_B", "usd_B"]); R.to_pickle("nacht/r188_R.pkl")
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200); pd.set_option("display.max_colwidth", 40)
print(f"\nKombis: {len(R)}")
for rn, gg in R.groupby("richtung"): print(f"  {rn:7s}: PF>1 in beiden {((gg.pf_A > 1) & (gg.pf_B > 1)).mean():.1%} | Median PF Lern {gg.pf_A.median():.2f} Pruef {gg.pf_B.median():.2f}")
R["min"] = R[["pf_A", "pf_B"]].min(axis=1)
print("\n== Top 25 (echt: mit/gegen) nach schlechterem PF:"); print(R[R.richtung != "zufall"].sort_values("min", ascending=False).head(25).round(3).to_string(index=False))
print("\n== Top 5 Zufall:"); print(R[R.richtung == "zufall"].sort_values("min", ascending=False).head(5).round(3).to_string(index=False))
print("\n== Je Ziel/Stop: Median Ø $ je Trade (Pruefzeit, echte Richtung 'mit'):"); print(R[R.richtung == "mit"].groupby("ziel_stop")[["usd_A", "usd_B", "pf_B"]].median().round(2).to_string())
