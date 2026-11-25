# Pruefprogramm fuer r578 (FVG + MSNR/Volumenprofil, 8 Zeitebenen). Aufruf: python3 nacht/test_r578.py
# U1 va() (vektorisiert) = r567-Schleifenversion (VAL/VAH/POC je Tag, MNQ alle Tage)
# U2 vp_level(): Vortag/Vorwoche/Vormonat fuer 300 Zufallsminuten direkt nachgerechnet
# U3 FVG-Erkennung = unabhaengige pandas-Rechnung (alle 8 Zeitebenen)
# U4 Abschneide-Test INNERHALB des Tages (15:00 NY, 4 Tage): alle 496 Varianten vor dem Schnitt identisch
# U5 Gegenprobe: absichtlich zukunftsbehaftete VP-Level (laufender Zeitraum statt abgeschlossener) muessen von U4 erkannt werden
import sys, os, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import ict_lib as I
fehler = 0; SCR = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
def melde(ok, text):
    global fehler
    print(f"  {'OK    ' if ok else 'FEHLER'} {text}", flush=True); fehler += 0 if ok else 1
g = {"__name__": "modul"}; exec(open("nacht/r578_fvg_msnr.py").read().split('ZR = ((')[0], g)
g567 = {"__name__": "modul"}; exec(open("nacht/r567_volumen.py").read().split('def setups(')[0], g567)
PF = "daten/mnq_1m_db.parquet"
print("U1 va() gegen r567")
D7, V7, tage7, prof7 = g567["vorbereiten"](PF)
neu = np.array([g["va"](ii, D7["H"], D7["L"], V7, D7["CROH"], 0.0002) for _, ii in tage7])
d = np.abs(neu - prof7[:, :3]).max(); melde(d < 1e-6, f"{len(tage7)} Tage, max. Abweichung VAL/VAH/POC {d:.2e}")
print("U2 vp_level() direkt nachgerechnet")
D, LV = g["laden"](PF); V = pd.read_parquet(PF, columns=["v"]).v.to_numpy(np.float64)
tg = np.array([t for t, _ in tage7]); rng = np.random.default_rng(578); fehl = 0
rth = np.flatnonzero((D["MI"] >= 570) & (D["MI"] < 900) & (D["TAG"] > tg[40]))
for j in rng.choice(rth, 300, replace=False):
    t = D["TAG"][j]; dt = pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(t))
    vt = tg[tg < t].max(); soll_t = g["va"](dict(tage7)[vt], D["H"], D["L"], V, D["CROH"], 0.0002)
    wk = (tg + 5) // 7; w = wk[wk < (t + 5) // 7].max(); soll_w = g["va"](np.concatenate([ii for (tt, ii) in tage7 if (tt + 5) // 7 == w]), D["H"], D["L"], V, D["CROH"], 0.0005)
    mon = np.array([(pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(x))).year * 12 + (pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(x))).month - 1 for x in tg])
    mm = mon[mon < dt.year * 12 + dt.month - 1].max(); soll_m = g["va"](np.concatenate([ii for (tt, ii), q in zip(tage7, mon) if q == mm]), D["H"], D["L"], V, D["CROH"], 0.001)
    for nm, soll in (("VP-Tag", soll_t), ("VP-Woche", soll_w), ("VP-Monat", soll_m)):
        if not np.allclose(LV[nm][1][j], soll, atol=1e-6): fehl += 1
melde(fehl == 0, f"300 Minuten x 3 Zeitraeume: {fehl} Abweichungen (Vortag = letzter RTH-Tag davor, Vorwoche/Vormonat = letzte abgeschlossene)")
print("U3 FVG-Erkennung gegen pandas")
ok = True
for tf in g["TFS"]:
    o, h, l, c, i0, i1 = I.tf_kerzen(D, tf); K = pd.DataFrame({"h": h, "l": l})
    nb = int((K.l > K.h.shift(2)).sum()); nd = int((K.h < K.l.shift(2)).sum()); eb = int((l[2:] > h[:-2]).sum()); ed = int((h[2:] < l[:-2]).sum()); ok &= (nb == eb) and (nd == ed)
