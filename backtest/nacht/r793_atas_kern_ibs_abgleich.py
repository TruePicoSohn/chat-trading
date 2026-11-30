# r793: Software-Test des neuen ATAS-Bots atas/KernBotIBS (Kern-Bot V2 + IBS-Folgetag mit Vorrang), Nutzerwunsch
# "bau mir fuer ATAS die beiden Bots", nur 2 Jahre (Credits): MNQ-Minuten 20.08.2024-23.11.2026 (ab 23.11.2024 ausgewertet).
# Erwartet: (1) IBS-Trades des Bots == unabhaengige Python-Rechnung (Tag, Einstieg, Ausstieg)
#           (2) Kern-Trades des Bots == Kern-Bot F6 (V2) Fuellung fuer Fuellung, ausser Kern-Shorts, die an IBS-Tagen
#               einsteigen wuerden, solange IBS offen ist (und deren Folgen fuer die Tagessperre).
import numpy as np, pandas as pd
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"; OUT = SP + "r793/"; TZ = "America/New_York"
AB = pd.Timestamp("2024-11-23")
def ny(t): return pd.to_datetime(t, unit="s", utc=True).tz_convert(TZ).tz_localize(None)

# ---------- Python-Referenz IBS (Bot-Logik: Kassa-Tag = Kerzen 09:30-15:59 NY, RSI Wilder fortlaufend ab erstem Schluss)
d = pd.read_csv(OUT + "mnq_2j.csv"); z = ny(d.t.values)
d["tag"] = z.normalize(); d["mi"] = z.hour * 60 + z.minute
r = d[(d.mi >= 570) & (d.mi < 960)].groupby("tag").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
ibs = ((r.c - r.l) / (r.h - r.l)).where(r.h > r.l)
g = v = None; n = 0; letzt = None; rsi = {}
for tg, c in r.c.items():
    if letzt is not None:
        dd = c - letzt; up, dn = max(dd, 0.0), max(-dd, 0.0)
        if n == 0: g, v = up, dn
        else: g += (up - g) / 21; v += (dn - v) / 21
        n += 1
    letzt = c; rsi[tg] = (100.0 if v == 0 else 100 - 100 / (1 + g / v)) if n >= 21 else np.nan
ref = []
tage = sorted(d.tag.unique()); rth_tage = list(r.index)
for i, tg in enumerate(rth_tage[1:], 1):
    vt = rth_tage[i - 1]
    if pd.Timestamp(tg).weekday() >= 5: continue
    s = ibs.get(vt, np.nan); q = rsi.get(vt, np.nan)
    if not (s < 0.25 and q < 45): continue
    T = d[d.tag == tg].set_index("mi")
    if 569 not in T.index or 570 not in T.index: continue
    st = round(T.loc[569, "c"] * 0.985 / 0.25) * 0.25; ein = T.loc[570, "o"]; aus = None; grund = "15:55"
    for mi_ in range(570, 955):
        if mi_ not in T.index: continue
        b = T.loc[mi_]
        if b.o <= st: aus, grund = b.o, "Stop (Luecke)"; break
        if b.l <= st: aus, grund = st, "Stop"; break
    if aus is None: aus = T.loc[955, "o"] if 955 in T.index else T[T.index < 960].c.iloc[-1]
    ref.append(dict(tag=pd.Timestamp(tg), ein=ein, aus=aus, grund=grund, stop=st))
R = pd.DataFrame(ref)

# ---------- Bot-Fuellungen
def fills(p):
    F = pd.read_csv(p); F["t"] = pd.to_datetime(F.t_utc).dt.tz_localize("UTC").dt.tz_convert(TZ).dt.tz_localize(None)
    F["tag"] = F.t.dt.normalize(); F["q"] = np.where(F.richtung == "Kauf", 1, -1) * F.menge; return F
B = fills(OUT + "ibs.csv"); K6 = fills(OUT + "f6v2.csv")
istIbs = B.kommentar.str.contains("IBS")
BI = B[istIbs]; BK = B[~istIbs]
bi = []
for tg, gg in BI.groupby("tag"):
    e = gg[gg.kommentar.str.contains("Einstieg")]; x = gg[~gg.kommentar.str.contains("Einstieg")]
    bi.append(dict(tag=tg, ein=e.preis.iloc[0], aus=x.preis.iloc[-1] if len(x) else np.nan, n=len(gg)))
