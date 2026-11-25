# r600: Pruefung des Pine-Codes pine/kern-bot-mnq-eroeffnung-vortag.pine - die Pine-Logik Kerze fuer Kerze in Python nachgebaut (1-Min-Kerzen AUS TICKS,
# daten/tick_1m_db.parquet; nur 2 Jahre Ticks). Ausfuehrung wie TradingView-Broker-Emulator: Markt zur naechsten Eroeffnung, Stop-Einstieg am Stop (oder Eroeffnung, wenn
# darueber eroeffnet), 1 Tick Schlupf auf Markt/Stop, Ziel als Limit, Pfad O -> naeheres Extrem -> anderes -> C; Kosten streng (1,24 Pkt Kommission + Schlupf).
# Vergleich: (1) beide Bots unabhaengig (wie r599) <-> Tick-Trades aus r599; (2) "nur eine Position" (Pine-Voreinstellung); (3) zusaetzlich Tageslimit 900 $.
import sys, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
TK = 0.25; KOM = 1.24
K = pd.read_parquet("daten/tick_1m_db.parquet")
ny = pd.to_datetime(K.t, unit="s", utc=True).dt.tz_convert("America/New_York")
K["mi"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); K["tag"] = ((ny.dt.tz_localize(None).dt.normalize() - pd.Timestamp("2000-01-01")) // pd.Timedelta("1D")).to_numpy()
O, H, L, C = (K[c + "_adj"].to_numpy() for c in "ohlc"); MI = K.mi.to_numpy(); TAG = K.tag.to_numpy(); WT = ny.dt.weekday.to_numpy()

def pfad(o, h, l, c):
    return (o, l, h, c) if o - l <= h - o else (o, h, l, c)

def ausstieg(j_ein, e, d, sl, tp, j_ende, pfad_ein=None):
    """Ab Kerze j_ein (Einstieg in dieser Kerze). pfad_ein = Pfad der Einstiegskerze AB dem Fuellpunkt (Stop-Einstieg mitten in der Kerze), sonst normaler Pfad ab O.
       Rueckgabe (Pkt vor Kommission, Ausstiegs-Kerze)."""
    for k in range(j_ein, j_ende + 1):
        if k == j_ende: return (O[k] - d * TK - e) * d, k                                        # Zeitausstieg 15:55-Eroeffnung (Markt, 1 Tick Schlupf)
        if k == j_ein and pfad_ein is not None: pp = pfad_ein
        else:
            pp = pfad(O[k], H[k], L[k], C[k])
            if k > j_ein:                                                                         # Eroeffnung schon jenseits von Stop/Ziel
                if (d == 1 and O[k] <= sl) or (d == -1 and O[k] >= sl): return (O[k] - d * TK - e) * d, k
                if not np.isnan(tp) and ((d == 1 and O[k] >= tp) or (d == -1 and O[k] <= tp)): return (O[k] - e) * d, k
        a = pp[0]
        for b in pp[1:]:
            if d == 1:
                if b < a and b <= sl: return (sl - TK - e), k
                if not np.isnan(tp) and b > a and b >= tp: return (tp - e), k
            else:
                if b > a and b >= sl: return (e - sl - TK), k
                if not np.isnan(tp) and b < a and b <= tp: return (e - tp), k
            a = b
    return np.nan, j_ende

def kandidaten():
    """Je Tag Signale von A und B wie im Pine-Code; jeder Trade unabhaengig ausgefuehrt (Ein-/Ausstiegs-Kerze fuer spaetere Ueberlappungs-Regel)."""
    tr = []; spannen = []; vor = None
    u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]
    for tag, a, b in zip(u, st, en):
        ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]
        atr = np.mean(spannen[-14:]) if len(spannen) >= 14 else np.nan
        if len(r) and WT[a] < 5 and np.isfinite(atr) and vor is not None:
            idx = {int(MI[k]): int(k) for k in ii}; j955 = idx.get(955); ende = j955 if j955 is not None else int(r[-1])
            # A: Schluss 09:44 vs Eroeffnung 09:30
            j930, j944 = idx.get(570), idx.get(584)
            if j930 is not None and j944 is not None and j944 + 1 < b:
                mv = C[j944] - O[j930]
                if abs(mv) > 0.15 * atr:
                    d = int(np.sign(mv)); R = 0.25 * atr
                    if 4 <= R <= 150:
                        sl = C[j944] - d * R; tp = C[j944] + d * 2 * R; e = O[j944 + 1] + d * TK
                        p, kx = ausstieg(j944 + 1, e, d, sl, tp, ende)
                        tr.append(dict(tag=tag, bot="A", d=d, j_ein=j944 + 1, j_aus=kx, pkt=p - KOM))
            # B: erste Beruehrung 09:30-14:59; vorher (09:29-Schluss) schon jenseits -> nicht
            j929 = idx.get(569); fen = ii[(MI[ii] >= 570) & (MI[ii] < 900)]; RB = min(max(0.3 * atr, 4), 150)
            for lv, d in ((vor[0], 1), (vor[1], -1)):
                if j929 is not None and ((d == 1 and C[j929] >= lv) or (d == -1 and C[j929] <= lv)): continue
                hit = fen[H[fen] >= lv] if d == 1 else fen[L[fen] <= lv]
                if len(hit) == 0: continue
                k = int(hit[0]); stp_e = lv + d * TK
                if (d == 1 and H[k] < stp_e) or (d == -1 and L[k] > stp_e): continue                # beruehrt, aber kein Ausbruch -> heute nicht
                pp = pfad(O[k], H[k], L[k], C[k])
                if (d == 1 and O[k] >= stp_e) or (d == -1 and O[k] <= stp_e): e0 = O[k]; pe = list(pp)          # ueber dem Stop eroeffnet -> Fill zur Eroeffnung
                else:
                    e0 = stp_e; q = next(q for q in range(1, 4) if (d == 1 and pp[q] >= stp_e) or (d == -1 and pp[q] <= stp_e))
                    pe = [stp_e] + list(pp[q:])                                                  # Pfad AB dem Fuellpunkt
                e = e0 + d * TK; sl = stp_e - d * RB; tp = stp_e + d * 2 * RB
                p, kx = ausstieg(k, e, d, sl, tp, ende, pfad_ein=pe)
                tr.append(dict(tag=tag, bot="B", d=d, j_ein=k, j_aus=kx, pkt=p - KOM))
        if len(r): spannen.append(H[r].max() - L[r].min()); vor = (H[r].max(), L[r].min())
    return pd.DataFrame(tr).dropna()

