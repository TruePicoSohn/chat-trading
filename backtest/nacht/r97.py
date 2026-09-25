# Runde 97: MNQ Gap-Fade gruendlich pruefen (einziger Kandidat ueber Muenzwurf-Niveau in r84/r95).
# Regel: Luecke = Eroeffnung 09:30 - Schluss 16:00 Vortag; |Luecke| >= L x (Durchschnitts-Tagesspanne 14 Tage); erste 5m-Kerze 09:30-11:00
# gegen die Luecke mit Koerper >= K x Spanne (Entscheidungskerze), vor Lueckenschluss -> Einstieg; Stop = Tagesextrem seit 09:30.
# Raster: L in 0,10/0,15/0,20/0,30, K in 0,5/0,6/0,7, Zeitfenster bis 10:30/11:00/12:00, Ausstieg 1R/2R/Lueckenschluss/bis Schluss,
# Filter -/ruhiger Vortag. Maerkte MNQ und ES. Jahres-PF, Muenzwurf. Dann Paket-Test (ehrliche 9 und 17) mit Lucid.
import sys, io, contextlib, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, bib
_s = open("nacht/r63.py").read(); exec(_s[_s.index("@numba.njit\ndef sim2"):_s.index("rows = []; SPEICHER")].replace("@numba.njit", "@__import__('numba').njit"))
JG = [pd.Timestamp(f"{y}-01-01", tz="UTC").timestamp() for y in range(2021, 2028)]; RNG = np.random.default_rng(4); rows = []; TR = {}
for m in ("MNQ", "ES"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); N = len(d); nm1 = d.nymin.to_numpy(); tcl = d.t.to_numpy() + 60
    arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    tg = d[nm1 < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")); rng = (tg.H - tg.L).rolling(14).mean().shift()
    ruhig = ((tg.H - tg.L) == (tg.H - tg.L).rolling(7).min()).shift().fillna(False)
    cl16 = d[nm1 == 959].drop_duplicates("tag").set_index("tag").c.shift()
    k = bib.kerzen(d, 5); o, h, l, c = (k[x].to_numpy() for x in "ohlc"); nm = k.nymin.to_numpy(); tz = k.tz.to_numpy()
    tag = d.tag.to_numpy()[np.searchsorted(d.t.to_numpy(), k.t.to_numpy())]
    df = pd.DataFrame({"i": np.arange(len(k)), "tag": tag, "nm": nm})
    for Lg, Kk, bis in itertools.product((0.10, 0.15, 0.20, 0.30), (0.5, 0.6, 0.7), (630, 660, 720)):
        ev = []
        for tg_, g in df[(df.nm >= 570) & (df.nm < bis)].groupby("tag"):
            if tg_ not in cl16.index or not np.isfinite(cl16.get(tg_, np.nan)) or not np.isfinite(rng.get(tg_, np.nan)): continue
            ii = g.i.to_numpy(); gap = o[ii[0]] - cl16[tg_]
            if abs(gap) < Lg * rng[tg_]: continue
            want = -int(np.sign(gap))
            for x_ in ii:
                body = c[x_] - o[x_]; sp = h[x_] - l[x_]
                if (want == 1 and c[x_] >= cl16[tg_]) or (want == -1 and c[x_] <= cl16[tg_]): break
                if sp > 0 and np.sign(body) == want and abs(body) >= Kk * sp:
                    ex = l[ii[0]:x_ + 1].min() if want == 1 else h[ii[0]:x_ + 1].max()
                    ev.append((x_, want, abs(c[x_] - ex) + tick, abs(cl16[tg_] - c[x_]), bool(ruhig.get(tg_, False)))); break
        if len(ev) < 60: continue
        ev = np.array(ev, dtype=float); jm = bib.auf_minute(tcl, tz[ev[:, 0].astype(int)]); ok = jm < N - 1; ev = ev[ok]; jm = jm[ok]
        for (fn, fm), (en, zf), zuf in itertools.product((("-", np.ones(len(ev), bool)), ("ruhiger Vortag", ev[:, 4] > 0)),
                                                       (("1R", lambda e_: e_[:, 2]), ("2R", lambda e_: 2 * e_[:, 2]), ("Lueckenschluss", lambda e_: e_[:, 3]), ("bis Schluss", lambda e_: np.zeros(len(e_)))),
                                                       (False, True)):
            x = ev[fm]; j_ = jm[fm]
            if len(x) < 60: continue
            dr = x[:, 1].astype(np.int64) if not zuf else RNG.choice(np.array([-1, 1]), size=len(x))
            out = sim2(*arr, j_.astype(np.int64), dr, x[:, 2], zf(x), 0.0, tick, pv, 1.24); okk = ~np.isnan(out[:, 0]); R = out[okk, 0]; te = out[okk, 2]
            y = np.searchsorted(JG, te, side="right") + 2020
            rows.append(dict(m=m, luecke=Lg, koerper=Kk, bis=f"{bis // 60}:{bis % 60:02d}", filter=fn, ausstieg=en, zufall=zuf, n=len(R), pf=scalp.pf(R),
                             **{f"pf{yy}": scalp.pf(R[y == yy]) if (y == yy).sum() >= 5 else np.nan for yy in range(2021, 2027)}))
            if not zuf: TR[(m, Lg, Kk, bis, fn, en)] = pd.DataFrame({"t_ein": out[okk, 1], "t_aus": te, "R": R, "stop": x[:, 2][okk]})
    print(m, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r97.pkl"); pd.to_pickle(TR, "nacht/r97_tr.pkl"); pd.set_option("display.width", 250)
yc = [f"pf{y}" for y in range(2021, 2027)]; e["min_jahr"] = e[yc[1:]].min(axis=1); e["jahre_ueber_1"] = (e[yc] > 1).sum(axis=1)
for (m, zuf), g in e.groupby(["m", "zufall"]):
    print(f"\n{m} {'MUENZWURF' if zuf else 'echt'}: {len(g)} Varianten | Median-PF {g.pf.median():.2f} | Anteil PF > 1: {(g.pf > 1).mean():.0%} | Anteil alle 6 Jahre > 1: {(g.jahre_ueber_1 == 6).mean():.0%}")
    if not zuf: print(g.sort_values("min_jahr", ascending=False).head(8)[["luecke", "koerper", "bis", "filter", "ausstieg", "n", "pf"] + yc].to_string(index=False, float_format=lambda v: f"{v:.2f}"))
