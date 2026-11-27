# r666: Vorab nacht/r666_vorab.json (Commit dd13c01). Kern-Bot Fassung 5 mit den Erkenntnissen aus r665 (Vor-Eroeffnungs-Range, weiter Stop, spaete Einstiege)
# und GNF (Nachtrichtung) verbessern. NUR TICKS: 1-Min-Kerzen aus MNQ-Ticks, Pine-Nachbau r600/r602 (Kosten 1,24 Pkt + 1 Tick Schlupf), 2024-11-25..2026-11-24.
import sys, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; exec(open("nacht/r602_verbessern.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
O, H, L, C, MI, TAG, WT = (g[k] for k in ("O", "H", "L", "C", "MI", "TAG", "WT")); pfad, ausstieg, regeln, kennz, BASIS = (g[k] for k in ("pfad", "ausstieg", "regeln", "kennz", "BASIS"))
TK, KOM = 0.25, 1.24
P5 = dict(BASIS, bBis=720, limit=600.0, eine=True, maxT=3, qty=3)
KAL = np.array(sorted(set(int(t) for t in np.unique(TAG[MI == 600]) if t >= (pd.Timestamp("2024-11-25") - pd.Timestamp("2000-01-01")).days)))
RANGES = (540, 555, 560); NACHT = (1080, 1200, 1320)

# Abend-Indizes je Kalendertag fuer die Nachtbewegung (erster Balken ab 18:00 / 20:00 / 22:00)
_u, _st = np.unique(TAG, return_index=True); _en = np.r_[_st[1:], len(TAG)]
ABEND = {nm: {} for nm in NACHT}
for t_, a_, b_ in zip(_u, _st, _en):
    for nm in NACHT:
        q = np.flatnonzero(MI[a_:b_] >= nm)
        if len(q): ABEND[nm][int(t_)] = a_ + int(q[0])
ABEND_TAGE = {nm: np.array(sorted(ABEND[nm])) for nm in NACHT}

def tages_richtung(ii, rh, rl, km):
    """erste km-Min-Kerze ab 09:30 (Ende <= 15:45) mit Schluss ausserhalb der Range -> (Richtung, Ende-Minute) oder (0, None)"""
    s = 570
    while s + km <= 945:
        kk = ii[(MI[ii] >= s) & (MI[ii] < s + km)]; s += km
        if len(kk) == 0: continue
        cl = C[kk[-1]]
        if cl > rh: return 1, s, kk
        if cl < rl: return -1, s, kk
    return 0, None, None

def kandidaten2(P, c_regel=None, a_rangestop=None):
    """wie r602 kandidaten (Fassung 5), plus Info-Spalten fuer die Filter; optional A mit Stop an der Range-Gegenseite (Ziel a_rangestop R)
    und/oder Teil C (Reel-Regel: dict(rs, km, stop, k))."""
    tr = []; spannen = []; vor = None
    for tag, a, b in zip(_u, _st, _en):
        ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]; atr = np.mean(spannen[-14:]) if len(spannen) >= 14 else np.nan
        if len(r) and WT[a] < 5 and np.isfinite(atr) and vor is not None:
            ex = ii[(MI[ii] < 955) & (MI[ii] + 1 >= 955)]; ende = int(ex[0]) + 1 if len(ex) and ex[0] + 1 < b else int(r[-1])
            rng_ = {}
            for rs in RANGES:
                pr = ii[(MI[ii] >= rs) & (MI[ii] < 570)]
                rng_[rs] = (H[pr].max(), L[pr].min()) if len(pr) >= 5 else (np.nan, np.nan)
            vorab9 = ii[MI[ii] == 569]; c929 = C[vorab9[0]] if len(vorab9) else np.nan
            nacht = {}
            for nm in NACHT:
                at = ABEND_TAGE[nm]; p = np.searchsorted(at, tag) - 1
                nacht[nm] = (c929 - O[ABEND[nm][int(at[p])]]) if p >= 0 and tag - at[p] <= 3 and np.isfinite(c929) else np.nan
            info = {f"rh{rs}": rng_[rs][0] for rs in RANGES} | {f"rl{rs}": rng_[rs][1] for rs in RANGES} | {f"n{nm}": nacht[nm] for nm in NACHT}
            tr_ = {}
            for rs, km in ((555, 15), (540, 15), (555, 10)):
                rh, rl = rng_[rs]; tr_[(rs, km)] = tages_richtung(ii, rh, rl, km)[:2] if np.isfinite(rh) else (0, None)
            for (rs, km), (D, e_mi) in tr_.items(): info[f"D{rs}_{km}"] = D; info[f"E{rs}_{km}"] = e_mi if e_mi is not None else 9999
            # ---- A (Eroeffnungsimpuls) ----
            ja = ii[MI[ii] == 584]
            if len(ja) and MI[r[0]] == 570 and ja[0] + 1 < b:
                j = int(ja[0]); mv = C[j] - O[r[0]]
                if abs(mv) > P["aK"] * atr:
                    d = int(np.sign(mv))
                    if a_rangestop is None:
                        R = P["aStop"] * atr; sl = C[j] - d * R; kz_ = P["aZiel"]
                    else:
                        rh, rl = rng_[555]; sl = rl if d == 1 else rh; R = d * (C[j] - sl); kz_ = a_rangestop
                    if np.isfinite(R) and 4 <= R <= P["rMax"]:
                        tp = C[j] + d * kz_ * R; e = O[j + 1] + d * TK
                        p, kx = ausstieg(j + 1, e, d, sl, tp, ende)
                        tr.append(dict(tag=tag, bot="A", d=d, j_ein=j + 1, j_aus=kx, pkt=p - KOM, R=abs(e - sl), c944=C[j], mi_ein=MI[j + 1], **info))
            # ---- B (Vortages-Ausbruch) ----
            vorher = ii[MI[ii] == 569]; fen = ii[(MI[ii] >= 570) & (MI[ii] < P["bBis"])]
            RB = min(max(P["bStop"] * atr, 4), P["rMax"])
            for lv, d in ((vor[0], 1), (vor[1], -1)):
                if len(vorher) and ((d == 1 and C[vorher[0]] >= lv) or (d == -1 and C[vorher[0]] <= lv)): continue
                hit = fen[H[fen] >= lv] if d == 1 else fen[L[fen] <= lv]
                if len(hit) == 0: continue
                k = int(hit[0]); se = lv + d * TK
                if (d == 1 and H[k] < se) or (d == -1 and L[k] > se): continue
                pp = pfad(O[k], H[k], L[k], C[k])
                if (d == 1 and O[k] >= se) or (d == -1 and O[k] <= se): e0 = O[k]; pe = list(pp)
                else:
                    q = next(q for q in range(1, 4) if (d == 1 and pp[q] >= se) or (d == -1 and pp[q] <= se)); e0 = se; pe = [se] + list(pp[q:])
                e = e0 + d * TK; sl = se - d * RB; tp = se + d * P["bZiel"] * RB
                p, kx = ausstieg(k, e, d, sl, tp, ende, pfad_ein=pe)
                tr.append(dict(tag=tag, bot="B", d=d, j_ein=k, j_aus=kx, pkt=p - KOM, R=abs(e - sl), c944=np.nan, mi_ein=MI[k], **info))
            # ---- C (Reel-Regel) ----
            if c_regel is not None:
                rh, rl = rng_[c_regel["rs"]]
                if np.isfinite(rh):
                    D, e_mi, kk = tages_richtung(ii, rh, rl, c_regel["km"])
                    if D != 0 and kk[-1] + 1 < b and kk[-1] + 1 <= ende:
                        j = int(kk[-1]); d = D
                        sl = (L[kk].min() if d == 1 else H[kk].max()) if c_regel["stop"] == "kerze" else (rl if d == 1 else rh)
                        R = d * (C[j] - sl)
                        if 4 <= R <= P["rMax"]:
                            tp = C[j] + d * c_regel["k"] * R; e = O[j + 1] + d * TK
                            p, kx = ausstieg(j + 1, e, d, sl, tp, ende)
                            tr.append(dict(tag=tag, bot="C", d=d, j_ein=j + 1, j_aus=kx, pkt=p - KOM, R=abs(e - sl), c944=np.nan, mi_ein=MI[j + 1], **info))
        if len(r): spannen.append(H[r].max() - L[r].min()); vor = (H[r].max(), L[r].min())
    T = pd.DataFrame(tr).dropna(subset=["pkt"])
    T["o"] = T.bot.map({"A": 0, "B": 1, "C": 2}); return T.sort_values(["tag", "j_ein", "o"], kind="mergesort").reset_index(drop=True)

def ev(T, P=P5):
    X = regeln(T, P); K = kennz(X, KAL); return K, X

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30); rng = np.random.default_rng(666)
    T0 = kandidaten2(P5); K0, X0 = ev(T0)
    print("BASIS Fassung 5:", K0)
    print("Info Long/Short (Kandidaten, Pkt netto je MNQ):", T0.groupby(["bot", "d"]).pkt.agg(["count", "sum", "mean"]).round(1).to_dict("index"))
    J2 = g["J2"]; zeilen = []
    def zeile(nm, T, typ, gruppe):
        K, _ = ev(T); zeilen.append(dict(Variante=nm, Gruppe=gruppe, Typ=typ, **K)); return K
    # Filter (Teilmengen der Basis-Kandidaten)
    A = T0.bot == "A"; B = T0.bot == "B"
    def v1(rs): return ~A | ((T0.d == 1) & (T0.c944 > T0[f"rh{rs}"])) | ((T0.d == -1) & (T0.c944 < T0[f"rl{rs}"]))
    def v3(nm): return ~A | (np.sign(T0[f"n{nm}"]) == T0.d) | T0[f"n{nm}"].isna()
    def v4(rs, km): return ~B | ~((T0[f"D{rs}_{km}"] == -T0.d) & (T0.mi_ein >= T0[f"E{rs}_{km}"]))
    def v7(bis): return ~B | (T0.mi_ein < bis)
    FILTER = {"V1": (v1(555), [v1(540), v1(560)], "A"), "V3": (v3(1200), [v3(1080), v3(1320)], "A"),
              "V4": (v4(555, 15), [v4(540, 15), v4(555, 10)], "B"), "V7": (v7(660), [v7(630), v7(690)], "B")}
    for nm, (m, nb, teil) in FILTER.items():
        zeile(nm, T0[m], "Filter", nm)
        for i_, mm in enumerate(nb): zeile(f"{nm} Nachbar {i_ + 1}", T0[mm], "Nachbar", nm)
    # neue Kandidaten
    zeile("V2", kandidaten2(P5, a_rangestop=2.0), "Aenderung", "V2")
    for k in (1.5, 2.5): zeile(f"V2 Nachbar Ziel {k}R", kandidaten2(P5, a_rangestop=k), "Nachbar", "V2")
    TC = {}
    for nm, cr in (("V5", dict(rs=555, km=15, stop="kerze", k=2.0)), ("V5 Nachbar Ziel 1.5R", dict(rs=555, km=15, stop="kerze", k=1.5)),
                   ("V5 Nachbar Ziel 2.5R", dict(rs=555, km=15, stop="kerze", k=2.5)), ("V5b", dict(rs=555, km=10, stop="range", k=3.0))):
        TC[nm] = kandidaten2(P5, c_regel=cr); zeile(nm, TC[nm], "Nachbar" if "Nachbar" in nm else "Aenderung", nm.split()[0])
    R_ = pd.DataFrame(zeilen)
    R_["beide_Jahre"] = (R_["Sharpe J1"] > K0["Sharpe J1"]) & (R_["Sharpe J2"] > K0["Sharpe J2"])
    print("\n" + R_.to_string(index=False))
    # Zufallsfilter
    print("\nZufallsfilter (300x je Filter, gleich viele Trades desselben Teils weg):")
    zuf = {}
    for nm, (m, nb, teil) in FILTER.items():
        weg = int((~m).sum()); pool = np.flatnonzero((T0.bot == teil).values); gains = []
        for _ in range(300):
            drop = rng.choice(pool, weg, replace=False); mm = np.ones(len(T0), bool); mm[drop] = False
            gains.append(ev(T0[mm])[0]["Sharpe ges"] - K0["Sharpe ges"])
        echt = float(R_.loc[R_.Variante == nm, "Sharpe ges"].iloc[0] - K0["Sharpe ges"]); q95 = float(np.quantile(gains, 0.95)); zuf[nm] = echt > q95
        print(f"  {nm}: {weg} Trades weg, Sharpe-Gewinn echt {echt:+.2f}, Zufall Median {np.median(gains):+.2f}, 95 % {q95:+.2f} -> {'besser als Zufall' if zuf[nm] else 'NICHT besser als Zufall'}")
    print("\nURTEIL:")
    gut = []
    for gr in ("V1", "V2", "V3", "V4", "V5", "V5b", "V7"):
        z = R_[(R_.Gruppe == gr) & (R_.Typ != "Nachbar")].iloc[0]; nb = R_[(R_.Gruppe == gr) & (R_.Typ == "Nachbar")]
        c1 = bool(z.beide_Jahre); c2 = bool((nb["Sharpe ges"] >= K0["Sharpe ges"]).all()) if len(nb) else None; c3 = zuf.get(gr, None)
        ok = c1 and (c2 is not False) and (c3 is not False) and gr != "V5b"
        print(f"  {gr}: beide Jahre {c1}, Nachbarn {c2}, Zufall {c3} -> {'UEBERNEHMEN' if ok else 'nein'}{' (V5b nur Vorbehalt)' if gr == 'V5b' and c1 else ''}")
        if ok: gut.append(gr)
    R_.to_csv("nacht/r666_varianten.csv", index=False)
    print("\nUebernommen:", gut if gut else "keine -> Fassung 5 bleibt")
    pd.Series(gut, dtype=str).to_csv("nacht/r666_uebernommen.csv", index=False)
