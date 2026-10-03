# Runde 366: (A) MASCHINEN-PRUEFUNG mit Zufallstrades: symmetrische Klammern muessen brutto ~0 und ~50 % Winrate ergeben; Ziel-Fuellung bei Beruehrung vs 1 Tick durch.
# (B) MEAN REVERSION AUF RENKO (Nutzer: >= 55 % Winrate, sehr viele Trades): nach k gleichfarbigen Steinen GEGEN die Richtung, Ziel m Steine (Limit), Stop s Steine.
# Nur MNQ-Ticks, alle Sitzungen. Lucid-Kosten: 1 $ Gebuehr je Runde (= 0,5 Pkt) + 1 Tick Schlupf auf Markt-Einstieg und Stop-Ausstieg; Limit-Ziel ohne Schlupf.
import sys, glob, os, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r360.py").read().split("@numba.njit\ndef system(")[0])
@numba.njit
def zufall(px, ts, tp_t, sl_t, alle_ms, beruehrung, seed, t_ende):
    np.random.seed(seed); out = np.empty(len(px) + 10); k = 0; i = 0; naechst = ts[0]
    while i < len(px) - 1:
        if ts[i] >= t_ende: break
        if ts[i] < naechst: i += 1; continue
        d = 1 if np.random.random() < 0.5 else -1; e = px[i] + d * TK; tp = e + d * tp_t * TK; sl = e - d * sl_t * TK; r = np.nan; m = i + 1
        while m < len(px):
            p = px[m]
            if (d == 1 and p <= sl) or (d == -1 and p >= sl): r = ((min(p, sl) if d == 1 else max(p, sl)) - d * TK - e) * d; break
            if (d == 1 and (p >= tp if beruehrung else p >= tp + TK)) or (d == -1 and (p <= tp if beruehrung else p <= tp - TK)): r = (tp - e) * d; break
            m += 1
        if np.isnan(r): break
        out[k] = r; k += 1; naechst = ts[m] + alle_ms; i = m + 1
    return out[:k]
@numba.njit
def fade(px, ts, box_t, rev, kk, m_st, s_st, beruehrung, t_ende):
    box = box_t * TK; I, D, WL, WH = steine(px, box, rev); nb = len(I); out = np.empty(nb + 5); k = 0
    pos = 0; e = 0.0; tp = 0.0; sl = 0.0; j = 0; prev = 0; lauf = 0
    for i in range(len(px)):
        p = px[i]
        if pos != 0:
            if (pos == 1 and p <= sl) or (pos == -1 and p >= sl): out[k] = ((min(p, sl) if pos == 1 else max(p, sl)) - pos * TK - e) * pos; k += 1; pos = 0
            elif (pos == 1 and (p >= tp if beruehrung else p >= tp + TK)) or (pos == -1 and (p <= tp if beruehrung else p <= tp - TK)): out[k] = (tp - e) * pos; k += 1; pos = 0
            elif ts[i] >= t_ende: out[k] = (p - pos * TK - e) * pos; k += 1; pos = 0
        if ts[i] >= t_ende: break
        while j < nb and I[j] == i:
            d = D[j]; lauf = (lauf + 1) if d == prev else 1; prev = d
            if pos == 0 and lauf == kk:                                   # genau beim k-ten Stein gegen die Bewegung
                pos = -d; e = p + pos * TK; tp = e + pos * m_st * box; sl = e - pos * s_st * box
            j += 1
    return out[:k]
SITZ = {"NY-Vormittag": ("trades", 570, 720, "2025-09-01"), "NY-Nachmittag": ("trades_nachmittag", 720, 960, "2026-01-01"), "London": ("trades_london", 0, 554, "2026-01-01"), "Asien": ("trades_asien", 1080, 1440, "2026-01-01")}
ZB = [(4, 4), (8, 8), (16, 16), (4, 12), (8, 24)]
FC = list(itertools.product((6, 12, 24, 48), (1, 2), (3, 5, 8), (1, 2), (2, 3, 4), (True, False)))
FC = [c for c in FC if c[4] > c[3] or (c[3] == 1 and c[4] == 2)]
rowsA = []; rowsB = []
for sn, (ordner, m0, m1, ab) in SITZ.items():
    A = {}; B = {}; tage = []
    for f in sorted(f for f in glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet") if os.path.basename(f)[:10] >= ab):
        tg = os.path.basename(f)[:10]; ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
        x = pd.read_parquet(f, columns=["price", "t"]); x = x[(x.t >= ts0) & (x.t < ts1)]
        if len(x) < 2000: continue
        tage.append(tg); px, ts = x.price.to_numpy(float), x.t.to_numpy(np.int64)
        for tp, sl in ZB:
            for be in (True, False): A.setdefault((tp, sl, be), []).append(zufall(px, ts, tp, sl, 20000, be, len(tage), ts1 - 60000))
        for c in FC: B.setdefault(c, []).append((tg, fade(px, ts, *c, ts1 - 60000)))
    for (tp, sl, be), l in A.items():
        g = np.concatenate(l)
        rowsA.append(dict(Sitzung=sn, Ziel_Ticks=tp, Stop_Ticks=sl, Fuellung="Beruehrung" if be else "1 Tick durch", Trades=len(g), Winrate=f"{(g > 0).mean():.1%}",
                          Erwartung_Winrate_Zufall=f"{sl / (tp + sl):.1%}", Brutto_Pkt=round(g.mean(), 3)))
    grenze = tage[int(len(tage) * 2 / 3)]
    for (b, rev, kk, m_, s_, be), l in B.items():
        g = np.concatenate([a for _, a in l]); Lm = np.concatenate([np.full(len(a), t < grenze) for t, a in l])
        if len(g) < 50: continue
        v = (g - 0.5) * 2; tag = np.array([((a - 0.5) * 2).sum() for _, a in l]); eq = np.cumsum(tag)
        rowsB.append(dict(Sitzung=sn, Renko=b, Umkehr=rev, nach_k_Steinen=kk, Ziel_Steine=m_, Stop_Steine=s_, Fuellung="Beruehrung" if be else "1 Tick durch", Trades_je_Tag=round(len(g) / len(tage), 1),
                          Winrate=round((v > 0).mean() * 100, 1), Brutto_Pkt=round(g.mean(), 3), Netto_USD_je_Trade=round(v.mean(), 2), PF=round(v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9), 2),
                          PF_L=round(v[Lm & (v > 0)].sum() / max(-v[Lm & (v <= 0)].sum(), 1e-9), 2), PF_T=round(v[~Lm & (v > 0)].sum() / max(-v[~Lm & (v <= 0)].sum(), 1e-9), 2),
                          PnL_je_Tag=round(tag.mean(), 1), schlechtester_Tag=round(tag.min()), max_Rueckgang=round((eq - np.maximum.accumulate(eq)).min())))
    print(sn, len(tage), flush=True)
RA = pd.DataFrame(rowsA); RB = pd.DataFrame(rowsB); RA.to_csv("nacht/r366a_zufall.csv", index=False); RB.to_csv("nacht/r366b_fade.csv", index=False)
pd.set_option("display.width", 320); pd.set_option("display.max_rows", 300)
print("\n(A) ZUFALLSTRADES (Pruefung der Maschine), brutto vor Gebuehr (inkl. 1 Tick Einstiegs-Schlupf, Stop-Schlupf):"); print(RA.to_string(index=False))
print(f"\n(B) MEAN REVERSION: Varianten {len(RB)} | PF > 1: {(RB.PF > 1).mean():.1%} | Winrate >= 55 % UND PF > 1: {((RB.Winrate >= 55) & (RB.PF > 1)).mean():.1%}")
print("Median PF je Steingroesse x Fuellung:"); print(RB.pivot_table(index="Renko", columns="Fuellung", values="PF", aggfunc="median").round(2).to_string())
ok = RB[(RB.Winrate >= 55) & (RB.Trades_je_Tag >= 10)]
top = ok.sort_values("PF_L", ascending=False).head(20); print(f"\nWinrate >= 55 % und >= 10 Trades/Tag: Top 20 nach PF Lernen -> PF Test Median {top.PF_T.median():.2f}"); print(top.to_string(index=False))