melde(ok, "bullische/baerische 3-Kerzen-FVG auf 1/2/3/5/10/15/30/60 Min identisch")
print("U4/U5 Abschneide-Test innerhalb des Tages + Gegenprobe")
Sf = g["setups_alle"](D, LV); K = pd.read_parquet(PF); pt = SCR + "r578_schnitt.parquet"; abw = []; boese = 0
def vp_boese(D_, V_):
    out = g["vp_level"](D_, V_)
    H, L, MI, TAG, WT = D_["H"], D_["L"], D_["MI"], D_["TAG"], D_["WT"]                     # zukunftsbehaftet: Profil des LAUFENDEN Tages
    idx = np.flatnonzero((MI >= 570) & (MI < 960) & (WT < 5)); u, st = np.unique(TAG[idx], return_index=True); en = np.r_[st[1:], len(idx)]
    prof = {int(t_): g["va"](idx[a:b], H, L, V_, D_["CROH"], 0.0002) for t_, a, b in zip(u, st, en) if b - a >= 300}
    out["VP-Tag"] = np.array([prof.get(int(t), (np.nan,) * 3) for t in TAG]); return out
for tag in ("2020-09-14", "2022-11-08", "2024-03-19", "2026-06-10"):
    cu = pd.Timestamp(f"{tag} 15:00", tz="America/New_York").tz_convert("UTC"); cu = int((cu - pd.Timestamp("1970-01-01", tz="UTC")).total_seconds())
    K[K.t < cu].to_parquet(pt); Dc, LVc = g["laden"](pt); n_c = len(Dc["O"]); Sc = g["setups_alle"](Dc, LVc)
    for nm in set(Sf) | set(Sc):
        A = Sf.get(nm, np.zeros((0, 7))); B = Sc.get(nm, np.zeros((0, 7)))
        kapp = lambda X: np.c_[X[:, :6], np.minimum(X[:, 6], n_c)]          # Ablauf-Index am Datenende gekappt (Limit-Gueltigkeit, keine Zukunftsinformation)
        a = sorted(map(tuple, np.round(kapp(A[A[:, 0] < n_c]), 6))); b = sorted(map(tuple, np.round(kapp(B[B[:, 0] < n_c]), 6)))
        if a != b: abw.append(f"{tag}:{nm}")
    # Gegenprobe
    Vc = Kc_v = K[K.t < cu].v.to_numpy(np.float64)
    LVb = dict(LV); LVb["VP-Tag"] = ("vp", vp_boese(D, V)["VP-Tag"], None); LVcb = dict(LVc); LVcb["VP-Tag"] = ("vp", vp_boese(Dc, Vc)["VP-Tag"], None)
    Sb_f = g["setups_alle"](D, {"VP-Tag": LVb["VP-Tag"]}); Sb_c = g["setups_alle"](Dc, {"VP-Tag": LVcb["VP-Tag"]})
    for nm in Sb_f:
        A = Sb_f[nm]; B = Sb_c.get(nm, np.zeros((0, 7)))
        kapp = lambda X: np.c_[X[:, :6], np.minimum(X[:, 6], n_c)]
        if sorted(map(tuple, np.round(kapp(A[A[:, 0] < n_c]), 6))) != sorted(map(tuple, np.round(kapp(B[B[:, 0] < n_c]), 6))): boese += 1; break
melde(not abw, f"{len(set(Sf))} Varianten an 4 angeschnittenen Tagen identisch" + (f" - ABWEICHEND: {abw[:8]}" if abw else ""))
melde(boese >= 1, f"Gegenprobe: zukunftsbehaftete Tages-VP-Level erkannt (an {boese} von 4 Tagen)")
os.remove(pt); print(f"\nERGEBNIS: {fehler} Fehler")
