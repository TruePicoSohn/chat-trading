# Runde 462: NFP-Fade (r461) je Jahr + Zufallsvergleich: gleiche Regel an 500 Zufallssaetzen von "Pseudo-NFP-Tagen" (gleiche Anzahl Freitage ohne News, 08:30).
import sys; _s = open("nacht/r461_news_nachlauf.py").read(); exec(_s[:_s.rindex('\nif __name__')])
if __name__ == "__main__":
    B, t, DATEN = lade5(); tag = B["tag"]; ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); kal = ny.strftime("%Y-%m-%d").to_numpy(); mi = (ny.hour * 60 + ny.minute).to_numpy()
    dspan = pd.Series(B["H"]).groupby(tag).max() - pd.Series(B["L"]).groupby(tag).min(); atrd = dspan.rolling(20, min_periods=5).mean().shift(1)
    pos = {}; [pos.setdefault((k, m), i) for i, (k, m) in enumerate(zip(kal, mi))]
    def lauf(tage, X, H, k, mind):
        out = []
        for d in tage:
            i0 = pos.get((d, 509)); i1 = pos.get((d, 509 + X))
            if i0 is None or i1 is None or i1 + 1 >= len(B["O"]) or tag[i1 + 1] != tag[i0]: continue
            re = B["C"][i1] - B["C"][i0]; a = atrd.get(tag[i0], np.nan)
            if not np.isfinite(a) or re == 0 or abs(re) < mind * a: continue
            out.append((d, handel(B, i1 + 1, -int(np.sign(re)), H, max(k * abs(re), 4.0)) * 2.0))
        return out
    fr = sorted(d for d in set(kal) if pd.Timestamp(d).dayofweek == 4 and d not in (NFP | CPI | FOMC))
    rng = np.random.default_rng(462)
    for X, H, k, mind in ((5, 120, 2.0, 0.05), (15, 120, 2.0, 0.05), (5, 60, 2.0, 0.05), (15, 60, 2.0, 0.05)):
        e = lauf(sorted(NFP), X, H, k, mind); v = np.array([x for _, x in e]); j = np.array([d[:4] for d, _ in e])
        Z = [pf(np.array([x for _, x in lauf(list(rng.choice(fr, len(NFP), replace=False)), X, H, k, mind)])) for _ in range(200)]
        print(f"X{X} H{H} Stop{k}: {len(v)} Trades, PF {pf(v):.2f}, {v.mean():+.0f} $/Trade (1 MNQ) | je Jahr " + ", ".join(f"{y} {pf(v[j == y]):.2f}({(j == y).sum()})" for y in sorted(set(j)))
              + f" | Zufalls-Freitage: Median {np.median(Z):.2f}, 95 % {np.quantile(Z, 0.95):.2f} -> p = {(np.sum(np.array(Z) >= pf(v)) + 1) / 201:.3f}", flush=True)