BIt = pd.DataFrame(bi)
M = R.merge(BIt, on="tag", how="outer", suffixes=("_py", "_bot"), indicator=True)
ok = True
def pruefe(name, bed):
    global ok; ok &= bool(bed); print(f"  [{'OK' if bed else 'FEHLER'}] {name}")
print(f"IBS: Python {len(R)} Trades, Bot {len(BIt)} Trades")
gleich = M[(M._merge == "both")]
pruefe("gleiche IBS-Tage", (M._merge == "both").all())
pruefe("gleiche Einstiegskurse", np.allclose(gleich.ein_py, gleich.ein_bot))
pruefe("gleiche Ausstiegskurse", np.allclose(gleich.aus_py, gleich.aus_bot))
if not (M._merge == "both").all() or not np.allclose(gleich.aus_py, gleich.aus_bot):
    print(M[(M._merge != "both") | ~np.isclose(M.aus_py.fillna(-1), M.aus_bot.fillna(-1))].to_string())

# ---------- Kern-Trades: Bot vs F6-V2
def trades(F):
    out = []; pos = 0; e = None
    for _, f in F.iterrows():
        if pos == 0: e = f
        pos += f.q
        if pos == 0: out.append(dict(tag=e.tag, t_ein=e.t, r=int(np.sign(e.q)), ein=e.preis, aus=f.preis, n=abs(e.q), kom=e.kommentar.split()[0]))
    T = pd.DataFrame(out); T["pnl"] = T.r * (T.aus - T.ein) * 2 * T.n - T.n * 2 * 1.74; return T
TK = trades(BK); T6 = trades(K6)
schl = lambda T: set(zip(T.t_ein, T.r, T.ein))
nur6 = T6[[k not in schl(TK) for k in zip(T6.t_ein, T6.r, T6.ein)]]
nurB = TK[[k not in schl(T6) for k in zip(TK.t_ein, TK.r, TK.ein)]]
# erklaerbar: Kern-Short an einem IBS-Tag, Einstieg waehrend IBS offen
ibs_fenster = {}
for _, x in BI.groupby("tag"):
    ibs_fenster[x.tag.iloc[0]] = (x.t.min(), x.t.max())
def erklaert(row):
    f = ibs_fenster.get(row.tag); return row.r == -1 and f is not None and f[0] <= row.t_ein <= f[1]
nur6e = nur6[nur6.apply(erklaert, axis=1)]; rest = nur6[~nur6.apply(erklaert, axis=1)]
print(f"Kern: F6-V2 {len(T6)} Trades, Bot {len(TK)} | nur F6: {len(nur6)} (davon Kern-Shorts waehrend IBS offen: {len(nur6e)}) | nur Bot: {len(nurB)}")
pruefe("jeder fehlende Kern-Trade ist ein Kern-Short waehrend IBS (oder Folge der Tagessperre am selben Tag)",
       all(t in set(nur6e.tag) or t in set(nurB.tag) for t in rest.tag))
if len(rest) or len(nurB):
    print("  Abweichungen (nicht durch IBS-Vorrang erklaert):"); print(rest.to_string()); print(nurB.to_string())
# ---------- Kennzahlen 2 Jahre
RI = trades(BI.assign(kommentar="IBS x"))
def kenn(nm, T):
    T = T[T.tag >= AB]; tg = T.groupby("tag").pnl.sum(); eq = tg.cumsum(); mon = (pd.Timestamp("2026-11-23") - AB).days / 30.44
    print(f"{nm}: {len(T)} Trades, PF {T.pnl[T.pnl>0].sum()/-T.pnl[T.pnl<0].sum():.2f}, {T.pnl.sum():+,.0f} $ = {T.pnl.sum()/mon:+,.0f} $/Monat | schlechtester Tag {tg.min():+,.0f} $ | groesster Rueckgang {(eq.cummax()-eq).max():,.0f} $")
print("\nKennzahlen 23.11.2024-23.11.2026 (Kern 3 MNQ, IBS 1 MNQ, Kosten 1,74 $ je Kontrakt und Seite):")
kenn("Kern-Bot F6 V2 allein   ", T6); kenn("Bot: Kern-Teil          ", TK); kenn("Bot: IBS-Teil           ", RI)
kenn("Bot gesamt (Kern + IBS) ", pd.concat([TK, RI]))
print("\nERGEBNIS:", "alle Pruefungen OK" if ok else "FEHLER - siehe oben")
