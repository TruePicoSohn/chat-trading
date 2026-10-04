# Runde 386: Winkler Trading "Orderflow-Trading mit klaren Regeln" (Fassung 1.0, Okt 2026) – Setups S1-S5 auf MNQ-Ticks, NUR NY-Zeit.
# Umsetzung moeglichst woertlich nach Regelkarte/Lernpapier; NICHT messbar (keine Orderbuchdaten): "Liquiditaet haelt", "Gegenliquiditaet weg", Options-Gamma, News-Kalender.
#   -> S1/S3: beide messbaren Zeichen Absorption + Divergenz noetig (statt 2 von 3); S4: Absorption gegen Ruecklauf + kein neues CVD-Extrem; S2: Initiative + Tempo.
# Kontext: Vortages-Kasse (09:30-16:00 ET) -> PDH/PDL/PDC, POC/VAH/VAL (70 %); Nacht ONH/ONL (18:00 Vortag - 09:30); IBH/IBL ab 10:30. Zonen = Level +-10 Pkt.
# Tageszustand: Eroeffnung in Vortages-VA -> Balance; ausserhalb: Rueckkehr (1m-Schluss in VA) ohne Akzeptanz -> Balance; Akzeptanz (2 1m-Schluesse jenseits Zone um VAH/VAL/IBH/IBL) -> Trend; sonst unklar.
# Volatilitaetsfilter (S1/S3) ab 10:30: Tagesspanne >= 1,3 x Median 20 Vortage -> keine Umkehr.
# Zeichen: Absorption = Kerzendelta in Stossrichtung unter den 10 % staerksten der Sitzung, Kerzen-POC in 2 Ticks am Extrem, Schluss in Gegenhaelfte; Divergenz = neues Sitzungsextrem ohne neues CVD-Extrem;
#   Initiative = Koerperschluss >= 2 Ticks jenseits der Zone UND (Delta top 10 % ODER >= 3 gestapelte diagonale Imbalances (Faktor 3)); Tempo = Kerzenspanne >= 2 x Schnitt der 10 Vorkerzen.
# Einstieg Stop-Market 1 Tick jenseits Signalkerze, 3 Kerzen gueltig (+1 Tick Schlupf); Stop 2 Ticks jenseits Extrem (max 40 Pkt, +1 Tick Schlupf); Ziel naechste Gegenzone/VWAP/POC, >= 1,5 R netto
#   (Papier-Kosten 1,25 Pkt fuer die R-Pruefung); Ziel Limit 1 Tick durch; Break-even ab +1 R; Zeitstopp 15 min ohne +0,5 R; max 2 Versuche je Zone/Tag; Tag: max 5 Trades, -3 R Stopp,
#   nach 2 Verlusten 15 min Pause, nach 3 Verlusten Schluss. Fenster 10:00-12:30 und 14:00-15:50 ET, flat 15:59. Lucid-Gebuehr 1 $ je Runde. S5: Volumen >= 6 x Schnitt 20 Vorkerzen, OCO.
# Pruefung: feste Regeln (keine Optimierung) -> ganzer Zeitraum ist Test; dazu Permutationstest (1-Min-Bloecke von HEUTE umgeordnet, Levels bleiben echt).
import sys, glob, os; sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
sys.path.insert(0, "nacht"); from metriken import kennzahlen
TK = 0.25; ZONE = 10.0; KOST_R = 1.25; GEB = 0.5; MIN_Z = int(os.environ.get('MIN_Z', 2))   # 2 = streng (2 messbare Zeichen), 1 = angenaehert (Orderbuch-Zeichen als erfuellt angenommen)
from collections import Counter; DIAG = Counter()
P = "daten/ticks_MNQ/"
def ts0(tg, minute): return int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + minute * 60000
def lies(ordner, tg):
    f = f"{P}{ordner}/{tg}.parquet"
    return pd.read_parquet(f) if os.path.exists(f) else None
def rth(tg):
    a = lies("trades", tg); b = lies("trades_nachmittag", tg)
    if a is None or b is None: return None
    x = pd.concat([a[a.t < ts0(tg, 720)], b[b.t >= ts0(tg, 720)]]); return x[(x.t >= ts0(tg, 570)) & (x.t < ts0(tg, 960))]
