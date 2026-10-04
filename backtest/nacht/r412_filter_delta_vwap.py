# Runde 412 (Nutzer: "think out of the box"): Stop-Order-Ansatz (r410, korrigiert) + neue Filter, die bisher nie genutzt wurden:
#   Delta = Orderflow (Aggressor B = Kaeufer, A = Verkaeufer, gewichtet mit Kontrakten) der letzten 5 Minuten muss in Trade-Richtung zeigen.
#   VWAP = Session-VWAP ab 18:00 (Kontrakte gewichtet): Long nur darueber, Short nur darunter.
#   Box 10/12/15, L 5/10, Versatz 0/+0,5/+1 Box, Stop 3, BE 5, ganzer Tag. Jan-Sep 2026, 1 MNQ, Lucid-Kosten. Lernen 2/3 / Test 1/3.
import sys; _s = open("nacht/r410_stop_order_raster.py").read(); exec(_s[:_s.rindex('\nif __name__')])
def lade_tag_fluss(tg):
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
    vw = np.cumsum(px * sz) / np.cumsum(sz)                          # Session-VWAP ab Tagesbeginn (18:00 bzw. 0:00 ohne Asien)
    cd = np.cumsum(sg)
    keep = np.r_[px[1:] != px[:-1], True] | np.r_[mi[1:] != mi[:-1], True]   # Speicher: nur letzter Tick je Preis-Lauf/Minute (Pfad, Delta-Summe, VWAP bleiben erhalten)
    return px[keep], mi[keep], vw[keep].astype(np.float32), cd[keep].astype(np.float32)
@numba.njit
def stop_filter(px, am, vw, cd, box, L, off, sl_st, fd, fv):
    im = minutenschluss(px, am); pm = px[im].copy(); pm[0] = np.round(pm[0] / box) * box
    Im, D, WL, WH = steine(pm, box, 2); I = im[Im]; nb = len(I)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); out = np.empty(nb * 2 + 5); tag = np.empty(nb * 2 + 5); k = 0
    lvl = pm[0]; rich = 0; leg = -1; top = np.nan; tx = True; bot = np.nan; bx = True; bias = 0
    pos = 0; e = 0.0; stp = 0.0; j = 0; up = np.nan; dn = np.nan; e_t = 0; s5 = 0                      # s5: Index des Ticks vor 5 Minuten
    for i in range(len(px)):
        p = px[i]
        while am[s5] < am[i] - 5: s5 += 1
        dl = cd[i] - cd[s5]
        if not np.isnan(up) and pos != 1 and p >= up:
            ok = (not fd or dl > 0) and (not fv or p > vw[i])
            if pos == -1: out[k] = (max(p, up) + TK - e) * pos; tag[k] = e_t; k += 1; pos = 0
            if ok: pos = 1; e = max(p, up) + TK; stp = e - sl_st * box; e_t = am[i] // 1440
            up = np.nan
        elif not np.isnan(dn) and pos != -1 and p <= dn:
            ok = (not fd or dl < 0) and (not fv or p < vw[i])
            if pos == 1: out[k] = (min(p, dn) - TK - e) * pos; tag[k] = e_t; k += 1; pos = 0
            if ok: pos = -1; e = min(p, dn) - TK; stp = e + sl_st * box; e_t = am[i] // 1440
            dn = np.nan
        if pos != 0 and (p - e) * pos >= 5 * box: stp = max(stp, e) if pos == 1 else min(stp, e)
        if pos != 0 and ((pos == 1 and p <= stp) or (pos == -1 and p >= stp)):
            out[k] = ((min(p, stp) if pos == 1 else max(p, stp)) - pos * TK - e) * pos; tag[k] = e_t; k += 1; pos = 0
        ende_min = i + 1 >= len(px) or am[i + 1] != am[i]
        while j < nb and I[j] == i:
            step = box if (j == 0 or D[j] == D[j - 1]) else 2 * box; lvl += D[j] * step; rich = D[j]
            C[j] = lvl; o = lvl - D[j] * box; H[j] = max(o, lvl); Lo[j] = min(o, lvl)
            if j >= L:
                hh = H[j - L + 1:j + 1].max(); ll = Lo[j - L + 1:j + 1].min(); nl = leg
                if H[j - L] > hh: nl = 0
                elif Lo[j - L] < ll: nl = 1
                if nl != leg:
                    if nl == 0: top = H[j - L]; tx = False
                    else: bot = Lo[j - L]; bx = False
                    leg = nl
            if j >= 1 and not tx and C[j] > top and C[j - 1] <= top: tx = True; bias = 1
            if j >= 1 and not bx and C[j] < bot and C[j - 1] >= bot: bx = True; bias = -1
            j += 1
        if ende_min:
            up = naechste_stufe(lvl, rich, box, top, 1) + off * box if (bias == -1 and not tx and not np.isnan(top)) else np.nan
            dn = naechste_stufe(lvl, rich, box, bot, -1) - off * box if (bias == 1 and not bx and not np.isnan(bot)) else np.nan
    if pos != 0: out[k] = (px[len(px) - 1] - e) * pos; tag[k] = e_t; k += 1
    return out[:k], tag[:k]
FILT = {"ohne Filter": (False, False), "Delta 5 Min": (True, False), "VWAP": (False, True), "Delta + VWAP": (True, True)}
if __name__ == "__main__":
    Z = pd.Timestamp("2026-01-02"); A_ = {"px": [], "am": [], "vw": [], "cd": []}; cdo = 0.0
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag_fluss(tg)
        if r is None: continue
        px_, mi_, vw_, cd_ = r; d0 = (pd.Timestamp(tg) - Z).days
        A_["px"].append(px_); A_["am"].append(mi_ + d0 * 1440); A_["vw"].append(vw_); A_["cd"].append(cd_ + cdo); cdo = cd_[-1] + cdo
    px = np.concatenate(A_["px"]); am = np.concatenate(A_["am"]); vw = np.concatenate(A_["vw"]); cd = np.concatenate(A_["cd"]); nT = len(A_["px"])
    tage = sorted(set((am // 1440).tolist())); grenze = tage[int(len(tage) * 2 / 3)]; print("Tage", nT, flush=True)
    rows = []
    for box in (10.0, 12.0, 15.0):
        for L in (5, 10):
            for off in (0.0, 0.5, 1.0):
                for fn, (fd, fv) in FILT.items():
                    r, t = stop_filter(px, am, vw, cd, box, L, off, 3.0, fd, fv); v = r * 2 - 1.0; vL = v[t < grenze]; vT = v[t >= grenze]
                    rows.append(dict(Box=box, L=L, Versatz=off, Filter=fn, Trades_Tag=round(len(v) / nT, 1), WR=f"{(v > 0).mean():.0%}", PF_L=round(pf(vL), 2), PF_T=round(pf(vT), 2), PF=round(pf(v), 2), PnL_Tag=round(v.sum() / nT, 1)))
                    print(rows[-1], flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r412_filter_delta_vwap.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
    R["beide>1"] = (R.PF_L > 1) & (R.PF_T > 1)
    print("\nMittel je Filter (PF Lernen | Test | Trades/Tag):"); print(R.groupby("Filter")[["PF_L", "PF_T", "Trades_Tag"]].median().round(2).to_string())
    print("\nTop 15 nach PF:"); print(R.sort_values("PF", ascending=False).head(15).to_string(index=False))
    print(f"\nLernen UND Test > 1: " + ", ".join(f"{fn}: {R[R.Filter == fn]['beide>1'].sum()}/18" for fn in FILT))
