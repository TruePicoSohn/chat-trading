# Runde 346c: ABSORPTIONS-SCALP auf TICK-KERZEN (Nutzer handelt 500t / 1500t usw. in ATAS). Kerze = N Trades (Abschluesse), fortlaufend ab erstem Trade der Datei (09:14 NY).
# Regeln, Einstiege, Kosten, Kontrolle wie r346. Auftrag gueltig bis 3 weitere Kerzen fertig sind. Signal-Kerze muss nach 09:30 beginnen.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r346.py").read().split("def kerzen(")[0])
exec("def signale(" + open("nacht/r346.py").read().split("def signale(")[1].split("def auftraege(")[0])
def kerzen_t(x, N):
    t = x.t.to_numpy(np.int64); p = x.price.to_numpy(); z = x["size"].to_numpy(); sg = np.where(x.side.to_numpy() == "B", 1, -1)
    ci = np.arange(len(t)) // N; nC = int(ci[-1]) + 1; pmin = p.min(); li = np.round((p - pmin) / TK).astype(np.int64); K = int(li.max()) + 1
    vol = np.bincount(ci * K + li, z, nC * K).reshape(nC, K); dl = np.bincount(ci * K + li, z * sg, nC * K).reshape(nC, K)
    first = np.arange(nC) * N; last = np.minimum(first + N, len(t)) - 1
    O, Cc = p[first], p[last]; H = np.maximum.reduceat(p, first); L = np.minimum.reduceat(p, first)
    lev = pmin + np.arange(K) * TK; poc = lev[vol.argmax(1)]; V = vol.sum(1); D = dl.sum(1); bo, bu = np.maximum(O, Cc), np.minimum(O, Cc)
    du = (dl * (lev[None, :] < bu[:, None])).sum(1); do = (dl * (lev[None, :] > bo[:, None])).sum(1)
    ok = (last - first + 1) == N
    return dict(O=O, H=H, L=L, C=Cc, V=V, D=D, poc=poc, du=du, do=do, ok=ok, ende=t[last] + 1, start=t[first]), t, p
def auftraege_t(K_, sigs, art):
    t_s, dr, lvl, sl, g = [], [], [], [], []; n = len(K_["O"])
    for k, d in sigs:
        te = K_["ende"][k + 1]; t_s.append(te); dr.append(d); g.append(K_["ende"][min(k + 4, n - 1)] - te + 1)
        if art == 0: lvl.append(K_["poc"][k] + d * TK); sl.append(K_["poc"][k] - d * 3 * TK)
        elif art == 1: lvl.append((K_["H"][k + 1] + TK) if d == 1 else (K_["L"][k + 1] - TK)); sl.append((K_["L"][k] - 3 * TK) if d == 1 else (K_["H"][k] + 3 * TK))
        else: lvl.append(np.nan); sl.append(K_["poc"][k] - d * 3 * TK)
    return np.array(t_s, np.int64), np.array(dr, np.int64), np.array(lvl, float), np.array(sl, float), np.array(g, np.int64)
NT = (250, 500, 750, 1000, 1500, 2000, 3000)
GRID = list(itertools.product(NT, (0.0, 0.05, 0.1, 0.2), ("unter Koerper", "unteres Drittel"), ("A", "B")))
ARTEN = {0: "E1 Limit 1T ueber POC / SL 3T unter POC", 1: "E2 Stop 1T ueber Hoch k+1 / SL 3T unter Tief k", 2: "E3 Markt / SL 3T unter POC"}
FENSTER = {"Kill Zone 09:30-11:00": 11 * 60, "09:30-12:00": 12 * 60}
KOSTEN = {"MNQ": 1.24, "NQ": 0.25}
erg = {}; rng = np.random.default_rng(3463); t0 = time.time(); ntage = 0
for ti, (tag, f) in enumerate(zip(TAGE, FILES)):
    x = pd.read_parquet(f, columns=["price", "size", "side", "t"])
    t930 = int(pd.Timestamp(f"{tag} 09:30", tz="America/New_York").tz_convert("UTC").value // 1_000_000)
    if (x.t >= t930).sum() < 1000: continue
    ntage += 1
    for N in NT:
        K_, ts, px = kerzen_t(x, N); nC = len(K_["O"])
        ab930 = K_["start"] >= t930
        for (N_, x_, pocdef, conf) in [g for g in GRID if g[0] == N]:
            sigs = [(k, d) for k, d in signale(K_, x_, pocdef, conf) if ab930[k] and k + 1 < nC]
            kand = np.flatnonzero(ab930[:-2])
            zuf = sorted((int(k), int(dd)) for k, dd in zip(rng.choice(kand, len(sigs)) if len(kand) else [], rng.choice([-1, 1], len(sigs))))
            for art in ARTEN:
                for kon, s_ in (("Setup", sigs), ("Zufall", zuf)):
                    if not s_: continue
                    a_ = auftraege_t(K_, s_, art)
                    for fn, fe in FENSTER.items():
                        t_ende = t930 + (fe - 570) * 60000
                        for rr in (1.0, 2.0, 3.0):
                            r_, _ = handel(ts, px, a_[0], a_[1], art, a_[2], a_[3], rr, a_[4], t_ende, 0.0)
                            if len(r_): erg.setdefault((N, x_, pocdef, conf, art, fn, rr, kon), []).append((ti, r_))
    if ti % 40 == 0: print(tag, f"{time.time() - t0:.0f}s", flush=True)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9); nT = len(TAGE); nL = int(nT * 2 / 3)
