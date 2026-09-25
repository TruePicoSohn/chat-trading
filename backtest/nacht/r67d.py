# Runde 67d: wie 67c, aber Auswahl auf dem GANZEN Zeitraum 2021-2026 (kein Split). Absicherung: Kandidat braucht PF gesamt >= 1,3
# und in JEDEM Jahr 2022-2025 PF >= 1,0. Start vom bisherigen Paket (original / Fensterende).
# (Vorlage 67c:) vom bisherigen 17er-Paket AUSGEHEN (original oder mit Fensterende-Zeitausstieg fuer Asien/London-Trades) und nur Kandidaten dazunehmen,
# die die t-Statistik 2021-24 deutlich verbessern (strenger Jahres-Filter wie 67b). Pruefung 2025/26 + Prop.
# (Vorlage 67b:) strengere gierige Auswahl gegen Ueberanpassung - Kandidat nur, wenn er in JEDEM Jahr 2022, 2023, 2024 einzeln PF >= 1,1 hat
# (und 2021-24 PF >= 1,3); Aufnahme nur bei deutlicher Verbesserung der t-Statistik. Vergleich mit dem bisherigen 17er-Paket (gleiche Rechnung),
# Pruefung 2025-09/2026 und Prop (5 Jahre + ab 2025) mit mehreren Risiko-Regeln.
import sys, io, contextlib, pickle, numba, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r61.py").read(); src = src[:src.index("ROH = {}")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import scalp
CAND = pickle.load(open("nacht/r67_cand.pkl", "rb"))
alle_tage = pd.DatetimeIndex(tage_idx); NT = len(alle_tage); A_END = np.searchsorted(alle_tage, pd.Timestamp("2025-01-01"))
def jahr_ok(cd):
    y = pd.to_datetime(cd["ta"], unit="s").year.to_numpy()
    return all(scalp.pf(cd["R"][y == j]) >= 1.0 and (y == j).sum() >= 5 for j in (2022, 2023, 2024, 2025))
C2 = [i for i, cd in enumerate(CAND) if scalp.pf(cd["R"]) >= 1.3 and jahr_ok(cd)]
print("Kandidaten nach Jahres-Filter:", len(C2), "von", len(CAND), flush=True)
@numba.njit
def _block(te, ta, o_):
    keep = np.zeros(len(te), np.bool_); frei = -1
    for k in o_:
        if te[k] >= frei: keep[k] = True; frei = ta[k]
    return keep
def symbol_tag(ids, mit_trades=False):
    if not ids: return np.zeros(NT)
    te = np.concatenate([CAND[i]["te"] for i in ids]).astype(np.int64); ta = np.concatenate([CAND[i]["ta"] for i in ids]).astype(np.int64)
    pr = np.concatenate([np.full(len(CAND[i]["te"]), p) for p, i in enumerate(ids)])
    k = _block(te, ta, np.lexsort((pr, te)))
    usd = np.concatenate([CAND[i]["usd"] for i in ids]); tag = np.concatenate([CAND[i]["tag"] for i in ids])
    if mit_trades:
        return pd.DataFrame({"t_ein": te[k], "t_aus": ta[k], "R": np.concatenate([CAND[i]["R"] for i in ids])[k], "stop": np.concatenate([CAND[i]["stop"] for i in ids])[k]})
    return np.bincount(tag[k], usd[k], minlength=NT)
def tstat(x):
    s = x.std(); return x.mean() / s * np.sqrt(len(x)) if s > 0 else 0.0
us = {k: NEU[k] for k in NEU if "us1000" in k[2]}; ALT = {**B15, **us}
src2 = open("nacht/r67.py").read(); exec(src2[src2.index("R68 = pickle.load"):src2.index("print(\"Kandidaten (Basis):\"")].replace("for key, g in R68[\"TR\"].items(): K.append((key[0], \"ICT: \" + key[1], g))", ""))
exec(src2[src2.index("TAGID = {}"):src2.index("# ---------------- Kandidaten-Arrays")])
TAGPOS = {d_: i for i, d_ in enumerate(alle_tage)}
def basis_arrays(fenster):
    B = {}
    for m_ in ("MGC", "ES", "MNQ", "MCL"):
        teile = []
        for p_, (k, v) in enumerate([(k, v) for k, v in ALT.items() if k[0] == m_]):
            g = pd.concat(v).reset_index(drop=True); var = varianten(m_, g)["Fensterende" if fenster else "original"]
            teile.append(pd.DataFrame({"t_ein": var[0], "t_aus": var[1], "R": var[2], "stop": g.stop.to_numpy(), "p": p_}))
        x = pd.concat(teile).sort_values(["t_ein", "p"]); frei = 0; keep = []
        for t0, t1 in zip(x.t_ein.to_numpy(), x.t_aus.to_numpy()): keep.append(t0 >= frei); frei = t1 if t0 >= frei else frei
        B[m_] = x[np.array(keep)][["t_ein", "t_aus", "R", "stop"]]
    return B
def als_cand(m_, df):
    pv = PVx[m_]; st = df.stop.to_numpy(); q = np.clip(np.floor(150 / (st * pv)), 1, 10); tag = pd.Series(datum(df.t_aus)).map(TAGPOS).to_numpy(); ok = ~pd.isna(tag)
    return dict(m=m_, basis="BASIS", aus="-", te=df.t_ein.to_numpy()[ok], ta=df.t_aus.to_numpy()[ok], R=df.R.to_numpy()[ok], stop=st[ok], usd=(q * df.R.to_numpy() * st * pv)[ok], tag=tag[ok].astype(np.int64), pf_a=0, pf_b=0)
