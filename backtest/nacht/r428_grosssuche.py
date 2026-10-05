# Runde 428 (Nutzer: "MNQ 1-Min und BTC, mind. 100k Varianten, 1000 neue Ideen, alte mischen"): kombinatorische Grosssuche.
#   48 Bausteine (Trend, Momentum, Ausbruch, Lage, Volatilitaet, Volumen, Delta, Kerzenform, Sitzung, RSI, Bollinger) -> alle 2er- und 3er-UND-Kombinationen x Long/Short
#   x 3 Ausstiege (Stop/Ziel/Zeit in ATR) = ~110.000 Varianten je Markt. Signal bei Kerzenschluss, Einstieg naechste Eroeffnung + Schlupf, Stop zuerst bei Doppeltreffer.
#   Disziplin: Suche nur in Teil 1 (erste 55 %% der Tage), Filter in Teil 2 (naechste 20 %%), EINMALIGE Pruefung in Teil 3 (letzte 25 %%).
#   Zufalls-Eichung: gleiche Suche auf durchgemischten Kursen (Kerzen je Tag umgeordnet) -> wie gut sieht der beste "Bot" allein durch Zufall aus?
#   Kosten MNQ: 1 Tick Schlupf je Seite + 0,5 Pkt Gebuehr. BTC (Vantage-CFD): 1 $ Schlupf je Seite + 20 $ Spread je 1 BTC.
import sys, itertools; _s = open("nacht/r425_ideen_generator.py").read(); exec(_s[:_s.index("def main():")])
@numba.njit
def sim2(O, H, L, C, tag, sig, stopd, zield, tmax, slip, kosten):
    n = len(O); res = np.empty(n); rt = np.empty(n, np.int64); k = 0; pos = 0; e = 0.0; s = 0.0; z = 0.0; ti = 0
    for i in range(1, n):
        if pos == 0 and sig[i - 1] != 0 and tag[i] == tag[i - 1] and stopd[i - 1] > 0:
            pos = sig[i - 1]; e = O[i] + pos * slip; s = e - pos * stopd[i - 1]; z = e + pos * zield[i - 1]; ti = i
        if pos != 0:
            ende = i + 1 >= n or tag[i + 1] != tag[i]
            if (pos == 1 and L[i] <= s) or (pos == -1 and H[i] >= s):
                x = (min(O[i], s) if pos == 1 else max(O[i], s)) - pos * slip; res[k] = (x - e) * pos; rt[k] = tag[i]; k += 1; pos = 0
            elif (pos == 1 and H[i] >= z + slip) or (pos == -1 and L[i] <= z - slip):
                res[k] = (z - e) * pos; rt[k] = tag[i]; k += 1; pos = 0
            elif i - ti >= tmax or ende:
                res[k] = (C[i] - pos * slip - e) * pos; rt[k] = tag[i]; k += 1; pos = 0
    return res[:k] - kosten, rt[:k]
