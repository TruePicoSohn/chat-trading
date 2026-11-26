# r616: Nutzer-Bericht MT5 (Kern-Bot-EA auf XAUUSD, Vantage, 0,5 Lots je Bot, 2022-01..2026-11) durch das MFFU-Kontomodell (Builder 50K wie r575/r611):
# Eval +3.000 $, MLL 2.000 $ EOD-nachlaufend (stoppt bei +100), Tagesverlust 1.000 $ (weiche Pause), Auszahlung ab 2.600 $ (Puffer 2.100), max. 2.000 $ je Auszahlung,
# >= 2 Gewinntage, Konsistenz 50 %, 80 % an den Trader, 70 $ je Eval-Versuch. Geplatzt -> am naechsten Handelstag neue Eval. Trades so, wie der Tester sie gefuellt hat
# (inkl. CFD-Spread). "Gewinn in Pips" bei XAUUSD 100 oz/Lot = 1 $ je Pip x Lot -> wird je Trade aus Preisen nachgerechnet und geprueft.
import sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, openpyxl
P = sys.argv[1] if len(sys.argv) > 1 else "/root/.claude/uploads/753563d0-4c33-5f8a-8539-feba54a2882c/0828f888-XAUUSD.xlsx"
rows = [r for r in openpyxl.load_workbook(P, data_only=True).active.iter_rows(values_only=True)]
i0 = next(i for i, r in enumerate(rows) if r[0] == "Trades"); kopf = [str(x) for x in rows[i0 + 1]]
T = pd.DataFrame([r for r in rows[i0 + 2:] if r[0] and r[1] is not None and r[2] not in (None, "balance")], columns=kopf).dropna(subset=["Richtung"])
T = T[T.Symbol == "XAUUSD"].copy(); T["Zeit"] = pd.to_datetime(T.Zeit); T[["Preis", "Gewinn", "Volumen"]] = T[["Preis", "Gewinn", "Volumen"]].astype(float)
T = T.reset_index(drop=True); aus = T[T.Richtung == "out"].reset_index(drop=True)
assert (T.Richtung == "in").sum() == len(aus)
# Pruefung der Einheit an Trades, deren Ausstieg DIREKT auf den Einstieg folgt (keine Ueberlappung A/B): Gewinn = Preisdifferenz x 100 oz x Lots -> 1 "Pip" = 1 $
paar = [(T.iloc[i], T.iloc[i + 1]) for i in range(len(T) - 1) if T.Richtung[i] == "in" and T.Richtung[i + 1] == "out" and (i == 0 or T.Richtung[i - 1] == "out")]
ok = [np.isclose((o.Preis - e.Preis) * (1 if e.Typ == "buy" else -1) * 100 * e.Volumen, o.Gewinn, atol=0.6) for e, o in paar]
print(f"Trades {len(aus)} | Einheit geprueft an {len(paar)} nicht ueberlappenden Trades: {100 * np.mean(ok):.1f} % passen (1 Pip = 1 $) | Summe {aus.Gewinn.sum():,.1f} $")
aus["ny"] = aus.Zeit - pd.Timedelta(hours=7)                                                      # Serverzeit = New York + 7 Std.
aus["tag"] = (aus.ny.dt.normalize() - pd.Timestamp("2000-01-01")).dt.days
kal = np.array([(t - pd.Timestamp("2000-01-01")).days for t in pd.bdate_range(aus.ny.min().normalize(), aus.ny.max().normalize())])
tr = {}
for r in aus.itertuples(): tr.setdefault(int(r.tag), []).append(float(r.Gewinn))

def konten(kal, tr, preis=70.0):
    ph = "eval"; bal = peak = 0.0; ndays = 0; zyk = []; letzte = None; log = []; konto = 1; start = kal[0]; ausz = []; gebuehr = preis
    for t in kal:
        mll = min(max(peak - 2000.0, -2000.0), 100.0); tag = 0.0; bruch = False; geh = False
        for usd in tr.get(t, ()):
            if tag <= -1000.0: break
            bal += usd; tag += usd; geh = True
            if bal < mll: bruch = True; break
        if bruch:
            log.append(dict(Konto=konto, Start=start, Ende=t, Phase=ph, Ergebnis="geplatzt", Auszahlungen=sum(1 for k, _, _ in ausz if k == konto)))
            konto += 1; gebuehr += preis; ph = "eval"; bal = peak = 0.0; ndays = 0; zyk = []; letzte = None; start = t + 1; continue
        peak = max(peak, bal); ndays += geh
        if ph == "eval":
            if bal >= 3000.0 and ndays >= 2: ph = "funded"; bal = peak = 0.0; zyk = []; letzte = None; log.append(dict(Konto=konto, Start=start, Ende=t, Phase="eval", Ergebnis="bestanden", Auszahlungen=0))
        else:
            if geh: zyk.append(tag)
            zg = sum(zyk); gew = sum(1 for x in zyk if x > 0)
            if (letzte is None or t - letzte >= 2) and bal >= 2600.0 and gew >= 2 and zg > 0 and max(zyk) <= 0.5 * zg:
                b = min(bal - 2100.0, 2000.0); bal -= b; ausz.append((konto, 0.8 * b, t)); letzte = t; zyk = []
    log.append(dict(Konto=konto, Start=start, Ende=kal[-1], Phase=ph, Ergebnis="laeuft noch", Auszahlungen=sum(1 for k, _, _ in ausz if k == konto)))
    return pd.DataFrame(log), ausz, gebuehr

L, A, G = konten(kal, tr)
dat = lambda x: (pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(x))).strftime("%Y-%m-%d")
L["Start"] = L.Start.map(dat); L["Ende"] = L.Ende.map(dat); pd.set_option("display.width", 200); pd.set_option("display.max_rows", 200)
print(L.to_string(index=False))
geplatzt = L[L.Ergebnis == "geplatzt"]; summe = sum(a for _, a, _ in A)
print(f"\nEval-Versuche (gekaufte Konten): {L.Konto.max()} | geplatzt: {len(geplatzt)} (davon in der Eval {int((geplatzt.Phase == 'eval').sum())}, im Funded {int((geplatzt.Phase == 'funded').sum())})"
      f" | Evals bestanden: {int((L.Ergebnis == 'bestanden').sum())}")
print(f"Auszahlungen: {len(A)} | Summe an dich (80 %): {summe:,.0f} $ | Gebuehren {G:,.0f} $ | NETTO {summe - G:,.0f} $ ueber {len(kal) / 21:.0f} Monate")
for k, a, t in A: print(f"   Auszahlung Konto {k}: {a:,.0f} $ am {dat(t)}")
pd.DataFrame([dict(Konto=k, Betrag=a, Datum=dat(t)) for k, a, t in A]).to_csv("nacht/r616_auszahlungen.csv", index=False); L.to_csv("nacht/r616_konten.csv", index=False)
