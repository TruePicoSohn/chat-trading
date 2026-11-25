# r602: Kern-Bot (Fassung 4: A Eroeffnungsimpuls + B Vortages-Ausbruch) verbessern - NUR 2 Jahre MNQ-Ticks (1-Min-Kerzen aus Ticks, Pine-Nachbau wie r600).
# VORAB festgelegte Aenderungen (jede einzeln gegen die Basis):
#   M1  Positionsgroesse nach Risiko: 600 $ je Trade (Kontrakte = abrunden(600 / (Stop-Pkt x 2)), max. 10), Stop-Obergrenze 150 Pkt entfaellt (bis 400)
#   M2  gleiche Richtung darf dazukommen (statt nur eine Position)
#   M3  A Ziel 3R          M3b A ohne Ziel (nur 15:55)
#   M4  B Ziel 3R          M4b B ohne Ziel (nur 15:55)
#   M5  Break-even: Stop auf Einstieg, sobald +1R erreicht (A und B)
#   M6  A Schwelle 0,10 ATR      M6b A Schwelle 0,20 ATR
#   M7  B Stop 0,2 ATR           M7b B Stop 0,4 ATR
#   M8  B nur Beruehrungen bis 12:00
#   M9  Trendfilter: nur long, wenn Vortagesschluss > Mittel der letzten 20 Schlusskurse (RTH), nur short darunter
#   M10 Tageslimit 600 $         M10b ohne Tageslimit
#   M11 max. 1 Trade je Tag
# URTEIL (vorab): eine Aenderung ist eine VERBESSERUNG nur, wenn die Sharpe/Jahr (Tages-$) in JAHR 1 (Dez 2024-Nov 2025) UND JAHR 2 (Dez 2025-Nov 2026) hoeher ist als
# bei der Basis. Danach alle Verbesserungen zusammen (Kombination; in-sample, deshalb zusaetzlich je Jahr gezeigt).
import sys, itertools, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; exec(open("nacht/r600_pine_nachbau.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
O, H, L, C, MI, TAG, WT = (g[k] for k in ("O", "H", "L", "C", "MI", "TAG", "WT")); pfad = g["pfad"]; TK = 0.25; KOM = 1.24
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
J2 = (pd.Timestamp("2025-11-23") - pd.Timestamp("2000-01-01")).days

def ausstieg(j_ein, e, d, sl, tp, j_ende, pfad_ein=None, be_R=None):
    """wie r600, optional Break-even: sobald Kurs e + d*be_R erreicht, Stop = e (Pruefung entlang des Pfades)."""
    be_an = False
    for k in range(j_ein, j_ende + 1):
        if k == j_ende: return (O[k] - d * TK - e) * d, k
        if k == j_ein and pfad_ein is not None: pp = pfad_ein
        else:
            pp = pfad(O[k], H[k], L[k], C[k])
            if k > j_ein:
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
            if be_R is not None and not be_an and (b - e) * d >= be_R: be_an = True; sl = e        # ab jetzt Stop auf Einstieg
            a = b
    return np.nan, j_ende

BASIS = dict(aK=0.15, aStop=0.25, aZiel=2.0, bStop=0.3, bZiel=2.0, bBis=900, be=False, trend=False, rMax=150.0, risiko=None, qty=3, eine=True, limit=900.0, maxT=3)

def kandidaten(P):
    tr = []; spannen = []; schluss = []; vor = None; u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]
    for tag, a, b in zip(u, st, en):
        ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]; atr = np.mean(spannen[-14:]) if len(spannen) >= 14 else np.nan
        if len(r) and WT[a] < 5 and np.isfinite(atr) and vor is not None:
            trend = np.sign(schluss[-1] - np.mean(schluss[-20:])) if len(schluss) >= 20 else 0
            ex = ii[(MI[ii] < 955) & (MI[ii] + 1 >= 955)]; ende = int(ex[0]) + 1 if len(ex) and ex[0] + 1 < b else int(r[-1])
            ja = ii[MI[ii] == 584]
            if len(ja) and MI[r[0]] == 570 and ja[0] + 1 < b:
                j = int(ja[0]); mv = C[j] - O[r[0]]
                if abs(mv) > P["aK"] * atr:
                    d = int(np.sign(mv)); R = P["aStop"] * atr
                    if 4 <= R <= P["rMax"] and (not P["trend"] or trend == d):
                        sl = C[j] - d * R; tp = C[j] + d * P["aZiel"] * R if P["aZiel"] > 0 else np.nan; e = O[j + 1] + d * TK
                        p, kx = ausstieg(j + 1, e, d, sl, tp, ende, be_R=(abs(e - sl) if P["be"] else None))
                        tr.append(dict(tag=tag, bot="A", d=d, j_ein=j + 1, j_aus=kx, pkt=p - KOM, R=abs(e - sl)))
            vorher = ii[MI[ii] == 569]; fen = ii[(MI[ii] >= 570) & (MI[ii] < P["bBis"])]
            RB = min(max(P["bStop"] * atr, 4), P["rMax"])                                    # wie Pine: B-Stop wird gedeckelt, nicht ausgelassen
            if True:
                for lv, d in ((vor[0], 1), (vor[1], -1)):
                    if P["trend"] and trend != d: continue
                    if len(vorher) and ((d == 1 and C[vorher[0]] >= lv) or (d == -1 and C[vorher[0]] <= lv)): continue
                    hit = fen[H[fen] >= lv] if d == 1 else fen[L[fen] <= lv]
                    if len(hit) == 0: continue
                    k = int(hit[0]); se = lv + d * TK
                    if (d == 1 and H[k] < se) or (d == -1 and L[k] > se): continue
                    pp = pfad(O[k], H[k], L[k], C[k])
                    if (d == 1 and O[k] >= se) or (d == -1 and O[k] <= se): e0 = O[k]; pe = list(pp)
                    else:
                        q = next(q for q in range(1, 4) if (d == 1 and pp[q] >= se) or (d == -1 and pp[q] <= se)); e0 = se; pe = [se] + list(pp[q:])
                    e = e0 + d * TK; sl = se - d * RB; tp = se + d * P["bZiel"] * RB if P["bZiel"] > 0 else np.nan
                    p, kx = ausstieg(k, e, d, sl, tp, ende, pfad_ein=pe, be_R=(abs(e - sl) if P["be"] else None))
                    tr.append(dict(tag=tag, bot="B", d=d, j_ein=k, j_aus=kx, pkt=p - KOM, R=abs(e - sl)))
        if len(r): spannen.append(H[r].max() - L[r].min()); vor = (H[r].max(), L[r].min()); schluss.append(C[r[-1]])
    return pd.DataFrame(tr).dropna()