def mit_regeln(T, eine_pos, limit_usd, qty=3):
    """Pine-Regeln: nur eine Position (bzw. keine Gegenrichtung), Tageslimit (vereinfacht: nach geschlossenen Trades des Tages)."""
    aus = []
    for tag, G in T.sort_values(["tag", "j_ein"]).groupby("tag"):
        offen = []; tag_pnl = 0.0; gesperrt = False
        for r in G.itertuples():
            offen = [o for o in offen if o.j_aus > r.j_ein]
            if gesperrt: continue
            if eine_pos and offen: continue
            if (not eine_pos) and any(o.d != r.d for o in offen): continue
            aus.append(r); offen.append(r); tag_pnl += r.pkt * 2 * qty
            if limit_usd > 0 and tag_pnl <= -limit_usd: gesperrt = True
    return pd.DataFrame(aus)

if __name__ == "__main__":
    pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9); pd.set_option("display.width", 220)
    T = kandidaten()
    print("NACHBAU der Pine-Logik (1-Min-Kerzen aus Ticks, unabhaengig) vs. r599 Tick-Ausfuehrung:")
    for bot, f in (("A", "nacht/r599_trades_A.csv"), ("B", "nacht/r599_trades_B.csv")):
        X = T[T.bot == bot]; Y = pd.read_csv(f); gem = len(set(X.tag) & set(Y.tag))
        print(f"  {bot}: Pine-Nachbau {len(X)} Trades, PF {pf(X.pkt.values):.2f}, {X.pkt.mean():+.2f} Pkt/Trade | r599 Ticks {len(Y)} Trades, PF {pf(Y.pkt.values):.2f}, "
              f"{Y.pkt.mean():+.2f} Pkt/Trade | gleiche Tage {gem}")
    monat = lambda X: (pd.Timestamp("2000-01-01") + pd.to_timedelta(X.tag, unit="D")).dt.strftime("%Y-%m")
    zeilen = []
    for nm, X in (("unabhaengig (wie Backtest)", T), ("nur eine Position (Pine-Standard)", mit_regeln(T, True, 0)),
                  ("nur eine Position + Tageslimit 900 $", mit_regeln(T, True, 900)), ("gleiche Richtung erlaubt + Tageslimit 900 $", mit_regeln(T, False, 900))):
        m = (X.pkt * 2 * 3).groupby(monat(X)).sum(); y = (X.pkt * 2 * 3).groupby(X.tag).sum()
        zeilen.append({"Variante (3 MNQ je Bot)": nm, "Trades": len(X), "PF": round(pf(X.pkt.values), 2), "Monat Mittel $": round(m.sum() / 24), "Monat Median $": round(m.median()),
                       "schlechtester Monat $": round(m.min()), "Monate positiv %": round(100 * (m > 0).mean()),
                       "max. Rueckgang $": round((y.cumsum() - y.cumsum().cummax()).min()), "schlechtester Tag $": round(y.min())})
    R = pd.DataFrame(zeilen); print(); print(R.to_string(index=False)); R.to_csv("nacht/r600_pine_nachbau.csv", index=False)
