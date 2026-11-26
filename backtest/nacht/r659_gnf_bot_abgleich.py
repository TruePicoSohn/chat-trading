# r659: Abgleich ATAS-Bot GoldNachtBot (C#, Simulation) gegen Python-Referenz auf Gold-1-Minuten-Kerzen 2009-2026 (Mitte, auf 0,1 gerundet, aus den 5-s-Tick-Rastern).
# Schritt 1: Kerzen-CSV bauen; Schritt 2: Python-Referenz mit exakt den Bot-Regeln; Schritt 3 (nach dem C#-Lauf): Trade-fuer-Trade-Vergleich + Vergleich mit dem 5-s-Backtest.
import sys, os, subprocess, numpy as np, pandas as pd
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
CSV, FILLS = SP + "gold1m_bot.csv", SP + "gnf_fills.csv"
ts_ = lambda m: (m - 1080) % 1440

def kerzen():
    Z1 = np.load(SP + "gold5s_0912.npz"); Z2 = np.load(SP + "gold5s.npz"); t = np.concatenate([Z1["t"], Z2["t"]]); q = np.concatenate([Z1["q"], Z2["q"]])
    MO, MH, ML, MC = (q[:, 0] + q[:, 4]) / 2, (q[:, 1] + q[:, 5]) / 2, (q[:, 2] + q[:, 6]) / 2, (q[:, 3] + q[:, 7]) / 2
    k = t // 60; st = np.r_[0, np.flatnonzero(np.diff(k)) + 1]; en = np.r_[st[1:], len(k)]
    r = lambda x: np.round(x.astype(np.float64) * 10) / 10
    K = pd.DataFrame({"t": k[st] * 60, "o": r(MO[st]), "h": r(np.maximum.reduceat(MH, st)), "l": r(np.minimum.reduceat(ML, st)), "c": r(MC[en - 1])})
    K.to_csv(CSV, index=False, float_format="%.1f"); return K

def referenz(K, mind=20, schw=0.5, stopx=0.5):
    ny = pd.to_datetime(K.t.values, unit="s", utc=True).tz_convert("America/New_York")
    m = (ny.hour * 60 + ny.minute).to_numpy(); ts = ts_(m); tag = (ny + pd.Timedelta(hours=6)).tz_localize(None).normalize().to_numpy()
    o, h, l, c = K.o.values, K.h.values, K.l.values, K.c.values; n = len(K)
    grenzen = np.r_[0, np.flatnonzero(tag[1:] != tag[:-1]) + 1, n]
    atr = 0.0; ntage = 0; vC = None; out = []
    for gi in range(len(grenzen) - 1):
        a, b = grenzen[gi], grenzen[gi + 1]; d = pd.Timestamp(tag[a]); T = ts[a:b]
        # Signal mit ATR/Anzahl VOR diesem Tag
        nacht = np.flatnonzero((T >= ts_(1200)) & (T < ts_(500)))
        sig = np.flatnonzero(m[a:b] == 499)
        if len(nacht) and len(sig) and ntage >= mind and d.weekday() < 5 and atr > 0 and a + sig[0] + 1 < b:
            i8 = a + sig[0]; r = c[i8] - o[a + nacht[0]]
            if abs(r) > schw * atr:
                sd = 1 if r > 0 else -1; e = i8 + 1; ein = o[e]; st = np.round((ein - sd * stopx * atr) / 0.1) * 0.1
                aus, grund = None, None; eps = 1e-6; j = e
                while j < n:
                    if j >= b:                                                          # Sitzung zu Ende ohne Ausstieg -> erste Kerze der naechsten Sitzung
                        aus, grund = o[j], "Sitzungswechsel"; break
                    if j > e and (o[j] <= st + eps if sd > 0 else o[j] >= st - eps): aus, grund = o[j], "Stop (Luecke)"; break
                    if j > e and ts[j] >= ts_(985): aus, grund = o[j], "Zeit (spaet)"; break
                    if (l[j] <= st + eps if sd > 0 else h[j] >= st - eps): aus, grund = st, "Stop"; break
                    if m[j] == 984:
                        if j + 1 < n:
                            jj = j + 1
                            aus, grund = (o[jj], "Stop (Luecke)") if (o[jj] <= st + eps if sd > 0 else o[jj] >= st - eps) else (o[jj], "Zeit")
                        break
                    j += 1
                if aus is not None: out.append((d.date(), sd, ein, st, aus, grund, sd * (aus - ein)))
        # Tag fuer die ATR abschliessen (nach dem Signal: ATR des Tages gilt erst ab Folgetag)
        vor = T < ts_(1015)
        if vor.any() and (~vor).any():
            H, L, C = h[a:b][vor].max(), l[a:b][vor].min(), c[a:b][vor][-1]
            tr = (H - L) if vC is None else max(H - L, abs(H - vC), abs(L - vC))
            atr = tr if ntage == 0 else atr + (tr - atr) / 20; ntage += 1; vC = C
    return pd.DataFrame(out, columns=["tag", "richtung", "ein", "stop", "aus", "grund", "pnl"])

