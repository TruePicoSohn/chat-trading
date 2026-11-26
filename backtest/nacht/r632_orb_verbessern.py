# r632: ORB verbessern - NUR TICKS (Nutzer-Regel). Vorab: nacht/r632_vorab.json (Commit 78ec0f0). Databento MNQ-Trades 2024-11-25..2026-11-24.
# Motor: Sekundenraster 09:30:00-16:00:00 aus allen Trades (o = erster Trade der Sekunde, h/l/c/v), 1-Min-Kerzen ab Vorabend fuer ATR14/ATR50/relVol
# (Pine-Semantik: laufende Kerze bis zum Messzeitpunkt eingeschlossen). Selbsttest: Preset muss r631 (exakter Tick-Motor) nahezu treffen.
import sys, os, glob, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "/home/user/btc")
import numpy as np, pandas as pd, numba
from concurrent.futures import ProcessPoolExecutor
from lesen import lies
TZ = "America/New_York"; S0 = 9 * 3600 + 30 * 60; NS = 6 * 3600 + 30 * 60; TICK = 0.25; KOST = 1.74
CACHE = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/orb_cache.npz"

def tag_cache(f):
    d = lies(f)
    if len(d) == 0: return None
    d = d[d.inst == d.inst.value_counts().idxmax()]
    t = d.t.to_numpy(); p = d.price.to_numpy(); q = d["size"].to_numpy().astype(float)
    ny = pd.to_datetime(t, utc=True).tz_convert(TZ); tag = ny.normalize().tz_localize(None).to_numpy()
    sek = (ny.hour * 3600 + ny.minute * 60 + ny.second).to_numpy(); ziel = tag.max()
    if pd.Timestamp(ziel).weekday() >= 5: return None
    m = tag == ziel; sek = np.where(m, sek, sek - 86400)                                          # Vorabend negativ
    if not ((sek[m] < S0).any() and (sek[m] > S0 + NS - 600).any()): return None
    k = sek < S0 + NS; sek, p, q = sek[k], p[k], q[k]
    mi = np.floor(sek / 60).astype(np.int64); u, st = np.unique(mi, return_index=True); en = np.r_[st[1:], len(mi)]
    m1 = np.c_[u, p[st], np.maximum.reduceat(p, st), np.minimum.reduceat(p, st), p[en - 1], np.add.reduceat(q, st)]
    r = sek >= S0
    if r.sum() < 1000 or not (sek[r] < S0 + 1800).any(): return None                               # Feiertag/Kurztag ohne normale Eroeffnung
    ss = sek[r] - S0; pr = p[r]; qr = q[r]
    O = np.full(NS, np.nan); H = np.full(NS, np.nan); L = np.full(NS, np.nan); C = np.full(NS, np.nan); V = np.zeros(NS)
    us, st2 = np.unique(ss, return_index=True); en2 = np.r_[st2[1:], len(ss)]
    O[us] = pr[st2]; H[us] = np.maximum.reduceat(pr, st2); L[us] = np.minimum.reduceat(pr, st2); C[us] = pr[en2 - 1]; V[us] = np.add.reduceat(qr, st2)
    C = pd.Series(C).ffill().bfill().to_numpy(); hat = ~np.isnan(O); O = np.where(hat, O, C); H = np.where(hat, H, C); L = np.where(hat, L, C)
    return pd.Timestamp(ziel), m1, np.c_[O, H, L, C, V].astype(np.float64)

def baue_cache():
    fs = sorted(glob.glob("/home/user/btc/databento/MNQ_trades/*/*.parquet"))
    with ProcessPoolExecutor(4) as ex: R = [r for r in ex.map(tag_cache, fs, chunksize=4) if r is not None]
    R = sorted({r[0]: r for r in R}.values(), key=lambda r: r[0])
    tage = np.array([r[0] for r in R], dtype="datetime64[ns]"); S = np.stack([r[2] for r in R]).astype(np.float32)
    off = np.r_[0, np.cumsum([len(r[1]) for r in R])]; M = np.concatenate([r[1] for r in R])
    np.savez(CACHE, tage=tage, S=S, M=M, off=off)

def rma_last(x, n):
    a = x[0]
    for v in x[1:]: a += (v - a) / n
    return a

