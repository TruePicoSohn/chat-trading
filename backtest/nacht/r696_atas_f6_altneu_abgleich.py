# r696: Software-Test der neuen ATAS-Bots (Nutzer: "bau mir die beiden Bots fuer ATAS, direkt DLL").
#  MNQ  atas/KernBotF6  (Fassung 6: Stop A ATR oder Range 09:15-09:29, feste Kontrakte oder festes Risiko, Tagessperre in Punkten je Kontrakt)
#  Gold atas/GoldNachtAltNeu (ALT 0,5 + NEU 0,75 als eine Position, feste Kontrakte oder festes Risiko je Teil)
# Erwartet:
#  (1) F6 Standard (ATR, 3/3, 100 Pkt) == F5-Bot Fuellung fuer Fuellung (gleiche Minuten-CSV wie r613, Gebuehr 1,74 je Seite).
#  (2) F6 Range-Stop (V2) == Python-Backtest r606 mit dem V2-Patch aus r667 (Tag, Bot, Richtung; Punkte wie in r613: A gleich, B bis auf 1 Tick).
#  (3) F6 festes Risiko 1.250 $: dieselben Trades wie (1); Kontrakte = floor(1250 / (Stop-Pkt x 2 + 2 x 1,74)).
#  (4) Gold NEU allein == alter GoldNachtBot bei 0,75 (gnf_fills_075.csv, Abgleich 266/266 mit Python in r663).
#  (5) Gold ALT+NEU: Handelstage == ALT allein (0,5), Ein-/Ausstiegskurse gleich, 2 Kontrakte genau an den NEU-Tagen, sonst 1.
#  (6) Gold festes Risiko 625 $ je Teil: Kontrakte = floor(625 x Teile / (0,5 x ATR20 x 10 + 1,24)).
import sys, re, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"; OUT = SP + "r696b/"; TZ = "America/New_York"
src = open("nacht/r606_verbessern_ab2021.py").read().rsplit('if __name__ == "__main__":', 1)[0]
alt = '                    d = int(np.sign(mv)); R = P["aStop"] * atr\n'
assert src.count(alt) == 1
src = src.replace(alt, alt + ('                    if P.get("aRange"):\n'
                              '                        _pr = ii[(MI[ii] >= 555) & (MI[ii] < 570)]\n'
                              '                        R = (d * (C[j] - (L[_pr].min() if d == 1 else H[_pr].max()))) if len(_pr) >= 5 else np.nan\n'))
exec(src)
ok = True


def pruefe(name, bed):
    global ok
    ok &= bool(bed); print(f"  [{'OK' if bed else 'FEHLER'}] {name}")


def trades(pfad, tz=TZ):
    F = pd.read_csv(pfad); F["t"] = pd.to_datetime(F.t_utc).dt.tz_localize("UTC").dt.tz_convert(tz)
    F["q"] = np.where(F.richtung == "Kauf", F.menge, -F.menge); z = []; offen = None
    for f in F.itertuples():
        vor = f.pos_nach - f.q
        if vor == 0: offen = dict(t=f.t, bot=f.kommentar.split()[0].replace("Kern", ""), d=int(np.sign(f.q)), e=f.preis, menge=abs(f.q), aus=[])
        else: offen["aus"].append((abs(f.q), f.preis))
        if f.pos_nach == 0 and offen is not None:
            px = sum(a * b for a, b in offen["aus"]) / sum(a for a, _ in offen["aus"]); offen["x"] = px; offen["pkt"] = offen["d"] * (px - offen["e"]); z.append(offen); offen = None
    E = pd.DataFrame(z); E["datum"] = E.t.dt.date; return E


