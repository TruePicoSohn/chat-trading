# r564b: Malaysian SnR (1h/4h/Tag) NEU mit der geprueften Maschine (ict_lib v2, ATR-Fehler behoben) auf ECHTEN MNQ-Minuten (Databento 2019-2026, angepasst).
# S1 fresh-Abpraller, S2 Flip-Retest (Limit am Level, Fuellung erst 1 Tick durch), S3 Naehe-Filter, S4 Storyline-Filter fuer die ICT-Setups aus r563b.
import sys, os, itertools; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
import ict_lib as I
exec(open("nacht/r563b_luxalgo_ict_v2.py").read().split('if __name__ == "__main__":')[0])
M = {}
for tfm, name in ((60, "1h"), (240, "4h"), (1440, "Tag")):
    o, h, l, c, i0h, endh, atr = I.htf_kerzen(D, tfm); M[name] = I.msnr(o, h, l, c, endh, atr, H, L, C, 120)
    print(f"MSNR {name}: Beruehrungen fresh {int((M[name][3] == 0).sum())}, nach Flip {int((M[name][3] == 1).sum())}", flush=True)
zeilen = []
for name, art, sitz, sf, rr in itertools.product(("1h", "4h", "Tag"), (0, 1), ("RTH 09:30-15:00", "alle 02-15 NY"), (0.15, 0.3), (1.0, 2.0, 3.0)):
    ev_i, ev_lv, ev_ro, ev_art, ev_atr = M[name][:5]
    mi = MI[ev_i]; m = (ev_art == art) & (WT[ev_i] < 5) & np.isfinite(ev_atr)
    m &= ((mi >= 570) & (mi < 900)) if sitz.startswith("RTH") else ((mi >= 120) & (mi < 900))
    k = np.flatnonzero(m)
    if len(k) < 50: continue
    d = ev_ro[k].astype(np.int64); e = ev_lv[k]; R = np.clip(sf * ev_atr[k], 5, 140); s = e - d * R
    out, fi, ex = I.sim(ev_i[k].astype(np.int64), d, np.zeros(len(k), np.int64), e, s, np.full(len(k), rr), ev_i[k].astype(np.int64) + 1, O, H, L, C, MI, TAG, KOST)
    ok = fi >= 0; jj = JAHR[fi[ok]]
    for v, vn in ((0, "mit"), (1, "gegen")):
        x = out[ok, v]; mm = ~np.isnan(x); x, j_ = x[mm], jj[mm]
        if len(x) < 40: continue
        zeilen.append({"HTF": name, "Art": "S1 fresh-Abpraller" if art == 0 else "S2 Flip-Retest", "Sitzung": sitz, "Stop xATR": sf, "Ziel": f"{rr:g}R", "Richtung": vn,
                       "N": len(x), "N/J": round(len(x) / 7.5), "Pkt/Trade": round(x.mean(), 2), "PF": round(pf(x), 2), "PF 19-22": round(pf(x[j_ <= 2022]), 2),
                       "PF 23-26": round(pf(x[j_ >= 2023]), 2), "Jahre+": int(sum(x[j_ == y].sum() > 0 for y in range(2019, 2027)))})
S12 = pd.DataFrame(zeilen); S12.to_csv("nacht/r564b_msnr_s12_echt.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200)
print("\n=== S1/S2 MSNR allein (echter MNQ) ===")
for vn in ("mit", "gegen"):
    X = S12[S12.Richtung == vn]; b = (X["PF 19-22"] >= 1.1) & (X["PF 23-26"] >= 1.1) & (X.N >= 100)
    print(f"{vn:6s}: {len(X)} Varianten | beide Haelften >= 1,1: {b.sum()} | Median-PF {X.PF.median():.2f}")
print(S12.groupby(["HTF", "Art", "Richtung"]).PF.median().unstack().round(2).to_string())
print("\n=== S3/S4 Filter fuer ICT-Setups (echter MNQ) ===")
ICT = [("F", 5, "NY 09:30-12", "swing", 3.0, None), ("F", 5, "NY 09:30-12", "swing", 2.0, None), ("D", 1, None, "gegen", 2.0, 30),
       ("A", 5, "NY 09:30-12", "swing", 2.0, None), ("B", 5, "NY 09:30-12", "swing", 2.0, "retest"), ("C", 5, None, "mitte", 2.0, 15)]
zeilen = []
for (m_, tf, sz, st, rr, ex) in ICT:
    su = setups(m_, tf, sz, st, rr, ex)
    P, D_, T_, E_, S_, RR_, A_ = su; pi = np.minimum(P - 1, len(C) - 1); E_eff = np.where(T_ == 1, C[pi], E_)
    def lauf(mask, txt):
        if mask.sum() < 30: return
        out, fi, ex_ = I.sim(P[mask], D_[mask], T_[mask], E_[mask], S_[mask], RR_[mask], A_[mask], O, H, L, C, MI, TAG, KOST)
        ok = fi >= 0; x = out[ok, 0]; jj = JAHR[fi[ok]]; mm = ~np.isnan(x); x, jj = x[mm], jj[mm]
        if len(x) < 20: return
        zeilen.append({"ICT": f"{m_} {tf}m {sz or 'ORB'} {st} {rr:g}R {ex or ''}", "Filter": txt, "N/J": round(len(x) / 7.5), "Pkt/Trade": round(x.mean(), 2),
                       "PF": round(pf(x), 2), "PF 19-22": round(pf(x[jj <= 2022]), 2), "PF 23-26": round(pf(x[jj >= 2023]), 2), "Jahre+": int(sum(x[jj == y].sum() > 0 for y in range(2019, 2027)))})
    lauf(np.ones(len(P), bool), "ohne")
    for name in ("1h", "4h", "Tag"):
        sup, res, story, atr1 = M[name][5:]; nah = 0.2 * atr1[pi]
        n_l = np.isfinite(sup[pi]) & (np.abs(E_eff - sup[pi]) <= nah); n_s = np.isfinite(res[pi]) & (np.abs(E_eff - res[pi]) <= nah)
        lauf(((D_ == 1) & n_l) | ((D_ == -1) & n_s), f"S3 nahe fresh {name} (richtige Rolle)"); lauf(((D_ == 1) & n_s) | ((D_ == -1) & n_l), f"S3 {name} falsche Rolle")
        lauf(story[pi] == D_, f"S4 mit {name}-Storyline"); lauf(story[pi] == -D_, f"S4 gegen {name}-Storyline")
F3 = pd.DataFrame(zeilen); F3.to_csv("nacht/r564b_msnr_filter_echt.csv", index=False); print(F3.to_string(index=False))
