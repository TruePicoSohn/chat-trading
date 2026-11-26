# r631: ORB-Strategie des Nutzers (26.11., "NQ 1m preset") auf MNQ. Range 9:30-9:45 ET (1-Min-Kerzen 9:30..9:44). Trigger AN: Momentaufnahme 9:59:55 ET -
# Kurs ueber Range -> long, darunter -> short, innerhalb -> kein Trade. Stop 2,2 x ATR(14), Ziel 0,3 x ATR(14) ab Einstieg, Zeitausstieg nach 8 Min.
# Filter: relatives Volumen (14 Kerzen) 0,5..1,5 und ATR(14)/ATR(50) 0,0..: 1,0..2,5. ATR = Wilder (wie Pine ta.atr) auf 1-Min-Kerzen; relVol = Volumen / SMA14(Volumen)
# (Pine-Semantik: laufende Kerze 9:59 bis 9:59:55 eingeschlossen). Preset 6 Kontrakte (hier MNQ = 12 $/Pkt). Keine Optimierung durch uns: Parameter wie geliefert.
# (A) TICKS 2024-11-25..2026-11-23 (Databento, echte MNQ-Trades): Einstieg erster Trade ab 9:59:55, Stop = erster Trade auf/jenseits Stop (zu dessen Preis),
#     Ziel = Limit: "streng" erst wenn 1 Tick DURCH das Ziel gehandelt, "Beruehrung" schon bei Ziel; Zeitausstieg erster Trade ab Einstieg + 8 Min.
# (B) 1-MIN 2021-01..2026-11 (Databento-MNQ, rueckgerechnet): Einstieg Eroeffnung 10:00, Pfad O->naeheres Extrem->anderes->C, Ausstieg Eroeffnung 10:08.
#     Abgleich mit (A) im gemeinsamen Zeitraum. Kosten 1,74 Pkt je Trade (Hausstandard) bzw. 0,5 Pkt (nur Kommission).
import sys, os, glob, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "/home/user/btc")
import numpy as np, pandas as pd
from lesen import lies
P = dict(r0=570, r1=585, trig_s=9 * 3600 + 59 * 60 + 55, sl=2.2, tp=0.3, n_atr=14, n_lang=50, n_vol=14, rv=(0.5, 1.5), reg=(1.0, 2.5), halten_s=8 * 60, tick=0.25, n=6)
KOST = 1.74; TZ = "America/New_York"

def rma(x, n):
    out = np.empty_like(x); a = 1.0 / n; out[0] = x[0]
    for i in range(1, len(x)): out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out

def ind_bars(o, h, l, c, v):
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    return rma(tr, P["n_atr"]), rma(tr, P["n_lang"]), pd.Series(v).rolling(P["n_vol"]).mean().to_numpy()

# ---------------- (A) Ticks ----------------
def tag_ticks(f):
    d = lies(f)
    if len(d) == 0: return None
    d = d[d.inst == d.inst.value_counts().idxmax()]
    t = d.t.to_numpy(); p = d.price.to_numpy(); q = d["size"].to_numpy().astype(float)
    ny = pd.to_datetime(t, utc=True).tz_convert(TZ); sek = (ny.hour * 3600 + ny.minute * 60 + ny.second).to_numpy() + (t % 10**9) / 1e9
    tag = ny.normalize().tz_localize(None).to_numpy()
    # nur Ticks des NY-Handelstages bis 10:30 plus alles davor (Vorlauf fuer ATR) - UTC-Tag beginnt 19/20 Uhr ET am Vorabend
    return t, p, q, sek, tag

def ausgang(S2, P2, k0, d, e, a, streng):
    sl = e - d * P["sl"] * a; tp = e + d * P["tp"] * a; t_ende = S2[k0] + P["halten_s"]
    for k in range(k0 + 1, len(S2)):
        x = P2[k]
        if S2[k] >= t_ende: return x, "Zeit"
        if (d == 1 and x <= sl) or (d == -1 and x >= sl): return x, "Stop"
        if streng:
            if (d == 1 and x >= tp + P["tick"]) or (d == -1 and x <= tp - P["tick"]): return tp, "Ziel"
        elif (d == 1 and x >= tp) or (d == -1 and x <= tp): return tp, "Ziel"
    return None, None