ERG = {}
for fenster in (False, True):
    B = basis_arrays(fenster); SEL = {}; DT = {}
    for m_ in B:
        CAND.append(als_cand(m_, B[m_])); SEL[m_] = [len(CAND) - 1]; DT[m_] = symbol_tag(SEL[m_])
    genutzt = set(); log = []
    g0 = sum(DT.values()); print(f"\nBasis {'mit Fensterende' if fenster else 'original'}: 2021-24 {g0[:A_END].sum():,.0f} $ t {tstat(g0[:A_END]):.2f} | 2025/26 {g0[A_END:].sum():,.0f} $ t {tstat(g0[A_END:]):.2f}", flush=True)
    for schritt in range(30):
        gesamt = sum(DT.values()); basis_t = tstat(gesamt); best = (basis_t + 0.15, None, None)
        for ci in C2:
            cd = CAND[ci]
            if (cd["m"], cd["basis"]) in genutzt: continue
            neu_ = symbol_tag(SEL[cd["m"]] + [ci]); tot = gesamt - DT[cd["m"]] + neu_; ts_ = tstat(tot)
            if ts_ > best[0]: best = (ts_, ci, neu_)
        if best[1] is None: break
        ci = best[1]; cd = CAND[ci]; SEL[cd["m"]].append(ci); DT[cd["m"]] = best[2]; genutzt.add((cd["m"], cd["basis"]))
        tot = sum(DT.values())
        log.append(dict(schritt=schritt + 1, m=cd["m"], bot=cd["basis"][:80], ausstieg=cd["aus"], pf_gesamt=scalp.pf(cd["R"]), trades=len(cd["R"]),
                        t_gesamt=best[0], usd_gesamt=tot.sum()))
        print(log[-1]["schritt"], cd["m"], cd["basis"][:70], cd["aus"], round(best[0], 2), round(tot.sum()), flush=True)
    ERG[fenster] = (dict(SEL), pd.DataFrame(log))
pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 80)
for f_, (S_, L_) in ERG.items(): print("\n== Basis", "mit Fensterende" if f_ else "original"); print(L_.to_string(index=False, float_format=lambda v: f"{v:,.2f}"))
# ---- Vergleich: bisheriges 17er-Paket mit derselben Rechnung (150 $ je Trade)
us = {k: NEU[k] for k in NEU if "us1000" in k[2]}; ALT = {**B15, **us}
def paket_tage(bots):
    T_ = [einzeln([x for k in bots if k[0] == m for x in bots[k]]).assign(m=m) for m in set(k[0] for k in bots)]
    TR = pd.concat(T_); TR["pv"] = TR.m.map(PVx); q = np.clip(np.floor(150 / (TR.stop * TR.pv)), 1, 10)
    tg = pd.Series(datum(TR.t_aus)).map({d_: i for i, d_ in enumerate(alle_tage)}).to_numpy(); ok = ~pd.isna(tg)
    return np.bincount(tg[ok].astype(int), (q * TR.R * TR.stop * TR.pv).to_numpy()[ok], minlength=NT), TR
dA, TRA = paket_tage(ALT)
print(f"\nBisheriges 17er-Paket (150 $ je Trade): 2021-24 {dA[:A_END].sum():,.0f} $ (t {tstat(dA[:A_END]):.2f}) | 2025/26 {dA[A_END:].sum():,.0f} $ (t {tstat(dA[A_END:]):.2f}) | Trades/Monat {len(TRA) / 60:.1f}")
# ---- Prop: bisher vs. neue Auswahl nach 10 / 15 / 20 / alle Schritte, auch "bisher + neue Auswahl"
def prop(name, TR):
    global DAYS
    TR = TR.copy(); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {d: g for d, g in TR.groupby("tag")}
    DAYS = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx]
    D25 = [x for x in DAYS if x[0] >= pd.Timestamp("2025-01-01")]
    for pn, pol in (("15/8 %", POL["dynamisch 15 % / 8 %"]), ("10/6 %", dict(eval=dyn(0.10, 60, 300), fund=dyn(0.06, 60, 220))),
                    ("6/4 %", dict(eval=dyn(0.06, 50, 200), fund=dyn(0.04, 50, 150))), ("4/3 %", dict(eval=dyn(0.04, 40, 150), fund=dyn(0.03, 40, 120)))):
        for firma in ("Lucid", "MFFU"):
            ss = range(0, len(DAYS) - 500, 5); res = [konto_ev(s, pol, firma) for s in ss]; st = np.array([r[0] for r in res])
            erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]; ev_n, ev = kette(D25, pol, firma)
            print(f"{name:40s} {pn:7s} {firma:5s} | Tr/Mon {len(TR) / 60:5.1f} | bestanden {(st == 'bestanden').mean():.0%} geplatzt {(st == 'geplatzt').mean():.0%} "
                  f"1.Ausz {np.median(erste) if erste else float('nan'):.0f} Ø {np.mean([sum(b for _, b in r[1]) for r in res]):,.0f} $ | ab 2025: {ev_n} Eval, {len(ev)} Payouts, {sum(b for _, b in ev):,.0f} $", flush=True)
prop("bisher 17 Bots", TRA)
for f_, (S_, L_) in ERG.items():
    for nsch in sorted({0, min(5, len(L_)), min(10, len(L_)), min(15, len(L_)), len(L_)}):
        ids = {m_: v[:1 + sum(1 for r in L_.head(nsch).itertuples() if r.m == m_)] for m_, v in S_.items()}
        TR = pd.concat([symbol_tag(v, True).assign(m=m_) for m_, v in ids.items()])
        prop(f"{'Fensterende' if f_ else 'original'} + {nsch} neue", TR)

pickle.dump({f_: (S_, L_) for f_, (S_, L_) in ERG.items()}, open("nacht/r67d.pkl", "wb"))
