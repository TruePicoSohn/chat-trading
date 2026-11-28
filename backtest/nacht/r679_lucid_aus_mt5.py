# r679: Nutzer-Frage zum eigenen MT5-Bericht (Gold Alt Neu 2026, XAUUSD M1 2023-01..2026-11, Vantage, NEU 0,6 + ALT 0,6 Lot, Einlage 150.000):
# "wie viele Auszahlungen und Evals haette ich?" -> Trades aus dem Bericht in LucidFlex (Regeln exakt wie r639 lauf / r669 lauf_log) je Kontogroesse und Groesse.
# 0,1 Lot XAUUSD = 10 oz = 1 MGC. Zusaetzlich Kommission 1,24 $ je MGC und Runde (Vantage-Test enthaelt den Spread, keine Kommission).
import sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
DATEI = sys.argv[1] if len(sys.argv) > 1 else "/root/.claude/uploads/753563d0-4c33-5f8a-8539-feba54a2882c/f934cc03-neue_gold1min_gnv.xlsx"
GR = {"50K": dict(ziel=3000, mll=2000, lock=2100, tag_min=150, cap=2000, preis=175),
      "100K": dict(ziel=6000, mll=3000, lock=3100, tag_min=200, cap=2500, preis=295),
      "150K": dict(ziel=9000, mll=4500, lock=4600, tag_min=250, cap=3000, preis=345)}


def lese(pfad):
    d = pd.read_excel(pfad, header=None); z0 = d.index[d[0].astype(str).str.strip() == "Orders"][0] + 2
    z1 = d.index[(d[0].astype(str).str.strip() == "Trades")][0]; O = d.iloc[z0:z1]; sl = dict(zip(O[1].astype(int), pd.to_numeric(O[7], errors="coerce")))
    h = d.index[(d[0] == "Zeit") & (d[1] == "Trade")][0]; D = d.iloc[h + 1:].dropna(subset=[1]); D = D[D[3].isin(["buy", "sell"])]
    ein = D[D[4] == "in"]; aus = D[D[4] == "out"]; tr = []
    for (_, e), (_, a) in zip(ein.iterrows(), aus.iterrows()):
        vol = float(e[5]); p = float(e[6]); s = sl.get(int(e[7]), np.nan)
        tr.append(dict(datum=pd.Timestamp(str(e[0]).replace(".", "-")).normalize(), teil=str(e[12]), lots=vol, gewinn=float(a[10]), risiko=abs(p - s) * vol * 100.0))
    return pd.DataFrame(tr)


