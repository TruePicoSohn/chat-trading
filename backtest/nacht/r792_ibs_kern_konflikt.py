# r792 (beschreibend, Nutzerfrage "IBS in den MNQ-Bot einbauen, wenn es die Trades erlaubt"):
# Wie oft kollidiert der IBS-Folgetag (long 09:30-15:55, Stop 1,5 %) mit Kern-Bot-Shorts am selben Tag?
# Varianten: V0 getrennt (Referenz) | V1 Kern hat Vorrang: IBS wird beim Kern-Short-Einstieg geschlossen | V2 IBS hat Vorrang: Kern-Shorts entfallen, solange IBS offen.
# Kern-Trades: ATAS-Simulation Fassung 5 (kern_fills.csv, 3 MNQ, 01/2021-11/2026). IBS: Signal aus r788 (bereinigte NQ-Tageskerzen), Trade auf echten Minutenkursen.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/chat-trading/backtest/nacht")
from r788_lib import lade, ibs, rsi
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
M = lade("MNQ"); B = M["tag"]; dat = B.datum
sig = (ibs(B).values < 0.25) & (rsi(B.C, 21).values < 45)
tage = [dat[i + 1] for i in range(len(dat) - 1) if sig[i]]          # Handelstag = naechster RTH-Tag
F = pd.read_csv(SP + "kern_fills.csv", parse_dates=["t_utc"])
F["ny"] = F.t_utc.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None); F["tag"] = F.ny.dt.normalize()
von, bis = F.tag.min(), F.tag.max()
tage = [t for t in tage if von <= t <= bis]
d = pd.read_parquet("/home/user/chat-trading/backtest/daten/nq_1m_db.parquet", columns=["t", "o", "h", "l", "c"])
z = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
d["tag"] = z.dt.normalize(); d["mi"] = z.dt.hour * 60 + z.dt.minute
d = d[d.tag.isin(tage) & (d.mi >= 570) & (d.mi <= 955)]
# Kern-Trades je Tag: (Einstiegszeit, Richtung, Einstieg, Ausstieg) -> P&L 3 MNQ
kt = []
for tg, g in F.groupby("tag"):
    g = g.reset_index(drop=True); i = 0
    while i < len(g) - 1:
        e, x = g.iloc[i], g.iloc[i + 1]
        if "Einstieg" in e.kommentar:
            r = 1 if e.richtung == "Kauf" else -1
            kt.append(dict(tag=tg, ein=e.ny, aus=x.ny, r=r, pnl=r * (x.preis - e.preis) * 3 * 2 - 3 * 1.24)); i += 2
        else: i += 1
K = pd.DataFrame(kt)
erg = []
for tg in tage:
    g = d[d.tag == tg].sort_values("mi")
    if len(g) < 300: continue
    o0 = g.o.iloc[0]; st = o0 * 0.985
    ks = K[(K.tag == tg) & (K.r == -1)].sort_values("ein")
    t_k = ks.ein.iloc[0] if len(ks) else None
    def lauf(bis_mi):                       # IBS bis bis_mi (exklusiv) mit Stop; Rueckgabe (Punkte, Ausstiegsminute)
        for _, b in g.iterrows():
            if b.mi >= bis_mi: return b.o - o0, b.mi
            if b.l <= st: return (st - o0) - 0.0002 * o0, b.mi
        return g.c.iloc[-1] - o0, 955
    p0, m0 = lauf(955)
    if t_k is not None:
        mk = t_k.hour * 60 + t_k.minute
        p1, m1 = lauf(mk) if mk < m0 else (p0, m0)
        konflikt = mk < m0
        verlust_kern = ks[ks.ein.dt.hour * 60 + ks.ein.dt.minute < m0].pnl.sum()
    else:
        p1, konflikt, verlust_kern = p0, False, 0.0
    erg.append(dict(tag=tg, v0=2 * (p0 - 0.75), v1=2 * (p1 - 0.75), konflikt=konflikt, kern_short_verlust=verlust_kern))
E = pd.DataFrame(erg)
pf = lambda x: x[x > 0].sum() / -x[x < 0].sum()
print(f"Zeitraum {von:%Y-%m-%d} bis {bis:%Y-%m-%d}: IBS-Tage {len(E)} | davon Kern-Short waehrend IBS offen: {E.konflikt.sum()} ({E.konflikt.mean():.0%})")
print(f"V0 getrennt (2 Konten):        IBS {E.v0.sum():+,.0f} $ (1 MNQ), PF {pf(E.v0):.2f} | Kern unveraendert")
print(f"V1 Kern hat Vorrang (1 Konto): IBS {E.v1.sum():+,.0f} $ (1 MNQ), PF {pf(E.v1):.2f} | Kern unveraendert  -> Unterschied IBS {E.v1.sum()-E.v0.sum():+,.0f} $")
print(f"V2 IBS hat Vorrang (1 Konto):  IBS {E.v0.sum():+,.0f} $ | Kern-Shorts an diesen Tagen entfallen; sie brachten {E.kern_short_verlust.sum():+,.0f} $ (3 MNQ) -> Kern {-E.kern_short_verlust.sum():+,.0f} $")
jahre = (bis - von).days / 365.25
print(f"je Jahr: V0 IBS {E.v0.sum()/jahre:+,.0f} $ | V1 IBS {E.v1.sum()/jahre:+,.0f} $ | V2 Kern-Aenderung {-E.kern_short_verlust.sum()/jahre:+,.0f} $  ({jahre:.1f} Jahre)")
print(E[E.konflikt].assign(tag=lambda x: x.tag.dt.strftime("%Y-%m-%d")).round(0).to_string(index=False))

# ---- Tagesreihe fuer Lucid (2.000 $ Verlustgrenze): Kern allein vs. Kern + IBS (V2: IBS-Vorrang, Kern-Shorts entfallen solange IBS offen)
kt_tag = K.groupby("tag").pnl.sum()
alle = pd.Index(sorted(set(kt_tag.index) | set(E.tag)))
kern = kt_tag.reindex(alle, fill_value=0.0)
ibs_t = E.set_index("tag").v0.reindex(alle, fill_value=0.0)
weg = E.set_index("tag").kern_short_verlust.reindex(alle, fill_value=0.0)
kombi = kern + ibs_t - weg
for nm, x in (("Kern allein (3 MNQ)", kern), ("Kern + IBS, IBS-Vorrang", kombi)):
    eq = x.cumsum(); dd = (eq.cummax() - eq).max()
    print(f"{nm}: Summe {x.sum():+,.0f} $ | {x.sum()/jahre/12:+,.0f} $/Monat | schlechtester Tag {x.min():+,.0f} $ | groesster Rueckgang {dd:,.0f} $ | Tage unter -1.000 $: {(x < -1000).sum()}")