def btc_balken():
    f = "nacht/r428_btc_bars.npz"
    if os.path.exists(f): return dict(np.load(f))
    fs = {os.path.basename(x)[:10]: x for x in glob.glob("daten/ticks_BTCUSDT/*.parquet")}; out = {k: [] for k in ("O", "H", "L", "C", "V", "DL", "tod", "tag", "vwap")}; k_ = 0
    for tg in sorted(fs):
        nxt = str((pd.Timestamp(tg) + pd.Timedelta(days=1)).date())
        if nxt not in fs: continue
        x = pd.concat([pd.read_parquet(fs[tg], columns=["price", "size", "side", "t"]), pd.read_parquet(fs[nxt], columns=["price", "size", "side", "t"])])
        d0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000); x = x[(x.t >= d0) & (x.t < d0 + 1440 * 60000)]
        if len(x) < 5000: continue
        mi = ((x.t.to_numpy(np.int64) - d0) // 60000); px = x.price.to_numpy(float); sz = x["size"].to_numpy(float); sg = np.where(x.side.to_numpy() == "B", 1.0, -1.0) * sz
        g = np.r_[0, np.flatnonzero(np.diff(mi)) + 1, len(px)]
        cv = np.cumsum(sz); cdl = np.cumsum(sg); vw = np.cumsum(px * sz) / cv
        for kk, vv in (("O", px[g[:-1]]), ("H", np.maximum.reduceat(px, g[:-1])), ("L", np.minimum.reduceat(px, g[:-1])), ("C", px[g[1:] - 1]), ("V", np.diff(np.r_[0.0, cv[g[1:] - 1]])),
                       ("DL", np.diff(np.r_[0.0, cdl[g[1:] - 1]])), ("tod", mi[g[:-1]]), ("tag", np.full(len(g) - 1, k_)), ("vwap", vw[g[1:] - 1])): out[kk].append(vv)
        k_ += 1
    B = {k: np.concatenate(v) for k, v in out.items()}; np.savez(f, **B); return B
def mischen(B, rng):
    O, H, L, C, V, DL, tag = (B[k] for k in ("O", "H", "L", "C", "V", "DL", "tag")); out = {k: B[k].copy() for k in B}
    Cp = np.r_[C[0], C[:-1]]; Cp[np.r_[True, tag[1:] != tag[:-1]]] = O[np.r_[True, tag[1:] != tag[:-1]]]
    dO, dH, dL, dC = O - Cp, H - Cp, L - Cp, C - Cp
    for t in np.unique(tag):
        ix = np.flatnonzero(tag == t); p = rng.permutation(len(ix)); start = O[ix[0]] - dO[ix[0]]
        cc = start + np.cumsum(dC[ix][p]); cprev = np.r_[start, cc[:-1]]
        out["O"][ix] = cprev + dO[ix][p]; out["H"][ix] = cprev + dH[ix][p]; out["L"][ix] = cprev + dL[ix][p]; out["C"][ix] = cc; out["V"][ix] = V[ix][p]; out["DL"][ix] = DL[ix][p]
        out["vwap"][ix] = np.cumsum(out["C"][ix] * np.maximum(out["V"][ix], 1e-9)) / np.cumsum(np.maximum(out["V"][ix], 1e-9))
    return out
def bausteine(B):
    O, H, L, C, V, DL, tod, tag, vwap = (B[k] for k in ("O", "H", "L", "C", "V", "DL", "tod", "tag", "vwap")); tag = tag.astype(np.int64)
    tr_ = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); atr = np.nan_to_num(rolling_tag(tr_, 14, "mean", tag)); a = np.where(atr > 0, atr, np.nan)
    s = pd.Series(C); ema = lambda n: s.groupby(tag).transform(lambda x: x.ewm(span=n, adjust=False).mean()).to_numpy()
    e20, e60 = ema(20), ema(60)
    def vor(x, n, fn): return np.r_[np.nan, rolling_tag(x, n, fn, tag)[:-1]]
    def ret(n): return (C - np.r_[np.full(n, np.nan), C[:-n]]) / a * np.r_[np.zeros(n, bool), tag[n:] == tag[:-n]].astype(float)
    h60 = rolling_tag(H, 60, "max", tag); l60 = rolling_tag(L, 60, "min", tag); lage = (C - l60) / np.where(h60 > l60, h60 - l60, np.nan)
    atrq = atr / np.maximum(rolling_tag(atr, 60, "mean", tag), 1e-9); vq = V / np.maximum(vor(V, 60, "mean"), 1e-9)
    d5 = rolling_tag(DL, 5, "sum", tag) / np.maximum(rolling_tag(V, 5, "sum", tag), 1e-9); d1 = DL / np.maximum(V, 1e-9)
    rng_ = np.maximum(H - L, 1e-9); body = (C - O) / rng_; ob = (H - np.maximum(O, C)) / rng_; ub = (np.minimum(O, C) - L) / rng_
    farbe = np.sign(C - O); lauf = pd.Series(farbe).groupby((pd.Series(farbe) != pd.Series(farbe).shift()).cumsum()).cumcount().to_numpy() + 1
    dlt = pd.Series(np.r_[0.0, np.diff(C)]); up = dlt.clip(lower=0).groupby(tag).transform(lambda x: x.rolling(14).mean()); dn = (-dlt.clip(upper=0)).groupby(tag).transform(lambda x: x.rolling(14).mean())
    rsi = (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy(); m20 = rolling_tag(C, 20, "mean", tag); sd20 = rolling_tag(C, 20, "std", tag); z20 = (C - m20) / np.where(sd20 > 0, sd20, np.nan)
    t = tod % 1440; asia = t >= 1080; lon = t < 570; ny = (t >= 570) & (t < 960); erst = ((t >= 1080) & (t < 1140)) | ((t >= 180) & (t < 240)) | ((t >= 570) & (t < 630))
    op = pd.Series(O).groupby(tag).transform("first").to_numpy()
    with np.errstate(invalid="ignore"):
        Bs = {"C>EMA20": C > e20, "C<EMA20": C < e20, "C>EMA60": C > e60, "C<EMA60": C < e60, "EMA20>EMA60": e20 > e60, "EMA20<EMA60": e20 < e60, "C>VWAP": C > vwap, "C<VWAP": C < vwap,
              "5min +1ATR": ret(5) > 1, "5min -1ATR": ret(5) < -1, "15min +2ATR": ret(15) > 2, "15min -2ATR": ret(15) < -2, "30min +3ATR": ret(30) > 3, "30min -3ATR": ret(30) < -3,
              "Hoch10": C >= vor(H, 10, "max"), "Tief10": C <= vor(L, 10, "min"), "Hoch30": C >= vor(H, 30, "max"), "Tief30": C <= vor(L, 30, "min"), "Hoch60": C >= vor(H, 60, "max"), "Tief60": C <= vor(L, 60, "min"),
              "Lage oben": lage > 0.8, "Lage unten": lage < 0.2, "Lage Mitte": (lage > 0.4) & (lage < 0.6), "Vola hoch": atrq > 1.5, "Vola tief": atrq < 0.7, "Volumen x2": vq > 2, "Volumen /2": vq < 0.5,
              "Delta5 Kauf": d5 > 0.1, "Delta5 Verkauf": d5 < -0.1, "Delta1 Kauf": d1 > 0.3, "Delta1 Verkauf": d1 < -0.3, "Koerper gruen": body > 0.7, "Koerper rot": body < -0.7,
              "Docht oben": ob > 0.5, "Docht unten": ub > 0.5, "Innenstab": (H <= np.r_[np.inf, H[:-1]]) & (L >= np.r_[-np.inf, L[:-1]]), "3 gruen": (farbe > 0) & (lauf >= 3), "3 rot": (farbe < 0) & (lauf >= 3),
              "Asien": asia, "London": lon, "NY": ny, "Session-Start": erst, "C>Tagesoeffnung": C > op, "C<Tagesoeffnung": C < op, "RSI>70": rsi > 70, "RSI<30": rsi < 30, "Bollinger z>2": z20 > 2, "Bollinger z<-2": z20 < -2}
    return {k: np.nan_to_num(v.astype(float)).astype(bool) for k, v in Bs.items()}, atr
AUS = ((1.0, 2.0, 30), (2.0, 1.0, 60), (0.5, 3.0, 15))
W = {}
def _chunk(kombis):
    O, H, L, C, tag, atr, Bs, keys, g1, g2, n1, n2, n3, nT, slip, kosten, wert = (W[k] for k in ("O", "H", "L", "C", "tag", "atr", "Bs", "keys", "g1", "g2", "n1", "n2", "n3", "nT", "slip", "kosten", "wert"))
    rows = []
    for kb in kombis:
        m = Bs[keys[kb[0]]].copy()
        for x in kb[1:]: m &= Bs[keys[x]]
        if m.sum() < nT * 0.5: continue
        for d in (1, -1):
            sig = (m * d).astype(np.int64)
            for sm, rr, tm in AUS:
                st = atr * sm; r, t = sim2(O, H, L, C, tag, sig, st, st * rr, tm, slip, kosten); v = r * wert
                a1 = v[t < g1]
                if len(a1) < n1 * 1.0: continue
                p1 = pf(a1)
                if p1 < 1.2: continue
                a2 = v[(t >= g1) & (t < g2)]; a3 = v[t >= g2]
                rows.append((" & ".join(keys[x] for x in kb), "Long" if d == 1 else "Short", f"Stop {sm} ATR, Ziel {rr}R, {tm} Min", len(a1) / n1, p1, pf(a2), len(a2) / max(n2, 1), pf(a3), len(a3) / max(n3, 1), a3.sum() / max(n3, 1)))
    return rows
def suche(B, slip, kosten, wert, name):
    import multiprocessing as mp
    tag = B["tag"].astype(np.int64); Bs, atr = bausteine(B); keys = list(Bs); tage = np.unique(tag); nT = len(tage)
    g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]
    W.update(O=B["O"], H=B["H"], L=B["L"], C=B["C"], tag=tag, atr=atr, Bs=Bs, keys=keys, g1=g1, g2=g2, n1=np.sum(tage < g1), n2=np.sum((tage >= g1) & (tage < g2)), n3=np.sum(tage >= g2), nT=nT, slip=slip, kosten=kosten, wert=wert)
    kombis = list(itertools.combinations(range(len(keys)), 2)) + list(itertools.combinations(range(len(keys)), 3))
    stuecke = [kombis[i:i + 400] for i in range(0, len(kombis), 400)]; rows = []
    with mp.Pool(3) as pool:
        for n_, rr_ in enumerate(pool.imap_unordered(_chunk, stuecke)):
            rows += rr_
            if n_ % 10 == 0: print(f"    {name}: {n_ + 1}/{len(stuecke)} Pakete", flush=True)
    R = pd.DataFrame(rows, columns=["Regel", "Richtung", "Ausstieg", "T1_Tag", "PF1", "PF2", "T2_Tag", "PF3", "T3_Tag", "PnL3_Tag"])
    return R, len(kombis) * 2 * len(AUS)
