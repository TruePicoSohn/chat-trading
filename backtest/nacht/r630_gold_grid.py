# r630: Gold-Grid-Bot des Nutzers testen (Beschreibung 26.11.: EMA150 + RSI5-Ruecksetzer, Grid 1,50 $, max. 2 Stufen je Seite, Ziel Durchschnitt + 2,00 $, 0,01 Lot je Stufe,
# Multiplikator 1,0, Long- und Short-Stapel gleichzeitig (Hedging), kein Stop je Position, Equity-Boden 8.000 $ bei 10.000 $ Konto). XAUUSD 1 Min.
# Daten: HistData XAUUSD TICKS (Bid/Ask je Tick, kostenlos) 2021-01..2026-11 -> echter Spread. Zeit HistData = EST ohne Sommerzeit (UTC-5).
# Umsetzung (wie ein typischer MT5-EA): Signal auf geschlossener 1-Min-Kerze (Bid-Schluss, EMA150, RSI5 nach Wilder), Einstieg beim ersten Tick der neuen Kerze
# (Long zum Ask, Short zum Bid), nur wenn die Seite leer ist. Grid: jeder Tick, wenn Kurs um >= Schritt gegen den LETZTEN Einstieg laeuft -> neue Stufe.
# Ausstieg: Long-Stapel ganz, wenn Bid >= Durchschnitt + Ziel; Short-Stapel, wenn Ask <= Durchschnitt - Ziel. 0,01 Lot = 1 Unze (100-Unzen-Kontrakt).
# Kosten: Spread aus den Daten + Kommission 0,06 $ je Unze und Rundturn (Rohspread-Konto, Annahme) + Swap (Annahme: Long -5 %/Jahr, Short -1 %/Jahr vom Kurswert, je Kalendertag).
# Equity-Boden: Equity <= Boden -> alles schliessen. Hauptrechnung: danach neues 10.000-$-Konto (zaehlt die "Totalverluste" von je ~2.000 $).
import sys, glob, os, zipfile, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, numba
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/xau/"

def lade_monat(zf):
    npz = zf.replace(".zip", ".npz")
    if os.path.exists(npz): d = np.load(npz); return d["ts"], d["bid"], d["ask"]
    with zipfile.ZipFile(zf) as z:
        n = [x for x in z.namelist() if x.endswith(".csv")][0]
        df = pd.read_csv(z.open(n), header=None, names=["dt", "bid", "ask", "v"], dtype={"dt": "S18"}, engine="c")
    d = (np.frombuffer(df.dt.values.astype("S18").tobytes(), dtype=np.uint8).reshape(-1, 18).astype(np.int64) - 48)   # feste Breite "JJJJMMTT HHMMSSmmm"
    num = lambda a, b: sum(d[:, k] * 10 ** (b - 1 - k) for k in range(a, b))
    key = num(0, 8); uk, inv = np.unique(key, return_inverse=True)
    tage = pd.to_datetime(uk.astype(str), format="%Y%m%d").values.astype("datetime64[D]").astype(np.int64)
    sek = num(9, 11) * 3600 + (d[:, 11] * 10 + d[:, 12]) * 60 + d[:, 13] * 10 + d[:, 14]
    ms = d[:, 15] * 100 + d[:, 16] * 10 + d[:, 17]
    ts = (tage[inv] * 86400 + sek) * 1000 + ms + 5 * 3600 * 1000                                     # EST (ohne Sommerzeit) -> UTC (ms)
    bid = df.bid.to_numpy(np.float64); ask = df.ask.to_numpy(np.float64); ok = (ask >= bid) & (bid > 0)
    ts, bid, ask = ts[ok], bid[ok], ask[ok]; o = np.argsort(ts, kind="stable"); ts, bid, ask = ts[o], bid[o], ask[o]
    np.savez(npz, ts=ts, bid=bid.astype(np.float32), ask=ask.astype(np.float32)); return ts, bid.astype(np.float32), ask.astype(np.float32)

def lade_alles():
    T, B, A = [], [], []
    for zf in sorted(glob.glob(SP + "zip/xauusd_*.zip")):
        ts, bid, ask = lade_monat(zf); T.append(ts); B.append(bid); A.append(ask)
    return np.concatenate(T), np.concatenate(B), np.concatenate(A)

