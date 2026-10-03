# Runde 344c: TAGESART -> ANDERE STRATEGIE, mit den PLAN-Bausteinen (5 Jahre, exakt wie r341). Je Baustein x Tagesmerkmal (vor 09:30 bekannt, Grenzen aus Lernen <=2023):
# Summe/PF in Lernen, Pruefen, Test. Regel "Baustein an Tagesart X aussetzen", wenn er dort in Lernen UND Pruefen verliert -> Wirkung im Test 2026 und auf den ganzen Plan.
# Kontrolle: gleich viele zufaellige Tage aussetzen (200 Wiederholungen).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r341.py").read(); exec(src.split("# ---- neue Bausteine")[0])
import markt, bib, kalender
d = markt.lade("MNQ").reset_index(drop=True); ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
mi = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); ses = (ny + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d").to_numpy()
D = pd.DataFrame(dict(ses=ses, mi=mi, o=d.o, h=d.h, l=d.l, c=d.c))
r_ = D[(D.mi >= 570) & (D.mi < 960)].groupby("ses").agg(ro=("o", "first"), rh=("h", "max"), rl=("l", "min"), rc=("c", "last"))
n_ = D[(D.mi >= 1080) | (D.mi < 570)].groupby("ses").agg(nh=("h", "max"), nl=("l", "min"))
F = r_.join(n_); F["atr"] = (F.rh - F.rl).rolling(14).mean().shift(1)
F["Luecke/ATR"] = ((F.ro - F.rc.shift(1)) / F.atr).abs(); F["Nacht-Spanne/ATR"] = (F.nh - F.nl) / F.atr; F["Vortags-Spanne/ATR"] = ((F.rh - F.rl) / F.atr).shift(1)
F["Vortag Schluss-Lage"] = ((F.rc - F.rl) / (F.rh - F.rl)).shift(1); F["ATR vs 120T-Median"] = F.atr / F.atr.rolling(120).median()
tt = bib.trend_minute("MNQ").reindex(d.t + 60).fillna(0).to_numpy(); tts = pd.Series(np.abs(tt), index=ses)[mi == 569]; F["60m-Trend |w|"] = tts[~tts.index.duplicated()].reindex(F.index)
dts = pd.to_datetime(F.index); F["Wochentag"] = dts.dayofweek; F["Verfall-Woche"] = ((dts.day >= 15) & (dts.day <= 21)).astype(int)
F["Montag nach Verfall"] = ((dts.dayofweek == 0) & (dts.day >= 18) & (dts.day <= 24)).astype(int); F["News-Tag"] = F.index.isin(list(kalender.NEWS)).astype(int)
F = F.reindex(TAGE_); TA = np.array(TAGE_); per = np.where(TA < "2024-01-01", 0, np.where(TA < "2026-01-01", 1, 2))
MERK = {}
for k in ["Luecke/ATR", "Nacht-Spanne/ATR", "Vortags-Spanne/ATR", "Vortag Schluss-Lage", "ATR vs 120T-Median", "60m-Trend |w|"]:
    q1, q2 = np.nanpercentile(F[k].to_numpy()[per == 0], [33.3, 66.7]); v = F[k].to_numpy(); MERK[k] = np.where(np.isnan(v), -1, np.where(v <= q1, 0, np.where(v <= q2, 1, 2)))
for k in ["Wochentag", "Verfall-Woche", "Montag nach Verfall", "News-Tag"]: MERK[k] = F[k].fillna(-1).astype(int).to_numpy()
NAMEN_W = {"Wochentag": ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]}; ST = ["niedrig", "mittel", "hoch"]
wert = lambda k, v: NAMEN_W[k][v] if k in NAMEN_W else (["nein", "ja"][v] if k in ("Verfall-Woche", "Montag nach Verfall", "News-Tag") else ST[v])
TI = {t: i for i, t in enumerate(TAGE_)}
KP = {k: konto_ex(v)[0] for k, v in ROWS.items()}
rows = []; regeln = []
for b_, p in KP.items():
    for k, m in MERK.items():
        for v in np.unique(m[m >= 0]):
            msk = m == v; s3 = [p[msk & (per == q)].sum() for q in range(3)]; n3 = [int(((p != 0) & msk & (per == q)).sum()) for q in range(3)]
            rows.append(dict(Baustein=b_, Merkmal=k, Wert=wert(k, v), Lernen=round(s3[0]), Pruefen=round(s3[1]), Test=round(s3[2]), Tage_L=n3[0], Tage_P=n3[1], Tage_T=n3[2]))
            if s3[0] < 0 and s3[1] < 0 and n3[0] >= 20 and n3[1] >= 15: regeln.append((b_, k, v))
