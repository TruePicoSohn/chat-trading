# Runde 349b: ALLE SCALPING-INDIKATOREN (22 Signale aus r343 x 3 Filter x 5 Klammern + Muenze) TICK-GENAU AUF ALLEN HANDELSZEITEN (Nutzerwunsch).
# Sitzungen wie r349 (Asien 18-24, London 00-09:14, NY 09:30-12, NY 12-16), echte MNQ-Ticks 01-09/2026. Signal auf 1m-Kerze (Schluss), Einstieg erste Tick danach, Ziel/Stop tick-genau.
# Kosten MNQ 1,24 Pkt + 1 Tick Schlupf je Seite (Markt/Stop). VWAP-/Vortages-Signale sind nur in RTH definiert. Lernen erste 2/3 Tage, Test letztes 1/3, je Stunde der Sitzung.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r344b.py").read()
exec(src.split("tsec = d.t.to_numpy() * 1000")[0])
SITZ = {"asien": ("trades_asien", 18 * 60, 24 * 60), "london": ("trades_london", 0, 9 * 60 + 14), "nyam": ("trades", 9 * 60 + 30, 12 * 60), "nypm": ("trades_nachmittag", 12 * 60, 16 * 60)}
tsec = d.t.to_numpy() * 1000; KL = ((8, 8), (12, 12), (20, 20), (12, 20), (20, 12))
REG = []
for sn_, s0 in SIG.items():
    for fn, fv in FILT.items():
        REG.append((f"{sn_} | {fn}", s0 if fn == "ohne" else np.where(s0 == fv, s0, 0).astype(np.int8)))
coin_dir = rng_.choice(np.array([-1, 1], np.int8), len(C))
rows = []
for sn, (ordner, m0, m1) in SITZ.items():
    FILES = sorted(glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet")); TG = [os.path.basename(f)[:10] for f in FILES]
    sel = [i for i, t in enumerate(TG) if t >= "2026-01-01"]; FILES = [FILES[i] for i in sel]; TG = [TG[i] for i in sel]; NL_ = int(len(TG) * 2 / 3); NH = int(np.ceil((m1 - m0) / 60))
    ACC = np.zeros((len(REG), len(KL), 2, NH, 2, 4))       # Regel, Klammer, (Regel/Muenze), Stunde, Periode, (n, Summe, +, -)
    for ti, (tg, f) in enumerate(zip(TG, FILES)):
        ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
        x = pd.read_parquet(f, columns=["price", "t"]); x = x[(x.t >= ts0) & (x.t < ts1)]
        if len(x) < 2000: continue
        ts, px = x.t.to_numpy(np.int64), x.price.to_numpy(float)
        a0, a1 = np.searchsorted(tsec, ts0 - 60000), np.searchsorted(tsec, ts1 - 10 * 60000)
        idx = np.arange(a0, a1); idx = idx[ok_basis[idx]]
        for r, (nm, sg_) in enumerate(REG):
            w = idx[sg_[idx] != 0]
            if not len(w): continue
            t_ein = tsec[w] + 60000
            for b, (tp, sl) in enumerate(KL):
                for c_ in (0, 1):
                    dr = (sg_[w] if c_ == 0 else coin_dir[w]).astype(np.int64)
                    te, p = tick_tag(ts, px, t_ein, dr, float(tp), float(sl), 31 * 60000, T, KOM)
                    if not len(p): continue
                    hi = np.minimum((te - ts0) // 3600000, NH - 1)
                    for col, val in enumerate((np.ones_like(p), p, np.maximum(p, 0), np.maximum(-p, 0))):
                        np.add.at(ACC[r, b, c_, :, 0 if ti < NL_ else 1, col], hi, val)
        if ti % 30 == 0: print(sn, tg, flush=True)
    for r, (nm, _) in enumerate(REG):
        for b, (tp, sl) in enumerate(KL):
            for h in list(range(NH)) + ["alle"]:
                A = ACC[r, b, :, :, :, :].sum(1) if h == "alle" else ACC[r, b, :, h, :, :]
                L, Tt = A[0, 0], A[0, 1]
                if L[0] < 30: continue
                rows.append(dict(Sitzung=sn, Regel=nm, Klammer=f"Z{tp}/S{sl}", Stunde=(h if h == "alle" else f"{(m0 + 60 * h) // 60:02d}:{(m0 + 60 * h) % 60:02d}"), Zeitraum=f"{TG[0]} bis {TG[-1]}",
                                 Trades=int(L[0] + Tt[0]), Trades_je_Tag=round((L[0] + Tt[0]) / len(TG), 2), PF_L=round(L[2] / max(L[3], 1e-9), 2), PF_T=round(Tt[2] / max(Tt[3], 1e-9), 2),
                                 Pkt_je_Trade=round((L[1] + Tt[1]) / max(L[0] + Tt[0], 1), 2), PnL_je_Tag_MNQ=round((L[1] + Tt[1]) * 2 / len(TG), 1),
                                 M_PF_L=round(A[1, 0, 2] / max(A[1, 0, 3], 1e-9), 2), M_PF_T=round(A[1, 1, 2] / max(A[1, 1, 3], 1e-9), 2)))
R = pd.DataFrame(rows); R.to_csv("nacht/r349b_indikatoren_sitzungen.csv", index=False); pd.set_option("display.width", 400); pd.set_option("display.max_rows", 200)
for sn in SITZ:
    S = R[(R.Sitzung == sn)]; A_ = S[S.Stunde == "alle"]
    ok = (S.PF_L > 1.1) & (S.PF_T > 1.1); okm = (S.M_PF_L > 1.1) & (S.M_PF_T > 1.1)
    print(f"\n=== {sn}: Felder {len(S)} | Lernen>1,1 UND Test>1,1: Regeln {ok.mean():.1%} vs Muenze {okm.mean():.1%} | ganze Sitzung: Median Pkt/Trade {A_.Pkt_je_Trade.median():+.2f}, positiv {(A_.Pkt_je_Trade > 0).mean():.0%}")
    top = S[S.Trades >= 60].sort_values("PF_L", ascending=False).head(12)
    print(top[["Regel", "Klammer", "Stunde", "Zeitraum", "Trades_je_Tag", "Pkt_je_Trade", "PF_L", "PF_T", "PnL_je_Tag_MNQ", "M_PF_L", "M_PF_T"]].to_string(index=False))
    print(f"  Auswahl-Test Top 12 -> PF Test Median {top.PF_T.median():.2f} (Muenze derselben Felder {top.M_PF_T.median():.2f})")