def lauf(tage, kal, K, pess):
    """identisch zu r639 lauf / r669 lauf_log (ein Konto, Funded bleibt Funded, nur nach Bruch neue Eval)."""
    ph = "eval"; bal = peak = 0.0; mll = -K["mll"]; lock = False; maxtag = 0.0; zt = 0; zstart = 0.0
    st = dict(evals=1, platzt_eval=0, platzt_funded=0, bestanden=0, ausz=0, ausz_usd=0.0); ev = [(kal[0], "Eval-Start", 0.0)]
    for n_, tg in enumerate(tage):
        tp = 0.0; bruch = False
        for u, rk in tg:
            if pess and bal - rk < mll: bruch = True; break
            bal += u; tp += u
            if bal < mll: bruch = True; break
        if bruch:
            st["platzt_" + ph] += 1; st["evals"] += 1; ev.append((kal[n_], "geplatzt " + ph, bal))
            ph = "eval"; bal = peak = 0.0; mll = -K["mll"]; lock = False; maxtag = 0.0; continue
        peak = max(peak, bal)
        if not lock:
            mll = max(mll, peak - K["mll"])
            if peak >= K["lock"]: mll = 100.0; lock = True
        if ph == "eval":
            if tg: maxtag = max(maxtag, tp)
            if bal >= K["ziel"] and maxtag <= 0.4 * bal:
                st["bestanden"] += 1; ev.append((kal[n_], "bestanden", bal)); ph = "funded"; bal = peak = 0.0; mll = -K["mll"]; lock = False; zt = 0; zstart = 0.0
        else:
            if tp >= K["tag_min"]: zt += 1
            if zt >= 5 and bal - zstart > 0 and 0.5 * bal >= 500.0:
                b = min(0.5 * bal, K["cap"]); bal -= b; st["ausz"] += 1; st["ausz_usd"] += 0.9 * b; ev.append((kal[n_], "Auszahlung", 0.9 * b))
                mll = 100.0; lock = True; zt = 0; zstart = bal
    return st, ev


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    T = lese(DATEI); print(f"Trades im Bericht: {len(T)} ({T.datum.min().date()} .. {T.datum.max().date()}), Summe {T.gewinn.sum():,.1f} $, "
                           f"groesster Verlust {T.gewinn.min():,.0f} $, Risiko je Trade Median {T.risiko.median():,.0f} $ / max {T.risiko.max():,.0f} $")
    kal = list(pd.bdate_range(T.datum.min(), T.datum.max()))
    # Groessen: Faktor auf die Bericht-Lots (0,6 + 0,6); nur NEU = nur Tage 'ALT+NEU', halber Gewinn
    SZ = [("150K", "wie Bericht: NEU 6 + ALT 6 MGC", 1.0, False), ("150K", "NEU 2 + ALT 2 MGC", 1 / 3, False), ("150K", "nur NEU 2 MGC", 1 / 3, True),
          ("100K", "NEU 2 + ALT 1 MGC", None, False), ("100K", "nur NEU 2 MGC", 1 / 3, True), ("50K", "NEU 1 + ALT 1 MGC", 1 / 6, False), ("50K", "nur NEU 1 MGC", 1 / 6, True)]
    rows = []; alle_ev = {}
    for gr, nm, f, nur_neu in SZ:
        tage = {}
        for r in T.itertuples():
            beide = "NEU" in r.teil
            if nur_neu and not beide: continue
            if f is None:                                   # 100K NEU 2 + ALT 1: ALT-Teil 1 MGC, NEU-Teil 2 MGC
                mgc = 3 if beide else 1; g = r.gewinn / (r.lots * 10) * mgc; rk = r.risiko / (r.lots * 10) * mgc
            else:
                g = r.gewinn * f * (0.5 if nur_neu else 1.0); rk = r.risiko * f * (0.5 if nur_neu else 1.0); mgc = r.lots * 10 * f * (0.5 if nur_neu else 1.0)
            tage.setdefault(r.datum, []).append((g - 1.24 * mgc, rk))
        tg = [tage.get(d, []) for d in kal]
        for pess in (True, False):
            st, ev = lauf(tg, kal, GR[gr], pess); E = pd.DataFrame(ev, columns=["datum", "art", "betrag"]); A = E[E.art == "Auszahlung"]
            netto = st["ausz_usd"] - st["evals"] * GR[gr]["preis"]; jahre = len(kal) / 261
            rows.append(dict(Konto=gr, Groesse=nm, Pruefung="voller Stop" if pess else "Trade-Ende", Evals=st["evals"], bestanden=st["bestanden"],
                             geplatzt_Eval=st["platzt_eval"], geplatzt_Funded=st["platzt_funded"], Auszahlungen=st["ausz"], Ausgezahlt=round(st["ausz_usd"]),
                             Evalkosten=st["evals"] * GR[gr]["preis"], Netto=round(netto), Netto_Jahr=round(netto / jahre),
                             Monate_mit_Auszahlung=f"{A.datum.dt.to_period('M').nunique()}/{len(pd.period_range(kal[0], kal[-1], freq='M'))}"))
            alle_ev[(gr, nm, pess)] = E
    R = pd.DataFrame(rows); R.to_csv("nacht/r679_lucid_aus_mt5.csv", index=False); print(R.to_string(index=False))
    E = alle_ev[("150K", "NEU 2 + ALT 2 MGC", True)]; A = E[E.art == "Auszahlung"]
    print("\nAuszahlungen je Jahr (150K, NEU 2 + ALT 2, voller Stop):", A.groupby(A.datum.dt.year).betrag.agg(["count", "sum"]).round().to_dict("index"))
    E = alle_ev[("150K", "wie Bericht: NEU 6 + ALT 6 MGC", True)]; print("\nEreignisse 150K wie Bericht (voller Stop), erste 12:"); print(E.head(12).to_string(index=False))