def bot_trades():
    F = pd.read_csv(FILLS); F["t"] = pd.to_datetime(F.t_utc); z = []; offen = None
    for rw in F.itertuples():
        if rw.kommentar == "GNF Einstieg": offen = rw; continue
        if offen is not None and rw.pos_nach == 0:
            ny = offen.t.tz_localize("UTC").tz_convert("America/New_York"); d = (ny + pd.Timedelta(hours=6)).date(); sd = 1 if offen.richtung == "Kauf" else -1
            z.append((d, sd, offen.preis, rw.preis, rw.kommentar, sd * (rw.preis - offen.preis))); offen = None
    return pd.DataFrame(z, columns=["tag", "richtung", "ein", "aus", "grund", "pnl"])

if __name__ == "__main__":
    K = kerzen() if not os.path.exists(CSV) else pd.read_csv(CSV)
    print(f"1-Min-Kerzen {len(K):,}: {pd.to_datetime(K.t.iloc[0], unit='s')} .. {pd.to_datetime(K.t.iloc[-1], unit='s')}", flush=True)
    R = referenz(K); R.to_csv(SP + "gnf_referenz.csv", index=False)
    pf = lambda x: x[x > 0].sum() / -x[x < 0].sum()
    print(f"Python-Referenz 1 Min: {len(R)} Trades, Treffer {100 * (R.pnl > 0).mean():.0f} %, PF brutto {pf(R.pnl.values):.2f}, mit 0,42 $/oz {pf(R.pnl.values - 0.42):.2f}", flush=True)
    if len(sys.argv) > 1 and sys.argv[1] == "vergleich":
        B = bot_trades(); M = R.merge(B, on="tag", how="outer", suffixes=("_py", "_bot"), indicator=True)
        beide = M[M._merge == "both"]
        print(f"\nC#-Bot (Simulation): {len(B)} Trades | nur Python {(M._merge == 'left_only').sum()} | nur Bot {(M._merge == 'right_only').sum()} | beide {len(beide)}")
        print(f"  gleiche Richtung {(beide.richtung_py == beide.richtung_bot).mean() * 100:.1f} %, Einstieg gleich {(abs(beide.ein_py - beide.ein_bot) < 1e-6).mean() * 100:.1f} %, "
              f"Ausstieg |Diff| <= 0,1: {(abs(beide.aus_py - beide.aus_bot) <= 0.1 + 1e-9).mean() * 100:.1f} %, max |Diff| {abs(beide.aus_py - beide.aus_bot).max():.2f}")
        print(f"  Bot PF brutto {pf(B.pnl.values):.2f}, mit 0,42 $/oz {pf(B.pnl.values - 0.42):.2f}; Summe Bot {B.pnl.sum():+.1f} vs. Python {R.pnl.sum():+.1f} $/oz")
        print("  Abweichungen (bis 10):"); print(M[(M._merge != "both") | (abs(M.aus_py - M.aus_bot) > 0.1 + 1e-9)].head(10).to_string(index=False))
        G = pd.read_csv("nacht/r656_gold_trades.csv"); G = G[G.strat == "GNF"]; G["tag"] = (pd.Timestamp("2000-01-01") + pd.to_timedelta(G.tag, unit="D")).dt.date
        V = R.merge(G, on="tag", how="outer", indicator=True)
        print(f"\n1-Min-Referenz vs. 5-s-Backtest (r651/r656): beide {(V._merge == 'both').sum()}, nur 1 Min {(V._merge == 'left_only').sum()}, nur 5 s {(V._merge == 'right_only').sum()}; "
              f"5-s PF (0,42) {pf(G.pnl_hist.values):.2f}")