def profil(x):
    p = np.round(x.price.to_numpy() / 1.0) * 1.0; v = x["size"].to_numpy(float); s = pd.Series(v).groupby(p).sum().sort_index()
    poc = s.idxmax(); tot = s.sum(); pr = s.index.to_numpy(); vv = s.to_numpy(); i = int(np.argmax(vv)); lo = hi = i; acc = vv[i]
    while acc < 0.7 * tot and (lo > 0 or hi < len(vv) - 1):
        up = vv[hi + 1] if hi < len(vv) - 1 else -1; dn = vv[lo - 1] if lo > 0 else -1
        if up >= dn: hi += 1; acc += up
        else: lo -= 1; acc += dn
    return poc, pr[hi], pr[lo]
ROLL_NACH = {"2026-03-19", "2026-06-17", "2026-09-17"}
def tage_liste():
    return sorted(os.path.basename(f)[:10] for f in glob.glob(P + "trades_nachmittag/*.parquet"))
def tag_daten(tg, vortag):
    x = rth(tg); xv = rth(vortag)
    if x is None or xv is None or len(x) < 50000 or len(xv) < 50000: return None
    asien = lies("trades_asien", vortag); lon = lies("trades_london", tg); ny = lies("trades", tg)
    teile = []
    if asien is not None: teile.append(asien[(asien.t >= ts0(vortag, 1080))])
    if lon is not None: teile.append(lon)
    if ny is not None: teile.append(ny[ny.t < ts0(tg, 570)])
    on = pd.concat(teile) if teile else None
    if on is None or len(on) < 1000: return None
    onp = on.price.to_numpy(float); d = np.diff(onp)
    if np.abs(d).max() > 100: return None                                   # Rolltag in der Nacht -> Tag auslassen
    poc, vah, val = profil(xv)
    lv = dict(PDH=xv.price.max(), PDL=xv.price.min(), PDC=xv.price.iloc[-1], VPOC=poc, VAH=vah, VAL=val, ONH=onp.max(), ONL=onp.min(), spanne_vortag=xv.price.max() - xv.price.min())
    return x, lv
def kerzen(x, t0):
    px = x.price.to_numpy(float); ts = x.t.to_numpy(np.int64); sz = x["size"].to_numpy(float); bs = np.where(x.side.to_numpy() == "B", 1.0, -1.0)
    m = (ts - t0) // 60000; df = pd.DataFrame(dict(m=m, p=px, v=sz, d=sz * bs, ask=np.where(bs > 0, sz, 0), bid=np.where(bs < 0, sz, 0)))
    g = df.groupby("m"); K = g.agg(O=("p", "first"), H=("p", "max"), L=("p", "min"), C=("p", "last"), V=("v", "sum"), D=("d", "sum"))
    fp = df.groupby(["m", "p"]).agg(v=("v", "sum"), ask=("ask", "sum"), bid=("bid", "sum")).reset_index()
    poc = fp.loc[fp.groupby("m").v.idxmax()].set_index("m").p; K["POC"] = poc
    sb = {}; ss = {}
    for mm, f in fp.groupby("m"):
        f = f.set_index("p"); a = f.ask; b = f.bid; pr = f.index.to_numpy(); run_b = run_s = best_b = best_s = 0
        for p_ in pr:
            bb = b.get(p_ - TK, 0); aa = a.get(p_ + TK, 0); kb = bb > 0 and a.get(p_, 0) >= 3 * bb; ks = aa > 0 and b.get(p_, 0) >= 3 * aa   # nur echte Vergleiche (Gegenseite > 0)
            run_b = run_b + 1 if kb else 0; run_s = run_s + 1 if ks else 0; best_b = max(best_b, run_b); best_s = max(best_s, run_s)
        sb[mm] = best_b; ss[mm] = best_s
    K["IMB_B"] = pd.Series(sb); K["IMB_S"] = pd.Series(ss); K["CVD"] = K.D.cumsum()
    vw = (df.p * df.v).groupby(df.m).sum().cumsum() / df.v.groupby(df.m).sum().cumsum(); K["VWAP"] = vw
    return K.reset_index(), px, ts