rows = []
for key, lst in erg.items():
    N, x_, pocdef, conf, art, fn, rr, kon = key
    ti = np.concatenate([np.full(len(r), t) for t, r in lst]); r = np.concatenate([r for _, r in lst]); L_ = ti < nL
    for kn, kom in KOSTEN.items():
        v = r - kom; tp = pd.Series(v * (2 if kn == "MNQ" else 20)).groupby(ti).sum().reindex(range(nT)).fillna(0)
        rows.append(dict(Kontrolle=kon, Markt=kn, Kerze=f"{N}t", Docht_Delta=f"{x_:.0%}", POC=pocdef, Bestaetigung=conf, Einstieg=ARTEN[art][:2], Fenster=fn, CRV=f"1:{rr:.0f}",
                         Zeitraum=f"{TAGE[0]} bis {TAGE[-1]}", Trades=len(v), Trades_je_Tag=round(len(v) / ntage, 2), Treffer=round((v > 0).mean(), 2), Pkt_je_Trade=round(v.mean(), 2),
                         PF=round(pf(v), 2), PF_Lernen=round(pf(v[L_]), 2), PF_Test=round(pf(v[~L_]), 2), PnL_je_Tag_USD=round(tp.sum() / ntage, 1), PnL_Test_je_Tag=round(tp.iloc[nL:].sum() / max(1, ntage - nL), 1)))
R = pd.DataFrame(rows); R.to_csv("nacht/r346c_tickkerzen.csv", index=False)
pd.set_option("display.width", 400); pd.set_option("display.max_rows", 200)
NQ = R[(R.Markt == "NQ") & (R.Trades >= 60)]; S = NQ[NQ.Kontrolle == "Setup"]; Z = NQ[NQ.Kontrolle == "Zufall"]
print(f"\nNQ: {len(S)} Setup-Varianten | PF Lernen>1 UND Test>1: {((S.PF_Lernen > 1) & (S.PF_Test > 1)).mean():.0%} (Zufall {((Z.PF_Lernen > 1) & (Z.PF_Test > 1)).mean():.0%}) | Pkt/Trade Median Setup {S.Pkt_je_Trade.median():+.2f}, Zufall {Z.Pkt_je_Trade.median():+.2f}")
print("\nJe Tick-Kerze (Kill Zone, CRV 1:3, Bestaetigung B, Docht 5 %, POC unter Koerper) - Nachbar-Robustheit:")
print(S[(S.Fenster.str.startswith("Kill")) & (S.CRV == "1:3") & (S.Bestaetigung == "B") & (S.Docht_Delta == "5%") & (S.POC == "unter Koerper")][["Kerze", "Einstieg", "Zeitraum", "Trades", "Trades_je_Tag", "Treffer", "Pkt_je_Trade", "PF", "PF_Lernen", "PF_Test", "PnL_je_Tag_USD"]].to_string(index=False))
print("\nJe Tick-Kerze: Anteil Varianten mit PF Lernen>1 und Test>1 (Setup vs Zufall), E2:")
for N in NT:
    a = S[(S.Kerze == f"{N}t") & (S.Einstieg == "E2")]; b = Z[(Z.Kerze == f"{N}t") & (Z.Einstieg == "E2")]
    print(f"  {N}t: Setup {((a.PF_Lernen > 1) & (a.PF_Test > 1)).mean():.0%} ({len(a)}) | Zufall {((b.PF_Lernen > 1) & (b.PF_Test > 1)).mean():.0%} | Median PF Setup {a.PF.median():.2f}")
top = S.sort_values("PF_Lernen", ascending=False).head(20)
print("\nTop 20 nach PF Lernen:"); print(top[["Kerze", "Docht_Delta", "POC", "Bestaetigung", "Einstieg", "Fenster", "CRV", "Trades", "Trades_je_Tag", "Treffer", "PF_Lernen", "PF_Test", "PnL_je_Tag_USD"]].to_string(index=False))
print(f"Auswahl-Test: Top 20 -> PF Test Median {top.PF_Test.median():.2f}")
print("\nWoertlich (E1, Kill Zone, 1:3) je Tick-Kerze: PF Median", S[(S.Einstieg == "E1") & (S.CRV == "1:3") & S.Fenster.str.startswith("Kill")].groupby("Kerze").PF.median().round(2).to_dict())
