# Runde 421 (Nutzer: "think out of the box, neue Sachen"): META-LABELING mit maschinellem Lernen. Die CHoCH-Signale bleiben (Renko aus 1-Min-Schluss wie TradingView,
#   Market-Einstieg naechster Tick, Stop 2 Steine auf 1-Min-Schluss + Notstop 3x, Gegen-CHoCH = Wende), ein Modell lernt, WELCHE Signale gut sind.
#   Merkmale (nur Vergangenheit bis zum Signal): Uhrzeit, Wochentag, Richtung, Orderflow-Delta 1/5/15 Min (Aggressor), Volumen-Schub 5/60 Min, Spanne 15/60 Min,
#   Abstand Session-VWAP und Tageseroeffnung (in Steinen, in Trade-Richtung), Swing-Groesse, Steine seit letztem CHoCH, Tempo der letzten 3 Steine.
#   Walk-Forward: Modell lernt nur aus allen VORHERIGEN Monaten (mind. 3), handelt den naechsten Monat; nur Signale ueber der Wahrscheinlichkeits-Schwelle (oberste q %).
import sys; _s = open("nacht/r398_tv_export_pruefung.py").read(); exec(_s[:_s.rindex('\nif __name__')])
from sklearn.ensemble import HistGradientBoostingClassifier
def lade_tag_ml(tg):
    fs = {k: f"{P}{k}/{tg}.parquet" for k in ("trades_london", "trades", "trades_nachmittag")}
    if not all(os.path.exists(f) for f in fs.values()): return None
    vt = (pd.Timestamp(tg) - pd.Timedelta(days=1)).strftime("%Y-%m-%d"); fa = f"{P}trades_asien/{vt}.parquet"; teile = []; cols = ["price", "size", "side", "t"]
    if os.path.exists(fa):
        z = pd.read_parquet(fa, columns=cols); teile.append(z[(z.t >= ts0(tg, -360)) & (z.t < ts0(tg, 0))])
    a = pd.read_parquet(fs["trades_london"], columns=cols); b = pd.read_parquet(fs["trades"], columns=cols); c = pd.read_parquet(fs["trades_nachmittag"], columns=cols)
    teile += [a[(a.t >= ts0(tg, 0)) & (a.t < ts0(tg, 554))], b[(b.t >= ts0(tg, 554)) & (b.t < ts0(tg, 720))], c[(c.t >= ts0(tg, 720)) & (c.t < ts0(tg, 960))]]
    x = pd.concat(teile)
    if len(x) < 20000: return None
    px = x.price.to_numpy(float).copy(); d = np.diff(px)
    for k in np.where(np.abs(d) > 100)[0]: px[:k + 1] += d[k]
    sz = x["size"].to_numpy(np.float64); sg = np.where(x.side.to_numpy() == "B", 1.0, -1.0) * sz
    mi = ((x.t.to_numpy(np.int64) - ts0(tg, 0)) // 60000).astype(np.int64)
    vw = np.cumsum(px * sz) / np.cumsum(sz); cd = np.cumsum(sg); cv = np.cumsum(sz)
    keep = np.r_[px[1:] != px[:-1], True] | np.r_[mi[1:] != mi[:-1], True]
    return px[keep], mi[keep], vw[keep].astype(np.float32), cd[keep].astype(np.float32), cv[keep].astype(np.float32), np.float32(px[0])
@numba.njit
def signale(px, am, box, L):
    im = minutenschluss(px, am); pm = px[im].copy(); pm[0] = np.round(pm[0] / box) * box
    Im, D, WL, WH = steine(pm, box, 2); I = im[Im]; nb = len(I)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); n = 0
    out = np.empty(nb + 5); isig = np.empty(nb + 5, np.int64); dr = np.empty(nb + 5); sw = np.empty(nb + 5); seit = np.empty(nb + 5); tempo = np.empty(nb + 5)
    lvl = pm[0]; leg = -1; top = np.nan; tx = True; bot = np.nan; bxx = True; bias = 0; j_letzt = 0
    pos = 0; e = 0.0; stp = 0.0; pend = 0; j = 0; raus = False; cur = -1
    f_sw = 0.0; f_seit = 0.0; f_tempo = 0.0; f_i = 0
    for i in range(len(px)):
        p = px[i]
        if raus and pos != 0: out[cur] = (p - pos * TK - e) * pos; pos = 0
        raus = False
        if pend != 0:
            if pos == -pend: out[cur] = (p - pos * TK - e) * pos; pos = 0
            if pos == 0:
                pos = pend; e = p + pend * TK; stp = e - pend * 2 * box
                cur = n; out[n] = np.nan; isig[n] = f_i; dr[n] = pend; sw[n] = f_sw; seit[n] = f_seit; tempo[n] = f_tempo; n += 1
            pend = 0
        if pos != 0:
            ns = e - pos * 6 * box
            if (pos == 1 and p <= ns) or (pos == -1 and p >= ns): out[cur] = ((min(p, ns) if pos == 1 else max(p, ns)) - pos * TK - e) * pos; pos = 0
        if (i + 1 >= len(px) or am[i + 1] != am[i]) and pos != 0 and ((pos == 1 and p <= stp) or (pos == -1 and p >= stp)): raus = True
        while j < nb and I[j] == i:
            step = box if (j == 0 or D[j] == D[j - 1]) else 2 * box; lvl += D[j] * step
            C[j] = lvl; o = lvl - D[j] * box; H[j] = max(o, lvl); Lo[j] = min(o, lvl)
            if j >= L:
                hh = H[j - L + 1:j + 1].max(); ll = Lo[j - L + 1:j + 1].min(); nl = leg
                if H[j - L] > hh: nl = 0
                elif Lo[j - L] < ll: nl = 1
                if nl != leg:
                    if nl == 0: top = H[j - L]; tx = False
                    else: bot = Lo[j - L]; bxx = False
                    leg = nl
            sig = 0
            if j >= 1 and not tx and C[j] > top and C[j - 1] <= top:
                tx = True
                if bias == -1: sig = 1
                bias = 1
            if j >= 1 and not bxx and C[j] < bot and C[j - 1] >= bot:
                bxx = True
                if bias == 1: sig = -1
                bias = -1
            if sig != 0:
                pend = sig; f_i = i; f_sw = (top - bot) / box if not (np.isnan(top) or np.isnan(bot)) else 0.0
                f_seit = j - j_letzt; j_letzt = j; f_tempo = (am[I[j]] - am[I[j - 3]]) if j >= 3 else 99.0
            j += 1
    if pos != 0: out[cur] = (px[len(px) - 1] - e) * pos
    return out[:n], isig[:n], dr[:n], sw[:n], seit[:n], tempo[:n]