def simuliere(tg, x, lv, spannen20, px=None, ts=None):
    t0 = ts0(tg, 570)
    if px is not None: x = pd.DataFrame(dict(price=px, t=ts, size=x["size"].to_numpy(), side=x.side.to_numpy()))
    K, px, ts = kerzen(x, t0); n = len(K); O, H, L, C, V, D = (K[c].to_numpy(float) for c in "OHLCVD")
    POC = K.POC.to_numpy(float); CVD = K.CVD.to_numpy(float); VW = K.VWAP.to_numpy(float); IB = K.IMB_B.to_numpy(); IS = K.IMB_S.to_numpy(); mi = K.m.to_numpy()
    zonen = {k: lv[k] for k in ("PDH", "PDL", "VAH", "VAL", "VPOC", "ONH", "ONL")}
    eroeff = O[0]; in_va = lv["VAL"] <= eroeff <= lv["VAH"]; zust = "B" if in_va else "U"
    ibh = H[:60].max() if n >= 60 else np.nan; ibl = L[:60].min() if n >= 60 else np.nan
    med20 = np.median(spannen20) if len(spannen20) >= 20 else np.nan
    trades = []; versuche = {}; offen = None; tag_r = 0.0; verl_folge = 0; pause_bis = -1; schluss = False; n_tr = 0
    def fenster(k): mm = mi[k] + 1; return (30 <= mm < 180) or (270 <= mm < 380)      # Kerzenschluss 10:00-12:30, 14:00-15:50
    def top10(k, richtung):
        vals = D[:k + 1] * richtung; return vals[k] > 0 and vals[k] >= np.quantile(vals, 0.9)
    def absorption(k, stoss):   # stoss -1 = nach unten (Long-Idee), +1 = nach oben
        if not top10(k, stoss): return False
        mid = (H[k] + L[k]) / 2
        if stoss == -1: return POC[k] <= L[k] + TK and C[k] > mid
        return POC[k] >= H[k] - TK and C[k] < mid
    def divergenz(k, stoss):
        if k < 2: return False
        if stoss == -1: return L[k] < L[:k].min() and CVD[k] > CVD[:k].min()
        return H[k] > H[:k].max() and CVD[k] < CVD[:k].max()
    def initiative(k, z, richt):
        if richt == -1: koerper_ok = C[k] <= z - ZONE - 2 * TK
        else: koerper_ok = C[k] >= z + ZONE + 2 * TK
        return koerper_ok and (top10(k, richt) or (IS[k] if richt == -1 else IB[k]) >= 3)
    def tempo(k): return k >= 10 and (H[k] - L[k]) >= 2 * np.mean(H[k - 10:k] - L[k - 10:k])
    def ziele(richt, entry, k):
        refs = [VW[k]] + [v for v in zonen.values()] + ([ibh, ibl] if k >= 59 else [])
        kand = [(r - ZONE if richt == 1 else r + ZONE) if r not in (VW[k],) else r for r in refs]
        kand = [c for c in kand if (c - entry) * richt > 0]
        return min(kand, key=lambda c: abs(c - entry)) if kand else None
    def plane(setup, k, richt, stop_extrem, zone_name):
        nonlocal offen
        if offen is not None: return
        sig_h, sig_l = H[k], L[k]; entry = sig_h + TK if richt == 1 else sig_l - TK
        stp = stop_extrem - 2 * TK if richt == 1 else stop_extrem + 2 * TK; dist = (entry - stp) * richt
        if dist <= 0 or dist > 40: DIAG[f"{setup} Stop > 40 Pkt"] += 1; return
        DIAG[f"{setup} geplant"] += 1
        if setup == "S5": ziel = entry + richt * 1.5 * dist
        else:
            ziel = ziele(richt, entry, k)
            if ziel is None: return
            if ((ziel - entry) * richt - KOST_R) / (dist + KOST_R) < 1.5: DIAG[f"{setup} Ziel < 1,5 R"] += 1; return
        offen = dict(setup=setup, richt=richt, entry=entry, stp=stp, ziel=ziel, dist=dist, k_sig=k, gueltig=k + 3 if setup != "S5" else k + 15, zone=zone_name, aktiv=False)
    # Zustandsverfolgung je Zone
    test = {}            # S1: laufender Test {zone: (richtung_stoss, extrem, k_extrem, zeichen-set)}
    ausbruch = {}        # S3
    akz = {}             # S4: Akzeptanz-Info
    bruch_s2 = {}        # S2: Kontakte
    spitze_letzt = -5
    for k in range(n):
        # ---- Ausfuehrung offener Order / Position auf Ticks der Kerze k
        a = np.searchsorted(ts, t0 + mi[k] * 60000); b = np.searchsorted(ts, t0 + (mi[k] + 1) * 60000)
        if offen is not None and k > offen["k_sig"]:
            o = offen
            for i in range(a, b):
                p = px[i]; r = o["richt"]
                if not o["aktiv"]:
                    if (r == 1 and p >= o["entry"]) or (r == -1 and p <= o["entry"]):
                        if o["setup"] == "S5" and "oco_gegen" in o: pass
                        o["aktiv"] = True; o["fill"] = o["entry"] + r * TK; o["t_in"] = ts[i]; o["best"] = 0.0
                    elif o["setup"] == "S5" and ((r == 1 and p <= o["gegen_entry"]) or (r == -1 and p >= o["gegen_entry"])):
                        r = -r; o.update(richt=r, entry=o["gegen_entry"], stp=o["gegen_stp"], ziel=o["gegen_entry"] + r * 1.5 * o["dist"]); o["aktiv"] = True; o["fill"] = o["entry"] + r * TK; o["t_in"] = ts[i]; o["best"] = 0.0
                    continue
                o["best"] = max(o["best"], (p - o["fill"]) * r)
                if o["best"] >= o["dist"] and (o["fill"] - o["stp"]) * r > 0: o["stp"] = o["fill"] if o["setup"] != "S5" else o["stp"]
                aus = None
                if (r == 1 and p <= o["stp"]) or (r == -1 and p >= o["stp"]): aus = (min(p, o["stp"]) if r == 1 else max(p, o["stp"])) - r * TK
                elif (r == 1 and p >= o["ziel"] + TK) or (r == -1 and p <= o["ziel"] - TK): aus = o["ziel"]
                elif ts[i] - o["t_in"] >= 15 * 60000 and o["best"] < 0.5 * o["dist"]: aus = p - r * TK
                elif mi[k] >= 389: aus = p - r * TK
                if aus is not None:
                    pkt = (aus - o["fill"]) * r - GEB; rr = pkt / (o["dist"] + KOST_R)
                    trades.append(dict(Tag=tg, Setup=o["setup"], Richtung=r, Pkt=pkt, R=rr, Minute=int(mi[k]))); offen = None; n_tr += 1; tag_r += rr
                    verl_folge = verl_folge + 1 if pkt <= 0 else 0
                    if verl_folge == 2: pause_bis = k + 15
                    if verl_folge >= 3 or tag_r <= -3 or n_tr >= 5: schluss = True
                    break
            if offen is not None and not offen["aktiv"] and k >= offen["gueltig"]: offen = None
            if offen is not None and offen["aktiv"] and mi[k] >= 389:
                o = offen; pkt = (C[k] - o["richt"] * TK - o["fill"]) * o["richt"] - GEB; trades.append(dict(Tag=tg, Setup=o["setup"], Richtung=o["richt"], Pkt=pkt, R=pkt / (o["dist"] + KOST_R), Minute=int(mi[k]))); offen = None
        # ---- Kontext nach Schluss der Kerze k
        if k == 59: zonen["IBH"] = ibh; zonen["IBL"] = ibl
        if zust == "U" and lv["VAL"] <= C[k] <= lv["VAH"]: zust = "B"
        for nm in ("VAH", "VAL", "IBH", "IBL"):
            if nm in zonen and k >= 1:
                z = zonen[nm]
                if (C[k] > z + ZONE and C[k - 1] > z + ZONE) or (C[k] < z - ZONE and C[k - 1] < z - ZONE):
                    if nm in ("VAH", "VAL") or k >= 60: zust = "T"
        vol_ok = not (mi[k] >= 60 and not np.isnan(med20) and (H[:k + 1].max() - L[:k + 1].min()) >= 1.3 * med20)
        darf = fenster(k) and not schluss and k >= pause_bis and offen is None
        # ---- S5 Volumenspitze (Kontext egal)
        if k >= 20 and V[k] >= 6 * V[k - 20:k].mean() and k - spitze_letzt > 1:
            spitze_letzt_alt = spitze_letzt; spitze_letzt = k
            if darf and k - spitze_letzt_alt > 1:
                e_l = H[k] + TK; e_s = L[k] - TK; dist = e_l - e_s
                offen = dict(setup="S5", richt=1, entry=e_l, stp=e_s - TK, ziel=e_l + 1.5 * dist, dist=dist, k_sig=k, gueltig=k + 15, zone="-", aktiv=False, gegen_entry=e_s, gegen_stp=e_l + TK)
                continue
        elif k >= 20 and V[k] >= 6 * V[k - 20:k].mean(): spitze_letzt = k
        for nm, z in list(zonen.items()):
            if versuche.get(nm, 0) >= 2: continue
            lo_z, hi_z = z - ZONE, z + ZONE; mid = z
            # ---- S1 Umkehr an der Zone (Balance)
            for stoss in (-1, 1):
                schl = (nm, stoss)
                beruehrt = (L[k] <= hi_z and H[k] >= lo_z)
                if beruehrt and schl not in test and ((stoss == -1 and O[k] > lo_z) or (stoss == 1 and O[k] < hi_z)):
                    test[schl] = dict(ext=L[k] if stoss == -1 else H[k], z=set())
                if schl in test:
                    t = test[schl]
                    t["ext"] = min(t["ext"], L[k]) if stoss == -1 else max(t["ext"], H[k])
                    if absorption(k, stoss) and beruehrt: t["z"].add("ABS")
                    if divergenz(k, stoss) and beruehrt: t["z"].add("DIV")
                    akzeptanz = k >= 1 and ((stoss == -1 and C[k] < lo_z and C[k - 1] < lo_z) or (stoss == 1 and C[k] > hi_z and C[k - 1] > hi_z))
                    if akzeptanz or initiative(k, z, stoss): del test[schl]; continue
                    signal = (stoss == -1 and mid <= C[k] <= hi_z) or (stoss == 1 and lo_z <= C[k] <= mid)
                    if signal: DIAG[f"S1 Signalkerze, Zeichen={len(t['z'])}"] += 1
                    if signal and len(t["z"]) >= MIN_Z: DIAG[f"S1 genug Zeichen, Zustand={zust}, vol_ok={vol_ok}, darf={darf}"] += 1
                    if signal and len(t["z"]) >= MIN_Z and zust == "B" and vol_ok and darf:
                        plane("S1", k, -stoss, t["ext"], nm); versuche[nm] = versuche.get(nm, 0) + 1; del test[schl]
                    elif not beruehrt and ((stoss == -1 and L[k] > hi_z) or (stoss == 1 and H[k] < lo_z)): del test[schl]
            # ---- S3 Fehlausbruch (Balance): Ausbruch ueber/unter Zone, Rueckkehr binnen 3 Kerzen ohne Akzeptanz, 2 Zeichen am Ausbruchsextrem
            for richt in (1, -1):
                schl = (nm, richt)
                if schl not in ausbruch and ((richt == 1 and H[k] > hi_z and O[k] <= hi_z) or (richt == -1 and L[k] < lo_z and O[k] >= lo_z)):
                    ausbruch[schl] = dict(k0=k, ext=H[k] if richt == 1 else L[k], z=set(), drin=False)
                if schl in ausbruch:
                    a_ = ausbruch[schl]; a_["ext"] = max(a_["ext"], H[k]) if richt == 1 else min(a_["ext"], L[k])
                    if absorption(k, richt): a_["z"].add("ABS")
                    if divergenz(k, richt): a_["z"].add("DIV")
                    jenseits2 = k >= 1 and ((richt == 1 and C[k] > hi_z and C[k - 1] > hi_z) or (richt == -1 and C[k] < lo_z and C[k - 1] < lo_z))
                    if jenseits2 or (initiative(k, z, richt) and not a_["drin"]): del ausbruch[schl]; continue
                    if lo_z <= C[k] <= hi_z and k - a_["k0"] <= 3: a_["drin"] = True
                    if a_["drin"] and ((richt == 1 and C[k] > hi_z) or (richt == -1 and C[k] < lo_z)): del ausbruch[schl]; continue
                    signal = a_["drin"] and ((richt == 1 and lo_z <= C[k] <= mid) or (richt == -1 and mid <= C[k] <= hi_z))
                    if signal: DIAG[f"S3 Signalkerze, Zeichen={len(a_['z'])}"] += 1
                    if signal and len(a_["z"]) >= MIN_Z: DIAG[f"S3 genug Zeichen, Zustand={zust}, vol_ok={vol_ok}, darf={darf}"] += 1
                    if signal and len(a_["z"]) >= MIN_Z and zust == "B" and vol_ok and darf:
                        plane("S3", k, -richt, a_["ext"], nm); versuche[nm] = versuche.get(nm, 0) + 1; del ausbruch[schl]
                    elif not a_["drin"] and k - a_["k0"] > 3: del ausbruch[schl]
            # ---- S2 Initiative-Ausbruch (Trend): Zone mehrfach beruehrt (Kompression), Bruch nicht der erste aus Balance (vereinfacht: nicht erster Schluss jenseits VA/IB)
            b2 = bruch_s2.setdefault(nm, dict(kontakte=0, war_drin=False, erste_bruch={1: True, -1: True}))
            drin = lo_z <= H[k] and L[k] <= hi_z
            if drin and not b2["war_drin"]: b2["kontakte"] += 1
            b2["war_drin"] = drin
            for richt in (1, -1):
                if initiative(k, z, richt) and tempo(k):
                    erste = nm in ("VAH", "VAL", "IBH", "IBL") and b2["erste_bruch"][richt]
                    b2["erste_bruch"][richt] = False
                    if zust == "T" and b2["kontakte"] >= 2 and not erste and darf:
                        plane("S2", k, richt, L[k] if richt == 1 else H[k], nm); versuche[nm] = versuche.get(nm, 0) + 1
            # ---- S4 Bruch und Retest (Trend)
            for richt in (1, -1):
                schl = (nm, richt)
                if k >= 1 and ((richt == 1 and C[k] > hi_z and C[k - 1] > hi_z) or (richt == -1 and C[k] < lo_z and C[k - 1] < lo_z)) and schl not in akz:
                    akz[schl] = dict(k_akz=k, retest=False, ext=None, z=set(), cvd_ext=None, px_ext=None)
                if schl in akz and k > akz[schl]["k_akz"]:
                    s = akz[schl]
                    if not s["retest"]:
                        if (richt == 1 and L[k] <= hi_z) or (richt == -1 and H[k] >= lo_z): s["retest"] = True; s["ext"] = L[k] if richt == 1 else H[k]; s["cvd_ext"] = CVD[k]; s["px_ext"] = s["ext"]
                        elif mi[k] - mi[s["k_akz"]] > 30: del akz[schl]; continue
                    if s["retest"]:
                        neu_ext = (richt == 1 and L[k] < s["ext"]) or (richt == -1 and H[k] > s["ext"])
                        if neu_ext:
                            if (richt == 1 and CVD[k] > s["cvd_ext"]) or (richt == -1 and CVD[k] < s["cvd_ext"]): s["z"].add("CVD")
                            s["ext"] = L[k] if richt == 1 else H[k]; s["cvd_ext"] = min(s["cvd_ext"], CVD[k]) if richt == 1 else max(s["cvd_ext"], CVD[k])
                        if absorption(k, -richt): s["z"].add("ABS")
                        falsch2 = k >= 1 and ((richt == 1 and C[k] < lo_z and C[k - 1] < lo_z) or (richt == -1 and C[k] > hi_z and C[k - 1] > hi_z))
                        if falsch2 or (richt == 1 and IS[k] >= 3) or (richt == -1 and IB[k] >= 3): del akz[schl]; continue
                        ablehnung = (richt == 1 and C[k] > mid) or (richt == -1 and C[k] < mid)
                        if ablehnung: DIAG[f"S4 Ablehnung, Zeichen={len(s['z'])}"] += 1
                        if ablehnung and len(s["z"]) >= MIN_Z: DIAG[f"S4 genug Zeichen, Zustand={zust}, darf={darf}"] += 1
                        if ablehnung and len(s["z"]) >= MIN_Z and zust == "T" and darf:
                            plane("S4", k, richt, s["ext"], nm); versuche[nm] = versuche.get(nm, 0) + 1; del akz[schl]
                        elif mi[k] - mi[s["k_akz"]] > 30: del akz[schl]
    return trades, (H.max() - L.min())