def merkmale(m1, S, T):
    """ATR14, ATR50 (Wilder) und relVol14 zum Zeitpunkt T (Sekunden seit Mitternacht), laufende Kerze eingeschlossen."""
    mT = T // 60; fertig = m1[m1[:, 0] < mT]
    o, h, l, c, v = fertig[:, 1], fertig[:, 2], fertig[:, 3], fertig[:, 4], fertig[:, 5]
    a0, a1 = mT * 60 - S0, T - S0
    if a1 > a0:
        seg = S[a0:a1]; hat = seg[:, 4] > 0
        if hat.any():
            ph, pl, pc, pv = seg[:, 1].max(), seg[:, 2].min(), seg[hat][-1, 3], seg[:, 4].sum()
            h = np.r_[h, ph]; l = np.r_[l, pl]; c = np.r_[c, pc]; v = np.r_[v, pv]
    pcv = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(np.abs(h - pcv), np.abs(l - pcv)))
    a14 = rma_last(tr, 14); a50 = rma_last(tr, 50); rv = v[-1] / v[-14:].mean()
    return a14, a14 / a50, rv

@numba.njit
def motor(S, art, idx_e, idx_c, rich, px, hi, lo, basis, ex_art, a, b, halten, ende, tick):
    """je Tag: art 0 = Momentaufnahme (Einstieg erste Sekunde >= idx_e mit Trade), 1 = Ausbruch (Stop-Order ab idx_e bis idx_c).
    ex_art 0: Stop a*basis, Ziel b*basis; 1: Stop Gegenseite Range, Ziel b*Risiko; 2: Stop a*basis, Ziel b*Risiko. Rueckgabe Pkt brutto (nan = kein Trade), Grund."""
    nd = S.shape[0]; out = np.full(nd, np.nan); grund = np.zeros(nd, np.int64)
    for d in range(nd):
        if rich[d] == 0 and art == 0: continue
        if not np.isfinite(basis[d]) and ex_art != 1: continue
        O = S[d, :, 0]; H = S[d, :, 1]; L = S[d, :, 2]; V = S[d, :, 4]; e = np.nan; dr = 0; s0 = -1
        if art == 0:
            dr = rich[d]
            for s in range(idx_e, ende):
                if V[s] > 0: e = O[s]; s0 = s; break
        else:
            up = hi[d] + tick; dn = lo[d] - tick
            for s in range(idx_e, idx_c):
                tu = H[s] >= up; td = L[s] <= dn
                if tu and td:
                    if abs(up - O[s]) <= abs(O[s] - dn): tu = True; td = False
                    else: tu = False; td = True
                if tu: dr = 1; e = O[s] if O[s] >= up else up; s0 = s + 1; break
                if td: dr = -1; e = O[s] if O[s] <= dn else dn; s0 = s + 1; break
        if dr == 0 or s0 < 0 or s0 >= ende: continue
        if ex_art == 1: sl = lo[d] if dr == 1 else hi[d]
        else: sl = e - dr * a * basis[d]
        risiko = (e - sl) * dr
        if risiko <= 0: continue
        tp = e + dr * (b * basis[d] if ex_art == 0 else b * risiko)
        t_end = min(s0 + halten, ende) if halten > 0 else ende
        erg = np.nan
        for s in range(s0, ende + 1):
            if s >= t_end:
                for k in range(s, S.shape[1]):
                    if V[k] > 0: erg = (O[k] - e) * dr; grund[d] = 3; break
                break
            st = (L[s] <= sl) if dr == 1 else (H[s] >= sl)
            if st:
                f = O[s] if ((dr == 1 and O[s] <= sl) or (dr == -1 and O[s] >= sl)) and s > s0 else sl
                erg = (f - e) * dr; grund[d] = 2; break
            if (dr == 1 and H[s] >= tp + tick) or (dr == -1 and L[s] <= tp - tick): erg = (tp - e) * dr; grund[d] = 1; break
        out[d] = erg
    return out, grund


EXITS = [("Preset 2,2/0,3 ATR1m", 0, 2.2, 0.3, "m"), ("1/1 ATR1m", 0, 1.0, 1.0, "m"), ("1/2 ATR1m", 0, 1.0, 2.0, "m"), ("2/1 ATR1m", 0, 2.0, 1.0, "m"),
         ("Range-Gegenseite, 1R", 1, 0, 1.0, "-"), ("Range-Gegenseite, 2R", 1, 0, 2.0, "-"), ("0,25 Tages-ATR, 2R", 2, 0.25, 2.0, "d"), ("0,5 Tages-ATR, 1R", 2, 0.5, 1.0, "d")]
HALTEN = [("8 Min", 480), ("30 Min", 1800), ("60 Min", 3600), ("bis 15:55", 0)]
hms = lambda h, m, s=0: h * 3600 + m * 60 + s