def python_trades(P):
    T = kandidaten(P, 2021, 2026); acc = []
    for tag, G in T.sort_values(["tag", "j_ein"]).groupby("tag"):
        of = []; an = []; n = 0
        for x in G.itertuples():
            of = [o for o in of if o.j_aus > x.j_ein]; geschl = sum(u for ja, u in an if ja <= x.j_ein)
            if geschl <= -P["limit"] or n >= P["maxT"] or of: continue
            u = x.pkt * 2 * 3; acc.append(dict(tag=tag, bot=x.bot, d=x.d, pkt_brutto=x.pkt + KOST)); of.append(x); an.append((x.j_aus, u)); n += 1
    B = pd.DataFrame(acc); B["datum"] = (pd.Timestamp("2000-01-01") + pd.to_timedelta(B.tag, unit="D")).dt.date; return B


def vergleiche(E, B, titel):
    ab = pd.Timestamp("2021-02-01").date(); E = E[E.datum >= ab]; B = B[B.datum >= ab]
    M = E.merge(B, on=["datum", "bot", "d"], how="outer", indicator=True); gl = M[M._merge == "both"].copy(); gl["diff"] = gl.pkt - gl.pkt_brutto
    nb, npy = int((M._merge == "left_only").sum()), int((M._merge == "right_only").sum())
    print(f"  {titel}: Bot {len(E)}, Python {len(B)}, gleich {len(gl)}, nur Bot {nb}, nur Python {npy}")
    for bot in ("A", "B"):
        g = gl[gl.bot == bot]; print(f"    {bot}: {len(g)} | identisch {int((g['diff'].abs() < 0.01).sum())}, -0,25 {int(np.isclose(g['diff'], -0.25).sum())}, "
                                       f"sonst {int(((g['diff'].abs() >= 0.01) & ~np.isclose(g['diff'], -0.25)).sum())} | Summe {g['diff'].sum():+.2f} Pkt")
    mon = (pd.Timestamp("2026-11-23") - pd.Timestamp("2021-02-01")).days / 30.44
    print(f"    3 MNQ, Kosten 1,74 Pkt: Bot {((E.pkt - KOST) * 6).sum() / mon:,.0f} $/Monat | Python {((B.pkt_brutto - KOST) * 6).sum() / mon:,.0f} $/Monat")
    return M, gl, nb, npy


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    print("(1) F6 Standard gegen F5-Bot (Fuellung fuer Fuellung)")
    f5, f6 = pd.read_csv(OUT + "k_f5.csv"), pd.read_csv(OUT + "k_f6.csv")
    pruefe(f"{len(f6)} Fuellungen F6 == {len(f5)} Fuellungen F5, alle Spalten gleich", len(f5) == len(f6) and (f5.values == f6.values).all())

    print("(2) F6 Range-Stop (V2) gegen Python r606 + V2-Patch")
    E2 = trades(OUT + "k_f6_v2.csv"); B2 = python_trades(dict(BASIS, eine=True, aRange=True))
    M2, gl2, nb2, npy2 = vergleiche(E2, B2, "V2")
    pruefe("V2: >= 98 % der Trades gleich (Rest wie r613: Feiertage mit Fruehschluss / gleiche Minute)", len(gl2) >= 0.98 * max(len(E2[E2.datum >= pd.Timestamp('2021-02-01').date()]), 1))
    print("    Nur Bot:"); print(M2[M2._merge == "left_only"][["datum", "bot", "d", "e", "x", "pkt"]].head(8).to_string(index=False))
    print("    Nur Python:"); print(M2[M2._merge == "right_only"][["datum", "bot", "d", "pkt_brutto"]].head(8).to_string(index=False))
    E1 = trades(OUT + "k_f6.csv"); B1 = python_trades(dict(BASIS, eine=True)); vergleiche(E1, B1, "F6 Standard (ATR) zur Kontrolle")

    print("(3) F6 festes Risiko 1.250 $")
    E3 = trades(OUT + "k_f6_r1250.csv")
    gleich = E3[["datum", "bot", "d", "e", "x"]].reset_index(drop=True).equals(E1[["datum", "bot", "d", "e", "x"]].reset_index(drop=True))
    pruefe(f"dieselben {len(E1)} Trades (Tag, Bot, Richtung, Ein-/Ausstieg) wie mit festen Kontrakten", gleich)
    log = open(OUT + "k_f6_r1250.log").read()
    soll = []
    for mm in re.finditer(r"A-Signal \w+ .*?\((\d+\.?\d*) Pkt\).*?, (\d+) Kontrakte", log): soll.append((float(mm.group(1)), int(mm.group(2))))
    for mm in re.finditer(r"B \w+-Stop-Order (\S+) \(Stop (\S+), Ziel \S+, (\d+) Kontrakte\)", log): soll.append((abs(float(mm.group(1)) - float(mm.group(2))), int(mm.group(3))))
    falsch = sum(1 for R, n in soll if n != min(int(np.floor(1250 / (R * 2 + 2 * 1.74))), 20))
    pruefe(f"Kontrakte in {len(soll)} Signalen/Orders = floor(1250 / (Stop x 2 + 3,48)) (falsch: {falsch})", falsch == 0 and len(soll) > 0)
    print(f"    Kontrakte je Trade: Median {E3.menge.median():.0f}, min {E3.menge.min():.0f}, max {E3.menge.max():.0f}; Risiko-Ergebnis {((E3.pkt - KOST) * 2 * E3.menge).sum():,.0f} $")

    print("(4)-(6) Gold ALT + NEU")
    gn, g75 = pd.read_csv(OUT + "g_neu.csv"), pd.read_csv(SP + "gnf_fills_075.csv")
    pruefe(f"NEU allein: {len(gn)} Fuellungen == alter Bot bei 0,75 ({len(g75)}), alle Spalten gleich", len(gn) == len(g75) and (gn.values == g75.values).all())
    Ta, Tb, Tn = (trades(OUT + f, "UTC") for f in ("g_alt.csv", "g_beide.csv", "g_neu.csv"))
    pruefe(f"ALT+NEU: {len(Tb)} Trades an denselben Tagen wie ALT allein ({len(Ta)}), gleiche Richtung und Kurse",
           len(Ta) == len(Tb) and (Ta[["t", "d", "e", "x"]].values == Tb[["t", "d", "e", "x"]].values).all())
    neu_t = set(Tn.t); soll_menge = np.where(Tb.t.isin(neu_t), 2, 1)
    pruefe(f"2 Kontrakte genau an den {len(Tn)} NEU-Tagen, sonst 1 ({int((Tb.menge == 2).sum())} x 2, {int((Tb.menge == 1).sum())} x 1)", (Tb.menge.values == soll_menge).all())
    glog = open(OUT + "g_risiko.log").read(); falsch = 0; nsig = 0
    for mm in re.finditer(r"SIGNAL (ALT\+NEU|NEU|ALT) \w+ \S+: Nacht \S+ = \S+ x ATR \(ATR (\S+)\), (\d+) Kontrakte", glog):
        teile = 2 if mm.group(1) == "ALT+NEU" else 1; atr = float(mm.group(2)); n = int(mm.group(3)); nsig += 1
        s_ = min(int(np.floor(625 * teile / (0.5 * atr * 10 + 1.24))), 10)
        if abs(n - s_) > 0 and not np.isclose(625 * teile / (0.5 * atr * 10 + 1.24), round(625 * teile / (0.5 * atr * 10 + 1.24)), atol=0.02): falsch += 1
    pruefe(f"festes Risiko 625 $ je Teil: Kontrakte in {nsig} Signalen richtig (falsch: {falsch}; ATR im Log auf 2 Stellen gerundet)", falsch == 0 and nsig > 0)
    Tr = trades(OUT + "g_risiko.csv", "UTC")
    print(f"    Gold Risiko-Modus: {len(Tr)} Trades, Kontrakte Median {Tr.menge.median():.0f} (min {Tr.menge.min():.0f}, max {Tr.menge.max():.0f}); "
          f"Trades ohne Kontrakt (Risiko < 1 MGC): {len(Ta) - len(Tr)}")
    print("\nGESAMT:", "alles OK" if ok else "FEHLER - siehe oben")