def ticks_datei(f):
    r = tag_ticks(f)
    if r is None: return []
    t, p, q, sek, tag = r; z = []
    for tg in np.unique(tag):
        m = tag == tg
        if pd.Timestamp(tg).weekday() >= 5: continue
        tt, pp, qq, ss = t[m], p[m], q[m], sek[m]
        if not ((ss < P["r0"] * 60).any() and (ss > 10 * 3600 + 20 * 60).any()): continue
        vor = (t < tt[0]); P2 = np.r_[p[vor], pp]; Q2 = np.r_[q[vor], qq]; S2 = np.r_[sek[vor] - 86400, ss]   # Vorabend fuer ATR-Vorlauf
        vt = S2 < P["trig_s"]; mi = np.floor(S2[vt] / 60).astype(np.int64); u, st = np.unique(mi, return_index=True); en = np.r_[st[1:], vt.sum()]
        pv = P2[vt]; qv = Q2[vt]; o = pv[st]; h = np.maximum.reduceat(pv, st); l = np.minimum.reduceat(pv, st); c = pv[en - 1]; v = np.add.reduceat(qv, st)
        if len(u) < 60 or u[-1] != 599: continue
        rmask = (u >= P["r0"]) & (u < P["r1"])
        if rmask.sum() < 10: continue
        hi, lo = h[rmask].max(), l[rmask].min(); a14, a50, vs = ind_bars(o, h, l, c, v); a = a14[-1]; reg = a14[-1] / a50[-1]; rv = v[-1] / vs[-1]
        px = c[-1]; d = 1 if px > hi else (-1 if px < lo else 0)
        rec = dict(tag=pd.Timestamp(tg), d=d, atr=a, reg=reg, rv=rv, hi=hi, lo=lo, px=px, filter_ok=bool(P["rv"][0] <= rv <= P["rv"][1] and P["reg"][0] <= reg <= P["reg"][1]))
        if d != 0:
            k0 = np.searchsorted(S2, P["trig_s"])
            if k0 >= len(S2): continue
            e = P2[k0]; rec["e"] = e
            for kz, streng in (("s", True), ("b", False)):
                aus, grund = ausgang(S2, P2, k0, d, e, a, streng)
                rec[f"brutto_{kz}"] = d * (aus - e) if aus is not None else np.nan; rec[f"grund_{kz}"] = grund
        z.append(rec)
    return z

def ticks_lauf(dateien):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex: teile = list(ex.map(ticks_datei, dateien, chunksize=4))
    return pd.DataFrame([r for t in teile for r in t]).sort_values("tag").drop_duplicates("tag").reset_index(drop=True)

# ---------------- (B) 1-Minute ----------------
def minuten_lauf(kost=KOST):
    K = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "v", "o_adj", "h_adj", "l_adj", "c_adj"])
    ny = pd.to_datetime(K.t, unit="s", utc=True).dt.tz_convert(TZ)
    O, H, L, C, V = (K[k].to_numpy(np.float64) for k in ("o_adj", "h_adj", "l_adj", "c_adj", "v"))
    MI = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); TG = ny.dt.tz_localize(None).dt.normalize().to_numpy(); WT = ny.dt.weekday.to_numpy()
    a14, a50, vs = ind_bars(O, H, L, C, V)
    u, st = np.unique(TG, return_index=True); en = np.r_[st[1:], len(TG)]; z = []
    pfad = lambda o, h, l, c: (o, l, h, c) if o - l <= h - o else (o, h, l, c)
    for tg, a_, b_ in zip(u, st, en):
        if WT[a_] >= 5: continue
        ii = np.arange(a_, b_); mm = MI[ii]
        r = ii[(mm >= P["r0"]) & (mm < P["r1"])]; j9 = ii[mm == 599]; j10 = ii[mm == 600]; j8 = ii[mm == 608]
        if len(r) < 10 or not len(j9) or not len(j10) or not len(j8): continue
        j = j9[0]; hi, lo = H[r].max(), L[r].min(); px = C[j]; d = 1 if px > hi else (-1 if px < lo else 0)
        a = a14[j]; reg = a14[j] / a50[j]; rv = V[j] / vs[j]; rec = dict(tag=pd.Timestamp(tg), d=d, atr=a, reg=reg, rv=rv, hi=hi, lo=lo, px=px)
        if d != 0:
            e = O[j10[0]]; sl = e - d * P["sl"] * a; tp = e + d * P["tp"] * a; aus = None; grund = None
            for k in range(j10[0], j8[0] + 1):
                if k == j8[0]: aus, grund = O[k], "Zeit"; break
                if k > j10[0] and ((d == 1 and O[k] <= sl) or (d == -1 and O[k] >= sl)): aus, grund = O[k], "Stop"; break
                if k > j10[0] and ((d == 1 and O[k] >= tp) or (d == -1 and O[k] <= tp)): aus, grund = O[k], "Ziel"; break
                pp = pfad(O[k], H[k], L[k], C[k]); x0 = pp[0]
                for x in pp[1:]:
                    if d == 1 and x < x0 and x <= sl: aus, grund = sl, "Stop"; break
                    if d == 1 and x > x0 and x >= tp: aus, grund = tp, "Ziel"; break
                    if d == -1 and x > x0 and x >= sl: aus, grund = sl, "Stop"; break
                    if d == -1 and x < x0 and x <= tp: aus, grund = tp, "Ziel"; break
                    x0 = x
                if aus is not None: break
            rec.update(e=e, aus=aus, grund=grund, brutto=d * (aus - e), filter_ok=P["rv"][0] <= rv <= P["rv"][1] and P["reg"][0] <= reg <= P["reg"][1])
        z.append(rec)
    return pd.DataFrame(z)

