# r601: Nutzer: "was wenn du Fassung 3 testest? da war PF 3,7 auf 2-Min-Kerzen" - Fassung 3 im 2-Min-Chart = praktisch NUR Bot B (A loeste dort nie aus).
# Test NUR auf 2 Jahren MNQ-Ticks (Kerzen aus Ticks): B allein (1-Min und 2-Min-Kerzen), A allein, A+B (Fassung 4), je 3 MNQ, Pine-Regeln (nur eine Position,
# Tageslimit 900 $), Ausfuehrung wie r600 (TradingView-Broker-Emulator, 1 Tick Schlupf, 1,24 Pkt Kommission). Dazu: Zeitfenster 02.-19.11.2026 (TV-Export) und Halbjahre.
import sys, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; exec(open("nacht/r600_pine_nachbau.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9); TK = 0.25; KOM = 1.24

def kerzen(minuten):
    """Kerzen aus tick_1m_db zusammenfassen (Grenzen ab Epoche -> 09:30 NY ist Grenze fuer 1/2/3/5 Min)."""
    K = pd.read_parquet("daten/tick_1m_db.parquet"); K["b"] = K.t // (60 * minuten) * (60 * minuten)
    A = K.groupby("b").agg(o=("o_adj", "first"), h=("h_adj", "max"), l=("l_adj", "min"), c=("c_adj", "last")).reset_index()
    ny = pd.to_datetime(A.b, unit="s", utc=True).dt.tz_convert("America/New_York")
    return (A.o.to_numpy(), A.h.to_numpy(), A.l.to_numpy(), A.c.to_numpy(), (ny.dt.hour * 60 + ny.dt.minute).to_numpy(),
            ((ny.dt.tz_localize(None).dt.normalize() - pd.Timestamp("2000-01-01")) // pd.Timedelta("1D")).to_numpy(), ny.dt.weekday.to_numpy())

def lauf(minuten, mit_a, mit_b):
    """Pine-Logik (Fassung 4) auf Kerzen der Groesse 'minuten'; A = Kerze, in der 09:45 liegt; B wie Pine; Ausstieg Kerze, in der 15:55 liegt."""
    O, H, L, C, MI, TAG, WT = kerzen(minuten); g.update(O=O, H=H, L=L, C=C, MI=MI, TAG=TAG, WT=WT)
    tr = []; spannen = []; vor = None; u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]
    for tag, a, b in zip(u, st, en):
        ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]; atr = np.mean(spannen[-14:]) if len(spannen) >= 14 else np.nan
        if len(r) and WT[a] < 5 and np.isfinite(atr) and vor is not None:
            ex = ii[(MI[ii] < 955) & (MI[ii] + minuten >= 955)]; ende = int(ex[0]) + 1 if len(ex) and ex[0] + 1 < b else int(r[-1])
            ja = ii[(MI[ii] < 585) & (MI[ii] + minuten >= 585)]
            if mit_a and len(ja) and MI[r[0]] == 570 and ja[0] + 1 < b:
                j = int(ja[0]); mv = C[j] - O[r[0]]
                if abs(mv) > 0.15 * atr:
                    d = int(np.sign(mv)); R = 0.25 * atr
                    if 4 <= R <= 150:
                        sl = C[j] - d * R; tp = C[j] + d * 2 * R; e = O[j + 1] + d * TK; p, kx = g["ausstieg"](j + 1, e, d, sl, tp, ende)
                        tr.append(dict(tag=tag, bot="A", d=d, j_ein=j + 1, j_aus=kx, pkt=p - KOM))
            if mit_b:
                vorher = ii[(MI[ii] < 570) & (MI[ii] + minuten >= 570)]; fen = ii[(MI[ii] >= 570) & (MI[ii] < 900)]; RB = min(max(0.3 * atr, 4), 150)
                for lv, d in ((vor[0], 1), (vor[1], -1)):
                    if len(vorher) and ((d == 1 and C[vorher[0]] >= lv) or (d == -1 and C[vorher[0]] <= lv)): continue
                    hit = fen[H[fen] >= lv] if d == 1 else fen[L[fen] <= lv]
                    if len(hit) == 0: continue
                    k = int(hit[0]); se = lv + d * TK
                    if (d == 1 and H[k] < se) or (d == -1 and L[k] > se): continue
                    pp = g["pfad"](O[k], H[k], L[k], C[k])
                    if (d == 1 and O[k] >= se) or (d == -1 and O[k] <= se): e0 = O[k]; pe = list(pp)
                    else:
                        q = next(q for q in range(1, 4) if (d == 1 and pp[q] >= se) or (d == -1 and pp[q] <= se)); e0 = se; pe = [se] + list(pp[q:])
                    p, kx = g["ausstieg"](k, e0 + d * TK, d, se - d * RB, se + d * 2 * RB, ende, pfad_ein=pe)
                    tr.append(dict(tag=tag, bot="B", d=d, j_ein=k, j_aus=kx, pkt=p - KOM))
        if len(r): spannen.append(H[r].max() - L[r].min()); vor = (H[r].max(), L[r].min())
    T = pd.DataFrame(tr).dropna(); return g["mit_regeln"](T, True, 900)

def kennz(nm, X):
    m = (X.pkt * 6).groupby((pd.Timestamp("2000-01-01") + pd.to_timedelta(X.tag, unit="D")).dt.strftime("%Y-%m")).sum(); y = (X.pkt * 6).groupby(X.tag).sum()
    hj = g["np"].searchsorted([(pd.Timestamp(x) - pd.Timestamp("2000-01-01")).days for x in ("2025-05-24", "2025-11-23", "2026-05-24")], X.tag.to_numpy(), side="right")
    nov = X[(X.tag >= (pd.Timestamp("2026-11-02") - pd.Timestamp("2000-01-01")).days) & (X.tag <= (pd.Timestamp("2026-11-19") - pd.Timestamp("2000-01-01")).days)]
    return {"Variante (3 MNQ je Bot)": nm, "Trades": len(X), "PF 2 Jahre": round(pf(X.pkt.values), 2), **{f"PF H{h + 1}": round(pf(X.pkt.values[hj == h]), 2) for h in range(4)},
            "Monat Mittel $": round(m.sum() / 24), "Monate positiv %": round(100 * (m > 0).mean()), "max. Rueckgang $": round((y.cumsum() - y.cumsum().cummax()).min()),
            "02.-19.11.: Trades": len(nov), "02.-19.11.: PF": round(pf(nov.pkt.values), 2), "02.-19.11.: $": round(nov.pkt.sum() * 6)}

if __name__ == "__main__":
    pd.set_option("display.width", 250); z = []
    for nm, mn, a, b in (("NUR B, 2-Min (= Fassung 3 bei dir)", 2, False, True), ("NUR B, 1-Min", 1, False, True), ("NUR A, 1-Min", 1, True, False),
                         ("A + B, 1-Min (Fassung 4)", 1, True, True), ("A + B, 2-Min (Fassung 4)", 2, True, True)):
        z.append(kennz(nm, lauf(mn, a, b))); print(z[-1]["Variante (3 MNQ je Bot)"], "fertig", flush=True)
    R = pd.DataFrame(z); print(R.to_string(index=False)); R.to_csv("nacht/r601_nur_b.csv", index=False)