def varianten():
    V = []
    for R in (hms(9, 35), hms(9, 45), hms(10, 0)):
        ein = [("Momentaufnahme", R + 5)] + ([("Momentaufnahme", hms(9, 59, 55))] if hms(9, 59, 55) >= R else []) + [("Momentaufnahme", hms(10, 15))]
        ein += [("Ausbruch bis", hms(11, 0)), ("Ausbruch bis", hms(12, 0))]
        for en, T in ein:
            for xi in range(len(EXITS)):
                for hi_, (hn, hs) in enumerate(HALTEN):
                    for fl in (0, 1): V.append(dict(R=R, ein=en, T=T, x=xi, h=hi_, f=fl))
    return V

def zeit(x): return f"{x // 3600}:{x % 3600 // 60:02d}:{x % 60:02d}"

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30); pd.set_option("display.max_colwidth", 80)
    if not os.path.exists(CACHE): baue_cache()
    Z = np.load(CACHE); tage = pd.to_datetime(Z["tage"]); S = Z["S"].astype(np.float64); M = Z["M"]; off = Z["off"]; nd = len(tage)
    print(f"Tage {nd}: {tage[0].date()} .. {tage[-1].date()}", flush=True)
    m1 = [M[off[i]:off[i + 1]] for i in range(nd)]
    datr = np.full(nd, np.nan); sp = S[:, :, 1].max(1) - S[:, :, 2].min(1)
    for i in range(14, nd): datr[i] = sp[i - 14:i].mean()
    ZEITEN = sorted({v["T"] for v in varianten()} | {hms(9, 35), hms(9, 45), hms(10, 0)})
    F = {T: np.array([merkmale(m1[i], S[i], T) for i in range(nd)]) for T in ZEITEN}                 # a14, reg, rv
    RNG = {R: (S[:, :R - S0, 1].max(1), S[:, :R - S0, 2].min(1)) for R in (hms(9, 35), hms(9, 45), hms(10, 0))}
    ende = hms(15, 55) - S0

    def lauf(v, kost=KOST):
        R, T = v["R"], v["T"]; hi, lo = RNG[R]; mom = v["ein"] == "Momentaufnahme"
        tm = T if mom else R; a14, reg, rv = F[tm][:, 0], F[tm][:, 1], F[tm][:, 2]
        px = S[:, T - S0 - 1, 3] if mom else np.zeros(nd)
        rich = np.where(px > hi, 1, np.where(px < lo, -1, 0)).astype(np.int64) if mom else np.zeros(nd, np.int64)
        nm, xa, a, b, bas = EXITS[v["x"]]; basis = a14 if bas == "m" else (datr if bas == "d" else np.ones(nd))
        ok = ((rv >= 0.5) & (rv <= 1.5) & (reg >= 1.0) & (reg <= 2.5)) if v["f"] else np.ones(nd, bool)
        r_eff = np.where(ok, rich, 0) if mom else rich
        bas_eff = np.where(ok, basis, np.nan) if not mom else basis
        if not mom and xa == 1: bas_eff = np.where(ok, 1.0, np.nan)
        out, gr = motor(S, 0 if mom else 1, (T if mom else R) - S0, (T - S0) if not mom else 0, r_eff, px, hi, lo, bas_eff, xa, a, b, HALTEN[v["h"]][1], ende, TICK)
        if not mom and xa == 1: out = np.where(ok, out, np.nan)
        return out - kost, gr

    def kennz(n, maske):
        x = n[maske]; tr = x[np.isfinite(x)]; y = np.nan_to_num(x)
        if len(tr) < 5: return dict(N=len(tr), PF=np.nan, Sharpe=np.nan, usd=0.0, Treffer=np.nan, dd=0.0)
        return dict(N=len(tr), PF=tr[tr > 0].sum() / max(-tr[tr < 0].sum(), 1e-9), Sharpe=y.mean() / y.std() * np.sqrt(252) if y.std() > 0 else 0,
                    usd=tr.sum() * 12, Treffer=100 * (tr > 0).mean(), dd=((np.cumsum(y) - np.maximum.accumulate(np.cumsum(y))).min()) * 12)
    gueltig = np.isfinite(datr)
    ENT = gueltig & (tage < pd.Timestamp("2025-12-01")); TST = gueltig & (tage >= pd.Timestamp("2025-12-01"))
    # Selbsttest: Preset auf allen Tagen vs. r631
    pre = dict(R=hms(9, 45), ein="Momentaufnahme", T=hms(9, 59, 55), x=0, h=0, f=1)
    n0, g0 = lauf(pre); alle = np.ones(nd, bool); k = kennz(n0, alle)
    r631 = pd.read_csv("nacht/r631_ticks.csv", parse_dates=["tag"]); r631 = r631[(r631.d != 0) & (r631.filter_ok == True)]
    print(f"SELBSTTEST Preset Sekunden-Motor: {k['N']} Trades, PF {k['PF']:.2f}, {k['usd']:,.0f} $ (6 MNQ) | r631 exakt: {len(r631)} Trades, PF 1,15, 1.575 $", flush=True)
    mine = pd.Series(n0 + KOST, index=tage).dropna(); vgl = r631.set_index("tag").brutto_s.reindex(mine.index)
    print(f"  gemeinsame Tage {vgl.notna().sum()}, |Abweichung| Median {np.nanmedian(np.abs(mine - vgl)):.2f} Pkt, Max {np.nanmax(np.abs(mine - vgl)):.2f}", flush=True)
    # Raster
    V = varianten(); erg = []
    for i, v in enumerate(V):
        n, _ = lauf(v); ke = kennz(n, ENT); kt = kennz(n, TST)
        erg.append(dict(v, **{f"E_{k_}": v_ for k_, v_ in ke.items()}, **{f"T_{k_}": v_ for k_, v_ in kt.items()}))
    E = pd.DataFrame(erg)
    E["name"] = [f"Range bis {zeit(r.R)} | {r.ein} {zeit(r.T)} | {EXITS[r.x][0]} | {HALTEN[r.h][0]} | {'Preset-Filter' if r.f else 'ohne Filter'}" for r in E.itertuples()]
    key = ["R", "ein", "T", "x", "f"]; E["nachbar"] = np.nan
    for _, G in E.groupby(key):
        G = G.sort_values("h"); s = G.E_Sharpe.to_numpy()
        for j, ix in enumerate(G.index): E.loc[ix, "nachbar"] = np.mean(s[max(0, j - 1):j + 2])
    E.to_csv("nacht/r632_raster.csv", index=False)
    kand = E[(E.E_N >= 80) & (E.E_PF >= 1.2)].sort_values("nachbar", ascending=False)
    print(f"\nVarianten {len(E)}, davon in der Entwicklung >= 80 Trades und PF >= 1,2: {len(kand)}; Entwicklung Sharpe > 1: {(E.E_Sharpe > 1).sum()}")
    zeig = ["name", "E_N", "E_PF", "E_Sharpe", "nachbar", "E_usd", "T_N", "T_PF", "T_Sharpe", "T_usd", "T_dd"]
    print("\nTop 10 der Entwicklung (nach Nachbar-Wert); Testjahr nur zur Information ausser Platz 1:"); print(kand[zeig].head(10).round(2).to_string(index=False))
    pr = E[(E.R == pre["R"]) & (E.ein == pre["ein"]) & (E["T"] == pre["T"]) & (E.x == 0) & (E.h == 0) & (E.f == 1)].iloc[0]
    print(f"\nPreset (gleiche Tage): Entwicklung PF {pr.E_PF:.2f} Sharpe {pr.E_Sharpe:.2f} {pr.E_usd:,.0f} $ | Test PF {pr.T_PF:.2f} Sharpe {pr.T_Sharpe:.2f} {pr.T_usd:,.0f} $ (6 MNQ)")
    if len(kand):
        w = kand.iloc[0]; besser = w.T_usd > pr.T_usd and w.T_Sharpe > pr.T_Sharpe; brauchbar = besser and w.T_PF >= 1.2 and w.T_Sharpe >= 1.0
        print(f"\nGEWAEHLT: {w['name']}\n  Entwicklung: {w.E_N:.0f} Trades, PF {w.E_PF:.2f}, Sharpe {w.E_Sharpe:.2f}, {w.E_usd:,.0f} $ (6 MNQ)\n"
              f"  TEST:        {w.T_N:.0f} Trades, PF {w.T_PF:.2f}, Sharpe {w.T_Sharpe:.2f}, {w.T_usd:,.0f} $ (6 MNQ), Treffer {w.T_Treffer:.0f} %, max. Rueckgang {w.T_dd:,.0f} $\n"
              f"  URTEIL: {'BESSER als Preset' if besser else 'NICHT besser als Preset'}{' und BRAUCHBAR' if brauchbar else ''}")
        for kst in (1.2, 0.5):
            n, _ = lauf(dict(w[["R", "ein", "T", "x", "h", "f"]]), kost=kst); kt = kennz(n, TST)
            print(f"  Test mit {kst} Pkt Kosten: PF {kt['PF']:.2f}, Sharpe {kt['Sharpe']:.2f}, {kt['usd']:,.0f} $")
    print(f"\nAnteil Varianten mit Test-PF > 1: {(E.T_PF > 1).mean() * 100:.0f} % | Rangkorrelation Entwicklung/Test (Sharpe): {E.E_Sharpe.corr(E.T_Sharpe, method='spearman'):.2f}")
