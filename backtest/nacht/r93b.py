# Runde 93b: wie 93, Stop-Puffer 0,5 / 1,0 ATR hinter dem Docht (93: 0,1 ATR), 5m/15m.
# Runde 93: Nutzer-Strategie "Volumenprofil-Umkehr": nur innerhalb des Vortags-Volumenprofils handeln, Einstieg = Swing Failure Pattern (SFP)
# an einem Key-Level, immer Umkehr zurueck zum naechsten Key-Level.
#  Levels (Vortag, aus 1m-Volumen): VAH, POC, VAL; Variante zusaetzlich Vortageshoch/-tief (PDH/PDL).
#  SFP Short an Level L: Kerze mit Hoch > L, Schluss < L, vorheriger Schluss < L (Stich von unten, Rueckfall).  Long spiegelbildlich.
#  "Nur im Profil": Einstiegskurs zwischen VAL und VAH. Stop = Dochtspitze + Puffer. Ziel = naechstes Key-Level in Umkehrrichtung (T1) bzw. uebernaechstes (T2).
#  Nur erster SFP je Level und Tag, Chance/Risiko >= 1 (Ziel-Abstand >= Stop-Abstand), Zeitfenster 03:00-15:00 NY (Variante nur NY 08:30-15:00).
#  Kontrollen: Muenzwurf-Richtung und Gegenrichtung (Ausbruch statt Umkehr, gleiches Ziel/Stop-Verhaeltnis). Zeitraeume 2021-23 | 01/24-06/25 | 07/25-09/26.
import sys, itertools, numpy as np, pandas as pd, numba; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, bib, neu87
_s = open("nacht/r63.py").read(); exec(_s[_s.index("@numba.njit\ndef sim2"):_s.index("rows = []; SPEICHER")].replace("@numba.njit", "@numba.njit"))
VPBIN = {"MGC": 1.0, "MNQ": 5.0, "ES": 2.5, "MCL": 0.05, "BTC": 25.0}
T24, T257 = (pd.Timestamp(x, tz="UTC").timestamp() for x in ("2024-01-01", "2025-07-01")); RNG = np.random.default_rng(9); rows = []
for m in ("MGC", "MNQ", "ES", "MCL", "BTC"):
    tick, pv = markt.SPEC[m]; FEE = 6.0 if m == "BTC" else 1.24
    d = markt.lade(m).reset_index(drop=True); N = len(d); tcl = d.t.to_numpy() + 60
    arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    L = neu87.profil(d, VPBIN[m]); tg = d[d.nymin < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")).shift()
    LV = {"VAH": d.tag.map(L.vah).to_numpy(), "POC": d.tag.map(L.poc).to_numpy(), "VAL": d.tag.map(L.val).to_numpy(), "PDH": d.tag.map(tg.H).to_numpy(), "PDL": d.tag.map(tg.L).to_numpy()}
    for tfm, puf in itertools.product((5, 15), (0.5, 1.0)):
        k = d.assign(tz=d.t + 60) if tfm == 1 else bib.kerzen(d, tfm)
        o, h, l, c = (k[x].to_numpy() for x in "ohlc"); nm = k.nymin.to_numpy(); tz = k.tz.to_numpy().astype(np.int64)
        ik = np.searchsorted(d.t.to_numpy(), k.t.to_numpy()); tag = d.tag.to_numpy()[ik]; lv = {n_: v[ik] for n_, v in LV.items()}
        pc = np.r_[np.nan, c[:-1]]; A = neu87._atr(h, l, c)
        for mit_pd in (False, True):
            names = ["VAH", "POC", "VAL"] + (["PDH", "PDL"] if mit_pd else [])
            M = np.vstack([lv[n_] for n_ in names])                                    # Level-Matrix (Level x Kerze)
            sig = []
            for li, n_ in enumerate(names):
                L_ = M[li]
                sh = (h > L_) & (c < L_) & (pc < L_); lo = (l < L_) & (c > L_) & (pc > L_)
                for dr, msk in ((-1, sh), (1, lo)):
                    j = np.flatnonzero(msk & (nm >= 180) & (nm < 900) & np.isfinite(L_))
                    if not len(j): continue
                    j = pd.Series(j).groupby(tag[j]).first().to_numpy()                # erster SFP je Level und Tag
                    ext = h[j] if dr == -1 else l[j]; st = abs(ext - c[j]) + puf * A[j] + tick
                    # Ziele: Levels in Umkehrrichtung sortiert (naechstes = T1, uebernaechstes = T2)
                    diff = (M[:, j] - c[j]) * dr; diff = np.where(diff > 2 * tick, diff, np.nan)
                    srt = np.sort(diff, axis=0); t1 = srt[0]; t2 = np.where(np.isfinite(srt[1]), srt[1], srt[0]) if len(names) > 1 else t1
                    im = (c[j] <= lv["VAH"][j]) & (c[j] >= lv["VAL"][j])                  # nur innerhalb des Vortags-Profils
                    sig.append(pd.DataFrame({"j": j, "dr": dr, "st": st, "t1": t1, "t2": t2, "lvl": n_, "im": im, "nm": nm[j]}))
            if not sig: continue
            S = pd.concat(sig).dropna(subset=["t1"]).sort_values("j")
            for (zn, zc), (fn, fm), art in itertools.product((("Ziel naechstes Level", "t1"), ("Ziel uebernaechstes Level", "t2")),
                                                            (("nur im Profil, 03-15 Uhr", S.im), ("nur im Profil, NY 08:30-15 Uhr", S.im & (S.nm >= 510)), ("ueberall, 03-15 Uhr", S.im | True)),
                                                            ("Umkehr (Strategie)", "Muenzwurf", "Gegenrichtung (Ausbruch)")):
                x = S[fm & (S[zc] >= S.st)]                                                   # Chance/Risiko >= 1
                if len(x) < 60: continue
                jm = bib.auf_minute(tcl, tz[x.j.to_numpy()]); ok = jm < N - 1; x = x[ok]; jm = jm[ok]
                dr = x.dr.to_numpy().astype(np.int64)
                if art == "Muenzwurf": dr = RNG.choice(np.array([-1, 1]), size=len(dr))
                if art.startswith("Gegen"): dr = -dr
                o_ = np.argsort(jm, kind="stable")
                out = sim2(*arr, jm[o_].astype(np.int64), dr[o_], x.st.to_numpy()[o_], x[zc].to_numpy()[o_], 0.0, tick, pv, FEE)
                okk = ~np.isnan(out[:, 0]); R = out[okk, 0]; te = out[okk, 2]
                if len(R) < 60: continue
                P = lambda a_, b_: scalp.pf(R[(te >= a_) & (te < b_)]) if ((te >= a_) & (te < b_)).sum() >= 5 else np.nan
                rows.append(dict(m=m, tf=tfm, puffer=puf, levels="VAH/POC/VAL + PDH/PDL" if mit_pd else "VAH/POC/VAL", ziel=zn, filter=fn, art=art, n=len(R), wr=(R > 0).mean(),
                                 pf=scalp.pf(R), pf_21_23=P(0, T24), pf_24_H125=P(T24, T257), pf_test=P(T257, 2e10), R_je_trade=R.mean()))
        print(m, tfm, puf, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r93b.pkl"); pd.set_option("display.width", 260); F = lambda v: f"{v:.2f}"
print("\n== Mittlerer PF je Art und Stop-Puffer"); print(e.groupby(["puffer", "art"])[["pf", "pf_21_23", "pf_24_H125", "pf_test", "wr"]].median().to_string(float_format=F))
s = e[e.art.str.startswith("Umkehr")]
print("\n== Strategie je Markt (Median ueber Varianten)"); print(s.groupby("m")[["n", "wr", "pf", "pf_21_23", "pf_24_H125", "pf_test"]].median().to_string(float_format=F))
b = s[(s.pf_21_23 >= 1.2) & (s.pf_24_H125 >= 1.2) & (s.pf_test >= 1.2)]
print(f"\n== Varianten mit PF >= 1,2 in ALLEN 3 Zeitraeumen: {len(b)} von {len(s)} (Muenzwurf: {len(e[(e.art == 'Muenzwurf') & (e.pf_21_23 >= 1.2) & (e.pf_24_H125 >= 1.2) & (e.pf_test >= 1.2)])})")
print(s.sort_values("pf", ascending=False).head(15)[["m", "tf", "puffer", "levels", "ziel", "filter", "n", "wr", "pf", "pf_21_23", "pf_24_H125", "pf_test"]].to_string(index=False, float_format=F))