def regeln(T, P):
    """Pine-Regeln + Positionsgroesse; Rueckgabe Trades mit $."""
    aus = []
    for tag, G in T.sort_values(["tag", "j_ein"]).groupby("tag"):
        offen = []; angenommen = []; n = 0
        for r in G.itertuples():
            offen = [o for o in offen if o.j_aus > r.j_ein]
            geschl = sum(u for j_aus, u in angenommen if j_aus <= r.j_ein)                 # nur BIS JETZT geschlossene Trades (Fix: kein Zukunftswissen)
            if (P["limit"] and geschl <= -P["limit"]) or n >= P["maxT"]: continue
            if P["eine"] and offen: continue
            if (not P["eine"]) and any(o.d != r.d for o in offen): continue
            q = P["qty"] if P["risiko"] is None else min(int(P["risiko"] // (r.R * 2)), 10)
            if q < 1: continue
            usd = r.pkt * 2 * q; aus.append(dict(tag=r.tag, bot=r.bot, usd=usd, q=q, risk=r.R * 2 * q)); offen.append(r); angenommen.append((r.j_aus, usd)); n += 1
    return pd.DataFrame(aus)

def kennz(X, kal):
    y = X.groupby("tag").usd.sum().reindex(kal, fill_value=0.0); out = {}
    for nm, m in (("J1", kal < J2), ("J2", kal >= J2), ("ges", np.ones(len(kal), bool))):
        z = y[m]; out[f"Sharpe {nm}"] = round(z.mean() / z.std() * np.sqrt(252), 2) if z.std() > 0 else np.nan
        out[f"$/Monat {nm}"] = round(z.sum() / (m.sum() / 21.0))
    out["PF"] = round(pf(X.usd.values), 2); out["Trades"] = len(X); out["Risiko/Trade Mittel $"] = round(X.risk.mean())
    out["max. Rueckgang $"] = round((y.cumsum() - y.cumsum().cummax()).min()); out["schlechtester Tag $"] = round(y.min())
    return out

AEND = {"Basis (Fassung 4)": {}, "M1 Risiko 600 $ je Trade": dict(risiko=600.0, rMax=400.0), "M2 gleiche Richtung erlaubt": dict(eine=False),
        "M3 A Ziel 3R": dict(aZiel=3.0), "M3b A ohne Ziel": dict(aZiel=0.0), "M4 B Ziel 3R": dict(bZiel=3.0), "M4b B ohne Ziel": dict(bZiel=0.0),
        "M5 Break-even ab +1R": dict(be=True), "M6 A Schwelle 0,10": dict(aK=0.10), "M6b A Schwelle 0,20": dict(aK=0.20), "M7 B Stop 0,2 ATR": dict(bStop=0.2),
        "M7b B Stop 0,4 ATR": dict(bStop=0.4), "M8 B nur bis 12:00": dict(bBis=720), "M9 Trendfilter (20 Tage)": dict(trend=True), "M10 Tageslimit 600 $": dict(limit=600.0),
        "M10b ohne Tageslimit": dict(limit=0.0), "M11 max. 1 Trade je Tag": dict(maxT=1)}

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 40)
    kal = np.array(sorted(set(int(t) for t in np.unique(TAG[MI == 600]) if t >= (pd.Timestamp("2024-12-01") - pd.Timestamp("2000-01-01")).days)))
    cache = {}; zeilen = []
    for nm, ae in AEND.items():
        P = dict(BASIS, **ae); key = tuple(sorted((k, v) for k, v in P.items() if k not in ("qty", "eine", "limit", "maxT", "risiko")))
        if key not in cache: cache[key] = kandidaten(P)
        zeilen.append({"Aenderung": nm, **kennz(regeln(cache[key], P), kal)})
    R = pd.DataFrame(zeilen); b = R.iloc[0]
    R["VERBESSERUNG (beide Jahre)"] = (R["Sharpe J1"] > b["Sharpe J1"]) & (R["Sharpe J2"] > b["Sharpe J2"]); R.loc[0, "VERBESSERUNG (beide Jahre)"] = False
    print(R.to_string(index=False)); R.to_csv("nacht/r602_einzeln.csv", index=False)
    gut = [nm for nm, ok in zip(R["Aenderung"], R["VERBESSERUNG (beide Jahre)"]) if ok]
    print("\nVerbesserungen in beiden Jahren:", gut)
    if gut:
        ae = {}
        for nm in gut: ae.update(AEND[nm])                                                      # bei Konflikt gilt die spaetere (Liste vorab sortiert)
        P = dict(BASIS, **ae); K = kennz(regeln(kandidaten(P), P), kal)
        print("\nKOMBINATION aller Verbesserungen:", ae); print(pd.DataFrame([{"Aenderung": "Kombination", **K}, {"Aenderung": "Basis", **{k: b[k] for k in K}}]).to_string(index=False))
        pd.DataFrame([{"Aenderung": "Kombination: " + " + ".join(gut), **K}]).to_csv("nacht/r602_kombination.csv", index=False)