def auswerten(R, name):
    if len(R) == 0: print(f"  {name}: keine Variante mit PF1 >= 1,2 und >= 1 Trade/Tag"); return None
    f = R[(R.PF2 >= 1.2) & (R.T2_Tag >= 1)]; top = f.sort_values("PF1", ascending=False).head(20)
    print(f"  {name}: Kandidaten Teil 1 (PF >= 1,2, >= 1 Trade/Tag): {len(R)} | davon Teil 2 bestaetigt (PF >= 1,2): {len(f)} | bester PF Teil 1: {R.PF1.max():.2f}")
    if len(top): print(f"    Top 20 (nach Teil 1, Teil 2 bestaetigt) in Teil 3 (EINMALIG): Median PF3 {top.PF3.median():.2f}, bester PF3 {top.PF3.max():.2f}, Anteil PF3 > 1: {(top.PF3 > 1).mean():.0%}")
    return top
if __name__ == "__main__":
    for markt in ("MNQ", "BTC"):
        B = balken() if markt == "MNQ" else btc_balken(); slip, kosten, wert = ((TK, 0.5, 2.0) if markt == "MNQ" else (1.0, 20.0, 1.0))
        print(f"\n################ {markt}: {len(B['O'])} 1-Min-Kerzen, {len(np.unique(B['tag']))} Tage ################", flush=True)
        R, gesamt = suche(B, slip, kosten, wert, markt); R.to_csv(f"nacht/r428_{markt}_kandidaten.csv", index=False)
        print(f"  Varianten gerechnet: {gesamt}", flush=True)
        top = auswerten(R, f"{markt} ECHT")
        if top is not None: pd.set_option("display.width", 250); print(top.round(2).to_string(index=False), flush=True)
        for z in range(1):
            Bz = mischen(B, np.random.default_rng(100 + z)); Rz, _ = suche(Bz, slip, kosten, wert, markt); auswerten(Rz, f"{markt} ZUFALL {z + 1}")
