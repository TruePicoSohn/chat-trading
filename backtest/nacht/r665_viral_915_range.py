# r665: Vorab nacht/r665_vorab.json (Commit 8931c3a). Virale "72 % Trefferquote"-Regel aus dem PropLens-Reel (Strategy Lab Test 28) auf MNQ-TICKS.
# Range 09:15-09:30 NY, erste 15-Min-Kerze mit Schluss ausserhalb -> Einstieg, Stop anderes Kerzenende, Ziel 0,5 R bzw. 2 R. NUR TICKS (5-s-Raster aus Trades, r648a).
import sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
KOST = 1.74; J2 = pd.Timestamp("2025-11-25")
z = np.load(SP + "mnq5s.npz"); t = z["t"]; O, H, L, C = z["O"], z["H"], z["L"], z["C"]
ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York")
SOD = (ny.hour * 3600 + ny.minute * 60 + ny.second).to_numpy()
DAT = ((ny + pd.Timedelta(hours=6)).tz_localize(None).normalize() - pd.Timestamp("2000-01-01")).days.to_numpy()
WT = ny.weekday.to_numpy()
hm = lambda s: int(s[:2]) * 3600 + int(s[3:]) * 60

# Tagesscheiben 09:00-16:00 NY (Mo-Fr)
TAGE = []
m = (SOD >= hm("09:00")) & (SOD < hm("16:00")) & (WT < 5)
idx = np.flatnonzero(m); grenzen = np.r_[0, np.flatnonzero(np.diff(DAT[idx])) + 1, len(idx)]
for a, b in zip(grenzen[:-1], grenzen[1:]):
    ii = idx[a:b]
    if len(ii) < 500: continue                                          # Halbtag/Luecke mit kaum Daten -> weg
    TAGE.append((int(DAT[ii[0]]), SOD[ii], O[ii], H[ii], L[ii], C[ii]))
DATUM = lambda d: pd.Timestamp("2000-01-01") + pd.Timedelta(days=d)
print(f"Handelstage mit Daten 09:00-16:00: {len(TAGE)} ({DATUM(TAGE[0][0]).date()} .. {DATUM(TAGE[-1][0]).date()})")

def walk(s, o, h, l, c, i0, d, ein, R, k, opt=False):
    """ab Balken i0 (Einstieg zu o[i0]) bis vor 16:00: Stop ein-d*R, Ziel ein+d*k*R. Rueckgabe (pkt_brutto, art, mehrdeutig)."""
    st, zl = ein - d * R, ein + d * k * R
    hs = (l[i0:] <= st) if d == 1 else (h[i0:] >= st)
    hz = (h[i0:] >= zl) if d == 1 else (l[i0:] <= zl)
    js = np.argmax(hs) if hs.any() else 10**9; jz = np.argmax(hz) if hz.any() else 10**9
    if js == 10**9 and jz == 10**9: return d * (c[-1] - ein), "T", False
    mehr = js == jz
    if js < jz or (mehr and not opt):
        ox = o[i0 + js]; fill = min(st, ox) if d == 1 else max(st, ox)     # Luecke durch den Stop -> zur Eroeffnung
        if js == 0: fill = st
        return d * (fill - ein), "S", mehr
    return d * (zl - ein), "Z", mehr

def lauf(rs="09:15", re="09:30", km=15, k=2.0, stopart="kerze", opt=False, gegen=False):
    """je Tag hoechstens 1 Trade. gegen=True: gleiche Einstiegszeit und gleiches R, aber Gegenrichtung (fuer Placebo)."""
    rs_, re_ = hm(rs), hm(re); z_ = []
    for d0, s, o, h, l, c in TAGE:
        a, b = np.searchsorted(s, rs_), np.searchsorted(s, re_)
        if b - a < 30: continue
        rh, rl = h[a:b].max(), l[a:b].min(); e = re_
        while e + km * 60 <= hm("15:45"):
            ka, kb = np.searchsorted(s, e), np.searchsorted(s, e + km * 60); e += km * 60
            if kb <= ka: continue
            cl = c[kb - 1]; d = 1 if cl > rh else (-1 if cl < rl else 0)
            if d == 0: continue
            if kb >= len(s): break
            ein = o[kb]
            stop = (l[ka:kb].min() if d == 1 else h[ka:kb].max()) if stopart == "kerze" else (rl if d == 1 else rh)
            R = d * (ein - stop)
            if R <= 0: break
            dd = -d if gegen else d
            pk, art, mehr = walk(s, o, h, l, c, kb, dd, ein, R, k, opt)
            z_.append((d0, dd, ein, R, pk, pk - KOST, (pk - KOST) / R, art, mehr, s[kb]))
            break
    T = pd.DataFrame(z_, columns=["tag", "d", "ein", "R", "brutto", "netto", "nR", "art", "mehr", "sod_ein"])
    T["datum"] = T.tag.map(DATUM); T["jahr2"] = T.datum >= J2
    return T

pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
def kz(T, name):
    w = (T.netto > 0).mean(); need = (1 / (1 + T.Z_R.iloc[0])) if "Z_R" in T else np.nan
    eq = np.cumsum(T.netto.values * 2); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
    return dict(Regel=name, Trades=len(T), Treffer=round(100 * w, 1), PF_pkt=round(pf(T.netto.values), 2), PF_R=round(pf(T.nR.values), 2),
                Netto_R=round(T.nR.sum(), 1), J1_PF=round(pf(T[~T.jahr2].netto.values), 2), J2_PF=round(pf(T[T.jahr2].netto.values), 2),
                J1_R=round(T[~T.jahr2].nR.sum(), 1), J2_R=round(T[T.jahr2].nR.sum(), 1), USD_1MNQ=round(T.netto.sum() * 2), DD_1MNQ=round(dd),
                R_median_pkt=round(T.R.median(), 1), mehrdeutig=int(T.mehr.sum()))

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40)
    rng = np.random.default_rng(665)
    print("\n=== HAUPTREGEL (Reel) ===")
    erg = {}
    for k in (0.5, 2.0):
        for opt in (False, True):
            T = lauf(k=k, opt=opt); erg[(k, opt)] = T
            r = kz(T, f"{k} R {'optimistisch' if opt else 'Stop zuerst'}")
            w_need = (1 + KOST / T.R.median()) / (1 + k)                 # grob: noetige Trefferquote mit Kosten beim Median-R
            print(r, f"| noetig ~{100 * w_need:.1f} %", "| Ausgang", T.art.value_counts().to_dict())
    T2 = erg[(2.0, False)]; T05 = erg[(0.5, False)]
    print("\nLong/Short (2 R):", {dd: (len(X), round(X.nR.sum(), 1), round(pf(X.netto.values), 2)) for dd, X in T2.groupby("d")})
    print("Einstiegszeit (2 R), Stunde:", T2.groupby(T2.sod_ein // 3600).nR.agg(["count", "sum"]).round(1).to_dict("index"))
    print("Je Kalenderjahr (R netto):", {"0.5R": T05.groupby(T05.datum.dt.year).nR.sum().round(1).to_dict(), "2R": T2.groupby(T2.datum.dt.year).nR.sum().round(1).to_dict()})
    print("Je Monat 2 R (R netto):", T2.groupby(T2.datum.dt.to_period("M")).nR.sum().round(1).to_dict())
    print("Brutto ohne Kosten (2 R): Summe R", round((T2.brutto / T2.R).sum(), 1), "| PF brutto", round(pf(T2.brutto.values), 2),
          "| Kosten je Trade in R (Median)", round((KOST / T2.R).median(), 3))
    # Placebo: gleiche Einstiege und R, Zufallsrichtung
    G = lauf(k=2.0, gegen=True); assert (G.tag.values == T2.tag.values).all()
    a_, b_ = T2.nR.values, G.nR.values; P = np.array([np.where(rng.random(len(a_)) < 0.5, a_, b_).sum() for _ in range(2000)])
    q95 = np.quantile(P, 0.95); share = (P >= a_.sum()).mean()
    print(f"\nPlacebo 2 R (Zufallsrichtung, 2.000x): Median {np.median(P):+.1f} R, 95 % {q95:+.1f} R; echt {a_.sum():+.1f} R; Anteil Placebo >= echt {share:.3f}")
    print(f"Gegenrichtung komplett (2 R): {b_.sum():+.1f} R, PF {pf(G.netto.values):.2f}")
    ok = pf(T2.netto.values) >= 1.2 and pf(T2[~T2.jahr2].netto.values) > 1 and pf(T2[T2.jahr2].netto.values) > 1 and a_.sum() > q95
    print("HAUPTREGEL 2 R:", "BESTANDEN" if ok else "NICHT BESTANDEN")
    # Nachbarn
    print("\n=== NACHBARN (144 Varianten) ===")
    rows = []; plac = []
    for rs, re in (("09:15", "09:30"), ("09:00", "09:30"), ("09:30", "09:45")):
        for km in (5, 10, 15, 30):
            for stopart in ("kerze", "range"):
                for k in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0):
                    T = lauf(rs, re, km, k, stopart); Gg = lauf(rs, re, km, k, stopart, gegen=True)
                    j1, j2 = pf(T[~T.jahr2].netto.values), pf(T[T.jahr2].netto.values)
                    rows.append(dict(range=f"{rs}-{re}", kerze=km, stop=stopart, ziel=k, N=len(T), treffer=round(100 * (T.netto > 0).mean(), 1),
                                     PF=round(pf(T.netto.values), 2), J1=round(j1, 2), J2=round(j2, 2), netto_R=round(T.nR.sum(), 1), usd_1mnq=round(T.netto.sum() * 2)))
                    pz = []
                    for _ in range(50):
                        w = rng.random(len(T)) < 0.5; nt = np.where(w, T.netto.values, Gg.netto.values); j2m = T.jahr2.values
                        pz.append(pf(nt[~j2m]) >= 1.1 and pf(nt[j2m]) >= 1.1)
                    plac.append(pz)
    N_ = pd.DataFrame(rows); N_.to_csv("nacht/r665_nachbarn.csv", index=False)
    beide = (N_.J1 >= 1.1) & (N_.J2 >= 1.1); pl = np.array(plac)
    print(f"Anteil PF >= 1,1 in beiden Jahren: echt {beide.mean():.1%} ({beide.sum()}/144) | Zufallsrichtung Median {np.median(pl.mean(0)):.1%} (5-95 %: {np.quantile(pl.mean(0), 0.05):.1%}-{np.quantile(pl.mean(0), 0.95):.1%})")
    print("je Range:", N_.assign(b=beide).groupby("range").b.mean().round(3).to_dict(), "| je Ziel:", N_.assign(b=beide).groupby("ziel").b.mean().round(3).to_dict())
    print("je Kerze:", N_.assign(b=beide).groupby("kerze").b.mean().round(3).to_dict(), "| je Stop:", N_.assign(b=beide).groupby("stop").b.mean().round(3).to_dict())
    print("Median-PF je Ziel:", N_.groupby("ziel").PF.median().to_dict())
    print("\nBeste 12 nach min(J1, J2):"); print(N_.assign(mn=N_[["J1", "J2"]].min(1)).sort_values("mn", ascending=False).head(12).to_string(index=False))
    print("\nReel-Variante (09:15-09:30, 15 Min, Kerze):"); print(N_[(N_.range == "09:15-09:30") & (N_.kerze == 15) & (N_.stop == "kerze")].to_string(index=False))
    T2.to_csv("nacht/r665_trades_2R.csv", index=False); T05.to_csv("nacht/r665_trades_05R.csv", index=False)
    # Info: Verhaeltnis zu Kern-Bot F5
    if "--f5" in sys.argv:
        import io, contextlib; sys.path.insert(0, "nacht")
        s39 = open("nacht/r639_f5_kontogroesse.py").read().rsplit('if __name__ == "__main__":', 1)[0]; gg = {"__name__": "modul"}
        with contextlib.redirect_stdout(io.StringIO()): exec(s39, gg)
        g2 = gg["g"]["g"]; Pp = dict(g2["BASIS"], eine=False, bBis=720, limit=600.0); TT = g2["kandidaten"](Pp); TAG, MI = gg["g"]["TAG"], gg["g"]["MI"]
        kal = np.array(sorted(set(int(x) for x in np.unique(TAG[MI == 600]) if x >= (pd.Timestamp("2024-11-25") - pd.Timestamp("2000-01-01")).days)))
        f5 = np.array([sum(u for u, _ in tg) for tg in gg["f5_tage"](TT, 3, kal)])
        v = T2.set_index("tag").netto.reindex(kal).fillna(0).values * 2 * 3
        print(f"\nF5 (3 MNQ) vs. 2-R-Regel (3 MNQ), {len(kal)} Tage: Korrelation Tagesergebnis {np.corrcoef(f5, v)[0, 1]:+.2f}; "
              f"Tage beide aktiv {int(((f5 != 0) & (v != 0)).sum())}; F5 Summe {f5.sum():+.0f} $, Regel Summe {v.sum():+.0f} $")
        for nm, x in (("F5", f5), ("F5 + Regel", f5 + v)):
            eq = np.cumsum(x); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
            print(f"  {nm}: Summe {x.sum():+.0f} $, Sharpe {x.mean() / x.std() * np.sqrt(252):.2f}, Rueckgang {dd:.0f} $")
