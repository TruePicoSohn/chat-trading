# Runde 122: Nutzer-Pine "MNQ 15m NY Open ORB" 1:1 in Python nachgebaut (TradingView-Logik auf dem 1m-Chart), Jahr 2026.
# ORB = Hoch/Tief 09:30-09:45 NY (1m-Kerzen), Handel 09:45-16:00, Einstieg bei 1m-SCHLUSS ueber/unter ORB (process_orders_on_close:
# Fuellung zum Schlusskurs + 2 Ticks Schlupf), 8 Kontrakte fest, TP 20 Pkt (Limit), SL 20 Pkt (Stop, 2 Ticks Schlupf),
# Trailing: aktiv ab 1,5 Pkt Gewinn, Abstand 1 Pkt (Stop, 2 Ticks Schlupf). Gebuehr 1,20 $ je Kontrakt und Seite.
# Kerzenweg wie im TradingView-Broker-Emulator: Eroeffnung naeher am Hoch -> O-H-L-C, sonst O-L-H-C.
# Schluss aller Positionen zum Schluss der ersten Kerze ausserhalb der Handelszeit (16:00-Kerze). Neuer Tag = Mitternacht NY.
# Mehrere Trades je Tag: nach Ausstieg neuer Einstieg beim naechsten Kerzenschluss ausserhalb der ORB (auch in derselben Kerze).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
def lauf(d, orb=(570, 585), handel=(585, 960), ein_je_tag=False, K=8, tp=20.0, sl=20.0, akt=1.5, off=1.0, slip=2, fee=1.20, trail=True, pfad="tv", sig_tf=1):
    tick, pv = 0.25, 2.0
    ny = pd.to_datetime(d.t.to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
    nm = (ny.hour * 60 + ny.minute).to_numpy(); tagny = ny.strftime("%Y-%m-%d").to_numpy()
    o, h, l, c = (d[x].to_numpy() for x in "ohlc")
    trades = []; oH = oL = np.nan; locked = False; done = False; pos = 0; e = best = 0.0; aktiv = False; t_ein = None; prev_in_orb = False; prev_in_tr = False
    for i in range(len(d)):
        if i == 0 or tagny[i] != tagny[i - 1]: oH = oL = np.nan; locked = False; done = False
        in_orb = orb[0] <= nm[i] < orb[1]; in_tr = handel[0] <= nm[i] < handel[1]
        # 1) offene Position innerhalb der Kerze abwickeln
        if pos:
            weg = ([o[i], h[i], l[i], c[i]] if abs(o[i] - h[i]) < abs(o[i] - l[i]) else [o[i], l[i], h[i], c[i]]) if pfad == "tv" else ([o[i], l[i], h[i], c[i]] if pos == 1 else [o[i], h[i], l[i], c[i]]) if pfad == "schlecht" else ([o[i], h[i], l[i], c[i]] if pos == 1 else [o[i], l[i], h[i], c[i]])
            aus = None; p0 = weg[0]
            # Luecke zur Eroeffnung
            stp = max(e - sl, best - off) if (aktiv and pos == 1) else (e - sl if pos == 1 else (min(e + sl, best + off) if aktiv else e + sl))
            if (pos == 1 and o[i] <= stp) or (pos == -1 and o[i] >= stp): aus = (o[i] - pos * slip * tick, "SL/Trail Luecke")
            elif (pos == 1 and o[i] >= e + tp) or (pos == -1 and o[i] <= e - tp): aus = (o[i], "TP Luecke")
            for p1 in weg[1:]:
                if aus: break
                if pos * (p1 - p0) > 0:   # Bewegung in Gewinnrichtung
                    if pos * (p1 - e) >= tp: aus = (e + pos * tp, "TP"); break
                    if trail:
                        if not aktiv and pos * (p1 - e) >= akt: aktiv = True; best = p1
                        elif aktiv: best = max(best, p1) if pos == 1 else min(best, p1)
                else:
                    stp = (max(e - sl, best - off) if aktiv else e - sl) if pos == 1 else (min(e + sl, best + off) if aktiv else e + sl)
                    if pos * (p1 - stp) <= 0: aus = (stp - pos * slip * tick, "Trail" if aktiv and stp != (e - pos * sl) else "SL"); break
                p0 = p1
            if aus:
                trades.append((t_ein, d.t.iat[i], pos, e, aus[0], aus[1])); pos = 0
        # 2) Script bei Kerzenschluss
        if in_orb: oH = h[i] if np.isnan(oH) else max(oH, h[i]); oL = l[i] if np.isnan(oL) else min(oL, l[i])
        if (not in_orb) and prev_in_orb and not np.isnan(oH): locked = True
        if locked and in_tr and pos == 0 and not (ein_je_tag and done) and nm[i] % sig_tf == sig_tf - 1:
            if c[i] > oH: pos = 1
            elif c[i] < oL: pos = -1
            if pos: e = c[i] + pos * slip * tick; best = e; aktiv = False; t_ein = d.t.iat[i]; done = True
        if pos and (not in_tr) and prev_in_tr:
            trades.append((t_ein, d.t.iat[i], pos, e, c[i] - pos * slip * tick, "16:00 Schluss")); pos = 0
        prev_in_orb = in_orb; prev_in_tr = in_tr
    T = pd.DataFrame(trades, columns=["t_ein", "t_aus", "dir", "ein", "aus", "grund"])
    T["pkt"] = (T.aus - T.ein) * T.dir; T["usd"] = T.pkt * pv * K - 2 * fee * K
    T["tag"] = pd.to_datetime(T.t_ein, unit="s", utc=True).dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d"); return T
def bericht(T, name):
    u = T.usd.to_numpy(); eq = u.cumsum(); dd = (eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()
    pf = u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.inf
    print(f"\n== {name}: {len(T)} Trades an {T.tag.nunique()} Tagen (Ø {len(T) / max(1, T.tag.nunique()):.1f}/Tag) | Treffer {np.mean(u > 0):.0%} | Netto {u.sum():+,.0f} $ | PF {pf:.2f} | max. Drawdown {dd:,.0f} $"
          f" | Ø Gewinner {u[u > 0].mean():+.0f} $ Ø Verlierer {u[u < 0].mean():+.0f} $")
    print("   Ausstiege: " + ", ".join(f"{k} {v}" for k, v in T.grund.value_counts().items()))
    m = T.assign(mon=T.tag.str[:7]).groupby("mon").usd.agg(["size", "sum"])
    print("   Monate: " + " | ".join(f"{k}: {int(r['size'])} Tr {r['sum']:+,.0f} $" for k, r in m.iterrows()))
if __name__ == "__main__":
    d = pd.read_parquet("daten/m1_MNQ.parquet") if False else None
    import bib; d, S, ctx = bib.signale("MNQ"); d = d[d.t >= pd.Timestamp("2026-01-01", tz="America/New_York").timestamp()].reset_index(drop=True)
    print("Daten:", pd.to_datetime(d.t.iat[0], unit="s", utc=True).tz_convert("America/New_York"), "bis", pd.to_datetime(d.t.iat[-1], unit="s", utc=True).tz_convert("America/New_York"))
    T = lauf(d, ein_je_tag=False); bericht(T, "Nutzer-Pine 1:1, MEHRERE Trades je Tag (ORB 09:30-09:45)"); T.to_csv("nacht/r122_trades_mehrere.csv", index=False)
    bericht(lauf(d, ein_je_tag=True), "Vergleich: nur 1 Trade je Tag (Original-Einstellung)")
    bericht(lauf(d, ein_je_tag=False, trail=False), "Vergleich: mehrere Trades, OHNE Trailing (nur TP/SL 20)")
    bericht(lauf(d, orb=(555, 570), handel=(570, 960), ein_je_tag=False), "Vergleich: mehrere Trades, Box 09:15-09:30")