def kennz(X, kost, name):
    T = X[(X.d != 0) & (X.filter_ok == True)].copy(); T["netto"] = T.brutto - kost
    if len(T) == 0: return {"Variante": name, "Trades": 0}
    n = T.netto; usd = n * 2 * P["n"]; tage = X.tag.nunique()
    y = pd.Series(usd.values, index=T.tag).reindex(sorted(X.tag.unique()), fill_value=0.0)
    return {"Variante": name, "Handelstage": tage, "Trades": len(T), "Treffer %": round(100 * (n > 0).mean(), 1), "Ziel/Stop/Zeit": "/".join(str((T.grund == g).sum()) for g in ("Ziel", "Stop", "Zeit")),
            "brutto Pkt/Trade": round(T.brutto.mean(), 2), "netto Pkt/Trade": round(n.mean(), 2), "PF": round(n[n > 0].sum() / -n[n < 0].sum(), 2) if (n < 0).any() else np.inf,
            "netto $ (6 MNQ)": round(usd.sum()), "$/Monat": round(usd.sum() / (tage / 21)), "max. Rueckgang $": round((y.cumsum() - y.cumsum().cummax()).min()),
            "Sharpe": round(y.mean() / y.std() * np.sqrt(252), 2) if y.std() > 0 else np.nan}

if __name__ == "__main__":
    # Nutzer 26.11.: "nur auf Tick testen, bis ich wieder mein Okay gebe" -> (B) 1-Min wird NICHT ausgewertet (Funktion bleibt nur fuer spaeter).
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    dat = sorted(glob.glob("/home/user/btc/databento/MNQ_trades/*/*.parquet"))
    AT = ticks_lauf(dat); AT.to_csv("nacht/r631_ticks.csv", index=False)
    A = AT.rename(columns={"brutto_s": "brutto", "grund_s": "grund"}); A2 = AT.rename(columns={"brutto_b": "brutto", "grund_b": "grund"})
    print(f"Tick-Tage {A.tag.nunique()}: {A.tag.min().date()} .. {A.tag.max().date()}")
    R = [kennz(A, KOST, "Ziel streng, 1,74 Pkt"), kennz(A2, KOST, "Ziel Beruehrung, 1,74 Pkt"), kennz(A, 1.2, "Ziel streng, 1,2 Pkt"), kennz(A, 0.5, "Ziel streng, 0,5 Pkt")]
    for nm, v, b in (("12/2024-11/2025", "2024-11-25", "2025-12-01"), ("12/2025-11/2026", "2025-12-01", "2026-12-01")):
        R.append(kennz(A[(A.tag >= v) & (A.tag < b)], KOST, f"{nm}, 1,74 Pkt"))
    Y = A.copy(); Y["filter_ok"] = True; R.append(kennz(Y, KOST, "OHNE Filter, 1,74 Pkt"))
    R.append(kennz(A.assign(d=np.where(A.d.notna(), A.d, 0)).assign(filter_ok=A.filter_ok == False), KOST, "nur von Filtern ABGELEHNTE, 1,74 Pkt"))
    print(pd.DataFrame(R).to_string(index=False))
    T = A[(A.d != 0) & (A.filter_ok == True)].copy(); n = (T.brutto - KOST).to_numpy()
    w, ls = n[n > 0], n[n <= 0]
    print(f"\nGewinner {len(w)}: Mittel {w.mean():+.2f} Pkt | Verlierer {len(ls)}: Mittel {ls.mean():+.2f} Pkt, schlechtester {ls.min():+.2f} | "
          f"noetige Trefferquote fuer Null: {100 * -ls.mean() / (w.mean() - ls.mean()):.1f} %")
    rng = np.random.default_rng(1); bs = np.array([rng.choice(n, len(n)).sum() for _ in range(10000)])
    print(f"Bootstrap Summe netto (Pkt je Kontrakt): Mittel {n.sum():+.0f}, 90 %-Bereich {np.quantile(bs, .05):+.0f} .. {np.quantile(bs, .95):+.0f}, P(<0) {100 * (bs < 0).mean():.0f} %")
    print("Stop-Tage:", ", ".join(f"{r.tag.date()} {r.brutto - KOST:+.1f}" for r in T[T.grund == "Stop"].itertuples()))