R = pd.DataFrame(rows); R.to_csv("nacht/r344c_bausteine_tagesart.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
neg = R[(R.Lernen < 0) & (R.Pruefen < 0) & (R.Tage_L >= 20) & (R.Tage_P >= 15)]
print(f"Baustein x Tagesart: {len(R)} Felder; in Lernen UND Pruefen negativ: {len(neg)}; davon im Test 2026 ebenfalls negativ: {(neg.Test < 0).sum()} (positiv {(neg.Test > 0).sum()}, 0 = {(neg.Test == 0).sum()})")
print(neg.sort_values("Test").to_string(index=False))
# Plan mit Aussetz-Regeln
def plan_ohne(regs, zufall=None):
    out = []
    for b_, rr in ROWS.items():
        for r in rr:
            i = TI.get(r[1])
            if i is None: continue
            if zufall is not None:
                if zufall.get((b_, i), False): continue
            elif any(b2 == b_ and MERK[k][i] == v for b2, k, v in regs): continue
            out.append(r)
    return out
def kz(rows_):
    pp, tt_, _ = konto_ex(rows_); lp = pp[per < 2]; tp_ = pp[per == 2]
    return dict(Sharpe_21_25=round(lp.mean() / (lp.std() + 1e-9) * np.sqrt(252), 2), Sharpe_2026=round(tp_.mean() / (tp_.std() + 1e-9) * np.sqrt(252), 2), Summe_21_25=round(pp[per < 2].sum()), Summe_2026=round(tp_.sum()),
                maxDD=round((np.cumsum(pp) - np.maximum.accumulate(np.cumsum(pp))).min()), schl_Tag=round(tt_.min()))
basis = kz(sum(ROWS.values(), [])); mit = kz(plan_ohne(regeln))
print("\nPlan heute:            ", basis); print(f"Plan mit {len(regeln)} Aussetz-Regeln:", mit)
rng = np.random.default_rng(344); ausgesetzt = {}
for b_, k, v in regeln: ausgesetzt[b_] = ausgesetzt.get(b_, 0) + 0
anteil = {b_: np.mean([any(b2 == b_ and MERK[k][i] == v for b2, k, v in regeln) for i in range(len(TAGE_))]) for b_ in ROWS}
zs = []
for _ in range(200):
    z = {(b_, i): True for b_, a in anteil.items() if a > 0 for i in np.flatnonzero(rng.random(len(TAGE_)) < a)}
    zs.append(kz(plan_ohne([], z))["Sharpe_2026"])
print(f"Zufaellig gleich viele Tage aussetzen: Sharpe 2026 Median {np.median(zs):.2f} (10-90 %: {np.percentile(zs, 10):.2f}-{np.percentile(zs, 90):.2f}); Anteil ausgesetzter Tage je Baustein: " + ", ".join(f"{b_} {a:.0%}" for b_, a in anteil.items()))
# Umgekehrt: Baustein NUR an seiner besten Tagesart (Lernen+Pruefen positiv, Test?)
pos = R[(R.Lernen > 0) & (R.Pruefen > 0)]; print(f"\nFelder in Lernen UND Pruefen positiv: {len(pos)} von {len(R)}; im Test positiv: {(pos.Test > 0).mean():.0%} (alle Felder im Test positiv: {(R.Test > 0).mean():.0%})")