def pf(v): v = np.asarray(v); return v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
if __name__ == "__main__":
    Z = pd.Timestamp("2026-01-02"); A = {k: [] for k in ("px", "am", "vw", "cd", "cv", "op")}; cdo = 0.0; cvo = 0.0
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg_ = os.path.basename(f)[:10]; r = lade_tag_ml(tg_)
        if r is None: continue
        px_, mi_, vw_, cd_, cv_, op_ = r; d0 = (pd.Timestamp(tg_) - Z).days
        A["px"].append(px_); A["am"].append(mi_ + d0 * 1440); A["vw"].append(vw_); A["cd"].append(cd_ + cdo); A["cv"].append(cv_ + cvo); A["op"].append(np.full(len(px_), op_, np.float32))
        cdo += float(cd_[-1]); cvo += float(cv_[-1])
    px = np.concatenate(A["px"]); am = np.concatenate(A["am"]); vw = np.concatenate(A["vw"]); cd = np.concatenate(A["cd"]).astype(np.float64); cv = np.concatenate(A["cv"]).astype(np.float64); op = np.concatenate(A["op"]); del A
    nT = len(set((am // 1440).tolist())); print(f"Tage {nT}, Ticks (verdichtet) {len(px)}", flush=True)
    def merkmale(isig, dr, sw, seit, tempo, box):
        t = am[isig]; F = {}
        F["uhrzeit"] = t % 1440; F["wochentag"] = ((Z + pd.to_timedelta(t // 1440, "D")).dayofweek).to_numpy(); F["richtung"] = dr
        for k in (1, 5, 15, 60):
            j0 = np.searchsorted(am, t - k)
            dv = cv[isig] - cv[j0] + 1.0; F[f"delta{k}"] = dr * (cd[isig] - cd[j0]) / dv; F[f"vol{k}"] = dv
            if k in (15, 60):
                F[f"spanne{k}"] = np.array([px[a:b + 1].max() - px[a:b + 1].min() for a, b in zip(j0, isig)]) / box
        F["vol_schub"] = F["vol5"] / (F["vol60"] / 12.0)
        F["abst_vwap"] = dr * (px[isig] - vw[isig]) / box; F["abst_eroeff"] = dr * (px[isig] - op[isig]) / box
        F["swing"] = sw; F["seit_choch"] = seit; F["tempo3"] = tempo
        return pd.DataFrame(F).drop(columns=["vol1", "vol15", "vol60"])
    ERG = []
    for box, L in ((3.0, 5), (5.0, 5), (6.0, 7), (10.0, 5)):
        r, isig, dr, sw, seit, tempo = signale(px, am, box, L); ok = ~np.isnan(r)
        r, isig, dr, sw, seit, tempo = r[ok], isig[ok], dr[ok], sw[ok], seit[ok], tempo[ok]
        X = merkmale(isig, dr, sw, seit, tempo, box); y = (r * 2 - 1.0); mon = np.array([(Z + pd.Timedelta(minutes=int(x))).strftime("%Y-%m") for x in am[isig]])
        um = sorted(set(mon)); print(f"\n=== Box {box:g} L{L}: {len(r)} Trades ({len(r) / nT:.1f}/Tag), ohne Filter PF {pf(y):.2f} ===", flush=True)
        oos = {q: [] for q in (100, 50, 30, 20, 10, 5)}; ntage_oos = 0
        for i in range(3, len(um)):
            tr = np.isin(mon, um[:i]); te = mon == um[i]
            m = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, min_samples_leaf=40, random_state=0).fit(X[tr], y[tr] > 0)
            ptr = m.predict_proba(X[tr])[:, 1]; pte = m.predict_proba(X[te])[:, 1]
            for q in oos:
                thr = np.quantile(ptr, 1 - q / 100) if q < 100 else -1
                oos[q] += list(y[te][pte >= thr])
            ntage_oos += len(set((am[isig[te]] // 1440).tolist()))
        for q, v in oos.items():
            v = np.array(v); ERG.append(dict(Box=box, L=L, Auswahl=f"oberste {q} %" if q < 100 else "alle", Trades_Tag=round(len(v) / max(ntage_oos, 1), 1), WR=f"{(v > 0).mean():.0%}" if len(v) else "-", PF=round(pf(v), 2), PnL_Tag=round(v.sum() / max(ntage_oos, 1), 1)))
            print(ERG[-1], flush=True)
        imp = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, min_samples_leaf=40, random_state=0).fit(X, y > 0)
    R = pd.DataFrame(ERG); R.to_csv("nacht/r421_meta_ml.csv", index=False); pd.set_option("display.width", 200); print("\nWALK-FORWARD (Modell lernt nur aus Vormonaten):"); print(R.to_string(index=False))