@numba.njit
def indikatoren(close, n_ema, n_rsi):
    ema = np.empty_like(close); rsi = np.full_like(close, np.nan); a = 2.0 / (n_ema + 1); ema[0] = close[0]
    for i in range(1, len(close)): ema[i] = ema[i - 1] + a * (close[i] - ema[i - 1])
    ag = 0.0; al = 0.0
    for i in range(1, len(close)):
        ch = close[i] - close[i - 1]; g = ch if ch > 0 else 0.0; l = -ch if ch < 0 else 0.0
        if i <= n_rsi:
            ag += g / n_rsi; al += l / n_rsi
            if i == n_rsi: rsi[i] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
        else:
            ag = (ag * (n_rsi - 1) + g) / n_rsi; al = (al * (n_rsi - 1) + l) / n_rsi; rsi[i] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    return ema, rsi

@numba.njit
def simuliere(ts, bid, ask, neu_bar, sigL, sigS, start_ms, konto, boden, lot_oz, mult, schritt, ziel, max_st, kap_oz, komm, swapL, swapS, long_an, short_an, neustart):
    # Rueckgabe: Stapel-Log (Zeit, Seite, Stufen, Unzen, Gewinn $, Dauer s), Tages-Equity, Boden-Ereignisse
    n = len(ts); LOG = np.zeros((2_000_000, 6)); nl = 0; TAGE = np.zeros((4000, 7)); nt = 0; BOD = np.zeros((1000, 3)); nb = 0
    bal = konto; Ln = 0; Loz = 0.0; Lcost = 0.0; Llast = 0.0; Lt0 = 0; Sn = 0; Soz = 0.0; Scost = 0.0; Slast = 0.0; St0 = 0
    tag_alt = -1; aus = False; mineq = konto; maxLoz = 0.0; maxSoz = 0.0; swap_sum = 0.0; real_sum = 0.0; n_res = 0
    for i in range(n):
        if ts[i] < start_ms: continue
        b = bid[i]; a = ask[i]; tag = (ts[i] - 22 * 3600 * 1000) // 86400000            # Handelstag wechselt 17:00 EST = 22:00 UTC
        if tag != tag_alt:
            if tag_alt >= 0:
                tage_x = tag - tag_alt
                sw = tage_x * (swapL / 365.0 * b * Loz + swapS / 365.0 * a * Soz); bal -= sw; swap_sum += sw
                if nt < 4000:
                    TAGE[nt, 0] = tag_alt; TAGE[nt, 1] = bal + (Loz * b - Lcost) + (Scost - Soz * a); TAGE[nt, 2] = bal; TAGE[nt, 3] = mineq
                    TAGE[nt, 4] = swap_sum; TAGE[nt, 5] = real_sum; TAGE[nt, 6] = n_res; nt += 1
            tag_alt = tag; mineq = 1e18
        if aus: continue
        # Ausstiege
        if Ln > 0 and b >= Lcost / Loz + ziel:
            g = Loz * b - Lcost - komm * Loz; bal += g; real_sum += g; LOG[nl, 0] = ts[i]; LOG[nl, 1] = 1; LOG[nl, 2] = Ln; LOG[nl, 3] = Loz; LOG[nl, 4] = g; LOG[nl, 5] = (ts[i] - Lt0) / 1000; nl += 1
            Ln = 0; Loz = 0.0; Lcost = 0.0
        if Sn > 0 and a <= Scost / Soz - ziel:
            g = Scost - Soz * a - komm * Soz; bal += g; real_sum += g; LOG[nl, 0] = ts[i]; LOG[nl, 1] = -1; LOG[nl, 2] = Sn; LOG[nl, 3] = Soz; LOG[nl, 4] = g; LOG[nl, 5] = (ts[i] - St0) / 1000; nl += 1
            Sn = 0; Soz = 0.0; Scost = 0.0
        # Grid-Stufen
        if Ln > 0 and Ln < max_st and a <= Llast - schritt:
            q = lot_oz * mult ** Ln
            if Loz + Soz + q <= kap_oz + 1e-9: Ln += 1; Loz += q; Lcost += q * a; Llast = a
        if Sn > 0 and Sn < max_st and b >= Slast + schritt:
            q = lot_oz * mult ** Sn
            if Loz + Soz + q <= kap_oz + 1e-9: Sn += 1; Soz += q; Scost += q * b; Slast = b
        # Ersteinstieg beim ersten Tick einer neuen Kerze (Signal der vorigen Kerze)
        k = neu_bar[i]
        if k > 0:
            if long_an and Ln == 0 and sigL[k - 1] and Loz + Soz + lot_oz <= kap_oz + 1e-9: Ln = 1; Loz = lot_oz; Lcost = lot_oz * a; Llast = a; Lt0 = ts[i]
            if short_an and Sn == 0 and sigS[k - 1] and Loz + Soz + lot_oz <= kap_oz + 1e-9: Sn = 1; Soz = lot_oz; Scost = lot_oz * b; Slast = b; St0 = ts[i]
        if Loz > maxLoz: maxLoz = Loz
        if Soz > maxSoz: maxSoz = Soz
        eq = bal + (Loz * b - Lcost) + (Scost - Soz * a)
        if eq < mineq: mineq = eq
        if eq <= boden:
            g = (Loz * b - Lcost) + (Scost - Soz * a) - komm * (Loz + Soz); bal += g; real_sum += g; n_res += 1
            BOD[nb, 0] = ts[i]; BOD[nb, 1] = bal; BOD[nb, 2] = g; nb += 1
            LOG[nl, 0] = ts[i]; LOG[nl, 1] = 0; LOG[nl, 2] = Ln + Sn; LOG[nl, 3] = Loz + Soz; LOG[nl, 4] = g; LOG[nl, 5] = 0; nl += 1
            Ln = 0; Loz = 0.0; Lcost = 0.0; Sn = 0; Soz = 0.0; Scost = 0.0
            if neustart: bal = konto
            else: aus = True
    return LOG[:nl], TAGE[:nt], BOD[:nb], bal, maxLoz, maxSoz