def lauf(perm_seed=None):
    tl = tage_liste(); alle = []; spannen = []; tage_ok = []
    rng = np.random.default_rng(perm_seed) if perm_seed is not None else None
    for i in range(1, len(tl)):
        tg, vt = tl[i], tl[i - 1]
        if tg in ROLL_NACH: continue
        r = tag_daten(tg, vt)
        if r is None: continue
        x, lv = r
        if rng is not None:
            px = x.price.to_numpy(float); ts = x.t.to_numpy(np.int64); dp = np.diff(px); mi = (ts[1:] - ts[0]) // 60000
            bl = np.split(dp, np.flatnonzero(np.diff(mi)) + 1); rng.shuffle(bl); px2 = np.concatenate([[px[0]], px[0] + np.cumsum(np.concatenate(bl))])
            tr, sp = simuliere(tg, x, lv, spannen[-20:], px2, ts)
        else: tr, sp = simuliere(tg, x, lv, spannen[-20:])
        spannen.append(lv["spanne_vortag"]); alle += tr; tage_ok.append(tg)
    return pd.DataFrame(alle), tage_ok
def pf(v): v = np.asarray(v); return v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else np.nan
if __name__ == "__main__":
    import multiprocessing as mp
    T, tage = lauf(); DIAG_ECHT = dict(DIAG); T.to_csv(f"nacht/r386_trades_z{MIN_Z}.csv", index=False); print("MIN_Z", MIN_Z, "| Tage", len(tage), tage[0], "..", tage[-1], "| Trades", len(T), flush=True)
    pd.set_option("display.width", 300); pd.set_option("display.max_columns", 30)
    rows = []
    for s in ("S1", "S2", "S3", "S4", "S5", "ALLE"):
        X = T if s == "ALLE" else T[T.Setup == s]
        if not len(X): rows.append(dict(Setup=s, Trades=0)); continue
        v = X.Pkt.to_numpy() * 2
        rows.append(dict(Setup=s, Trades=len(X), Trades_je_Tag=round(len(X) / len(tage), 2), Winrate=f"{(v > 0).mean():.0%}", PF=round(pf(v), 2), Schnitt_R=round(X.R.mean(), 2), Summe_R=round(X.R.sum(), 1), PnL_je_Tag_1MNQ=round(v.sum() / len(tage), 1)))
    print(pd.DataFrame(rows).to_string(index=False), flush=True)
    if len(T): print(); print(pd.DataFrame([kennzahlen(T.Pkt.to_numpy() * 2, T.Tag, tage, "Winkler S1-S5 gesamt, 1 MNQ")]).to_string(index=False))
    with mp.Pool(4) as pool: PERM = pool.map(lauf, range(1, 101))
    res = {}
    for s in ("S1", "S2", "S3", "S4", "S5", "ALLE"):
        real = (T if s == "ALLE" else T[T.Setup == s]).R.sum() if len(T) else 0
        pr = [((Q if s == "ALLE" else Q[Q.Setup == s]).R.sum() if len(Q) else 0) for Q, _ in PERM]
        res[s] = dict(echt_Summe_R=round(real, 1), Zufall_Median=round(np.median(pr), 1), Zufall_95=round(np.quantile(pr, 0.95), 1), p=round((np.sum(np.array(pr) >= real) + 1) / 101, 3),
                      Zufall_Trades_Median=int(np.median([len(Q if s == "ALLE" else Q[Q.Setup == s]) if len(Q) else 0 for Q, _ in PERM])))
    print("\nPermutationstest (Summe R echt vs. 100 Zufallspfade von heute, Levels echt):"); print(pd.DataFrame(res).T.to_string())