def vorbereiten(ts, bid, n_ema=150, n_rsi=5, rsi_l=45.0, rsi_s=55.0):
    m = ts // 60000; neu = np.r_[True, m[1:] != m[:-1]]; st = np.flatnonzero(neu); en = np.r_[st[1:], len(ts)] - 1
    close = bid[en].astype(np.float64); ema, rsi = indikatoren(close, n_ema, n_rsi)
    sigL = (close > ema) & (rsi <= rsi_l); sigS = (close < ema) & (rsi >= rsi_s); sigL[:n_ema] = False; sigS[:n_ema] = False
    neu_bar = np.zeros(len(ts), np.int64); neu_bar[st] = np.arange(len(st))                       # Index der neuen Kerze (0 = erste, kein Signal davor)
    return neu_bar, sigL, sigS

STD = dict(konto=10000.0, boden=8000.0, lot_oz=1.0, mult=1.0, schritt=1.5, ziel=2.0, max_st=2, kap_oz=100.0, komm=0.06, swapL=0.05, swapS=0.01, long_an=True, short_an=True, neustart=True)

def lauf(ts, bid, ask, prep, start="2021-01-04", **kw):
    P = dict(STD, **kw); s0 = int(pd.Timestamp(start).timestamp() * 1000)
    return simuliere(ts, bid, ask, prep[0], prep[1], prep[2], s0, P["konto"], P["boden"], P["lot_oz"], P["mult"], P["schritt"], P["ziel"], P["max_st"], P["kap_oz"],
                     P["komm"], P["swapL"], P["swapS"], P["long_an"], P["short_an"], P["neustart"])

def bericht(name, res, j0=2021, j1=2026):
    LOG, TAGE, BOD, bal, mxL, mxS = res
    L = pd.DataFrame(LOG, columns=["ts", "seite", "stufen", "oz", "usd", "dauer_s"]); L["jahr"] = pd.to_datetime(L.ts, unit="ms").dt.year
    T = pd.DataFrame(TAGE, columns=["tag", "equity", "bal", "mineq", "swap", "real", "resets"]); T["datum"] = pd.to_datetime(T.tag * 86400 + 22 * 3600, unit="s")
    T["netto"] = T.real - T.swap; T["jahr"] = T.datum.dt.year
    st = L[L.seite != 0]; bo = L[L.seite == 0]
    z = {"Variante": name, "Stapel": len(st), "Gewinn-Stapel %": round(100 * (st.usd > 0).mean(), 1), "Ø Stapel $": round(st.usd.mean(), 2),
         "Stapel-Gewinne $": round(st.usd.sum()), "Boden getroffen": len(bo), "Boden-Verluste $": round(bo.usd.sum()), "Swap $": round(-T.swap.iloc[-1]) if len(T) else 0,
         "NETTO $": round(T.netto.iloc[-1]) if len(T) else 0, "max. Unzen L/S": f"{mxL:.0f}/{mxS:.0f}"}
    J = T.groupby("jahr").agg(netto_ende=("netto", "last"), resets=("resets", "last"), min_eq=("mineq", "min"))
    J["netto_jahr $"] = J.netto_ende.diff().fillna(J.netto_ende); J["Boden im Jahr"] = J.resets.diff().fillna(J.resets).astype(int)
    return z, L, T, J[["netto_jahr $", "Boden im Jahr", "min_eq"]].round(0)

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    ts, bid, ask = lade_alles(); prep = vorbereiten(ts, bid)
    sp = (ask - bid); print(f"Ticks {len(ts):,}: {pd.to_datetime(ts[0], unit='ms')} .. {pd.to_datetime(ts[-1], unit='ms')}; Spread Median {np.median(sp):.3f} $, Mittel {sp.mean():.3f} $", flush=True)
    for j in range(2021, 2027):
        mk = (ts >= pd.Timestamp(f"{j}-01-01").value // 10**6) & (ts < pd.Timestamp(f"{j + 1}-01-01").value // 10**6)
        if mk.any(): print(f"  {j}: Spread Median {np.median(sp[mk]):.3f} $, Kurs {bid[mk][0]:.0f} -> {bid[mk][-1]:.0f}, Ticks {mk.sum():,}", flush=True)
    R = []
    z, L, T, J = bericht("Standard (Boden -> neues 10k-Konto)", lauf(ts, bid, ask, prep)); R.append(z)
    T.to_csv("nacht/r630_tage_standard.csv", index=False); print("\nStandard je Jahr:\n" + J.to_string())
    st = L[L.seite != 0]
    jahre = (T.datum.iloc[-1] - T.datum.iloc[0]).days / 365.25
    print(f"Stapel: {len(st)} ({len(st) / jahre:.0f} je Jahr), Dauer Median {st.dauer_s.median() / 60:.0f} Min, 95 % {st.dauer_s.quantile(.95) / 3600:.1f} h, "
          f"max {st.dauer_s.max() / 86400:.0f} Tage; 2 Stufen benutzt in {100 * (st.stufen >= 2).mean():.0f} % der Stapel")
    L["auf_h"] = L.dauer_s / 3600; lang = L[L.seite != 0].sort_values("auf_h", ascending=False).head(8)
    print("Laengste Stapel (Schliesszeit, Seite, Stufen, Gewinn $, offen Tage):")
    for d in lang.itertuples(): print(f"  {pd.to_datetime(d.ts, unit='ms'):%Y-%m-%d}  {'Long ' if d.seite > 0 else 'Short'}  {d.stufen:.0f}  {d.usd:+.2f}  {d.auf_h / 24:.0f}")
    for d in L[L.seite == 0].itertuples(): print(f"  BODEN {pd.to_datetime(d.ts, unit='ms')}: Verlust beim Schliessen {d.usd:,.0f} $ ({d.oz:.0f} Unzen)")
    VAR = [("ohne Swap", dict(swapL=0.0, swapS=0.0)), ("Kosten +0,20 $ je Unze", dict(komm=0.26)), ("max. 3 Stufen", dict(max_st=3)), ("nur Long", dict(short_an=False)),
           ("nur Short", dict(long_an=False)), ("Martingale x2, 3 Stufen", dict(mult=2.0, max_st=3)), ("Lot 0,10 (10 Unzen)", dict(lot_oz=10.0))]
    for nm, kw in VAR:
        z, L2, T2, J2 = bericht(nm, lauf(ts, bid, ask, prep, **kw)); R.append(z); print(f"\n{nm} je Jahr: " + "; ".join(f"{j}: {v['netto_jahr $']:+,.0f} $ / Boden {v['Boden im Jahr']}" for j, v in J2.iterrows()), flush=True)
    ask_h = (bid + (ask - bid) / 2).astype(np.float32)                                                   # Rohspread-Konto guenstiger als HistData-Feed?
    z, L2, T2, J2 = bericht("halber Spread, ohne Kommission", lauf(ts, bid, ask_h, prep, komm=0.0)); R.append(z)
    print("\nhalber Spread je Jahr: " + "; ".join(f"{j}: {v['netto_jahr $']:+,.0f} $ / Boden {v['Boden im Jahr']}" for j, v in J2.iterrows()))
    print("\n" + pd.DataFrame(R).to_string(index=False)); pd.DataFrame(R).to_csv("nacht/r630_gold_grid.csv", index=False)
    print("\nOhne neues Konto: Start an jedem Jahresanfang mit 10.000 $, laeuft bis Boden oder Datenende")
    for j in range(2021, 2027):
        LOG, TAGE, BOD, bal, _, _ = lauf(ts, bid, ask, prep, start=f"{j}-01-01", neustart=False)
        T3 = pd.DataFrame(TAGE[:, :3], columns=["tag", "equity", "bal"]); T3["d"] = pd.to_datetime(T3.tag * 86400 + 22 * 3600, unit="s")
        e_j = T3[T3.d.dt.year == j].equity; boden = pd.to_datetime(BOD[0, 0], unit="ms").date() if len(BOD) else None
        print(f"  Start {j}: Equity Ende {j} {e_j.iloc[-1]:,.0f} $ (min {e_j.min():,.0f}), Boden erreicht: {boden or 'nie'}{'' if boden else f', Ende Daten {T3.equity.iloc[-1]:,.0f} $'}")
