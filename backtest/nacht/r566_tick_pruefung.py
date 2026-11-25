# r566: Kandidaten auf ECHTEN MNQ-TICKS ausfuehren (Databento trades, 2024-11-25 .. 2026-11-23) und mit dem 1-Min-Modell (ict_lib.sim) vergleichen.
#  K3 Malaysian SnR Tag: erste Beruehrung eines fresh Tages-Levels (09:30-15:00) -> Stop-Order in Durchbruch-Richtung am Level, Stop 0,15/0,3 ATR, Ziel 2R/3R
#  K1 Breaker-Retest 5m NY 09:30-12, Swing-Stop, Ziel 2R/3R (Limit, Fuellung erst 1 Tick durch)
# Tick-Ausfuehrung: Stop-Orders zum ersten Trade auf/ueber dem Ausloesekurs + 1 Tick Schlupf; Limit/Ziel erst bei Trade 1 Tick durch; Ausstieg spaetestens
# erster Trade ab 15:55 NY. Kommission 2,48 $ = 1,24 Pkt je Trade (Schlupf steckt in den Fuellkursen). Eine Position gleichzeitig, max. 3 Trades/Tag (wie sim).
# Signale auf den angepassten Minutenkursen; fuer Ticks in Rohkurse umgerechnet (Anpassung der Signalminute abziehen); Tage mit anderem Kontrakt in Ticks vs. Minuten -> ausgelassen.
import sys, os, glob, itertools; sys.path.insert(0, "nacht"); sys.path.insert(0, "/home/user/btc")
import numpy as np, pandas as pd, numba
from lesen import lies
exec(open("nacht/r563b_luxalgo_ict_v2.py").read().split('if __name__ == "__main__":')[0])
RAW = pd.read_parquet("daten/mnq_1m_db.parquet"); ADJ = (RAW.c_adj - RAW.c).to_numpy(); INST = RAW.inst.to_numpy(); TS = RAW.t.to_numpy(np.int64)   # gleiche Zeilen wie O/H/L/C
TICKDIR = "/home/user/btc/databento/MNQ_trades"
tage_da = {os.path.basename(f)[:10]: f for f in glob.glob(f"{TICKDIR}/*/*.parquet")}
print("Tick-Tage vorhanden:", len(tage_da), min(tage_da) if tage_da else "-", "..", max(tage_da) if tage_da else "-")
KOM = 1.24; SL = 0.25
_cache = {}
def ticks(datum):
    if datum not in _cache:
        if len(_cache) > 3: _cache.clear()
        d = lies(tage_da[datum]); _cache[datum] = (d.t.to_numpy(np.int64), d.price.to_numpy(np.float64), d.inst.to_numpy(np.int64))
    return _cache[datum]

@numba.njit
def tick_trade(t, p, i0, d, typ, e, sl, tp, t_ablauf, t_ende):
    """typ 0 Limit (Fuellung bei Trade <= e-0,25 long), 2 Stop-Order (Fuellung bei Trade >= e long, Fuellkurs = Tradekurs + 1 Tick).
       Rueckgabe (Ergebnis Pkt ohne Kommission, Fuellindex, Ausstiegsindex) oder (nan, -1, -1)."""
    n = len(t); j = -1; fe = 0.0
    for k in range(i0, n):
        if t[k] >= t_ablauf or t[k] >= t_ende: break
        if typ == 0:
            if (d == 1 and p[k] <= e - 0.25) or (d == -1 and p[k] >= e + 0.25): j = k; fe = e; break
        else:
            if (d == 1 and p[k] >= e) or (d == -1 and p[k] <= e): j = k; fe = p[k] + d * 0.25; break
    if j < 0: return np.nan, -1, -1
    R = abs(fe - sl)
    for k in range(j + 1, n):
        if t[k] >= t_ende: return (p[k] - fe) * d, j, k
        if (d == 1 and p[k] <= sl) or (d == -1 and p[k] >= sl): return (p[k] - d * 0.25 - fe) * d, j, k
        if tp != 0.0 and ((d == 1 and p[k] >= tp + 0.25) or (d == -1 and p[k] <= tp - 0.25)): return (tp - fe) * d, j, k
    return np.nan, j, -1

# ---- Handrechnungen fuer tick_trade (muessen stimmen, sonst Abbruch)
_t = np.arange(10, dtype=np.int64) * 10**9
_a = tick_trade(_t[:5], np.array([101, 99.8, 99.75, 105, 110.25]), 0, 1, 0, 100.0, 95.0, 110.0, 10**12, 10**12)
assert abs(_a[0] - 10.0) < 1e-9 and _a[1] == 2, _a                                  # Limit long: 99,8 fuellt nicht, 99,75 fuellt bei 100, Ziel 110 bei 110,25
_b = tick_trade(_t[:4], np.array([99.5, 100.0, 96.0, 94.9]), 0, 1, 2, 100.0, 95.0, 0.0, 10**12, 10**12)
assert abs(_b[0] - (94.65 - 100.25)) < 1e-9, _b                                     # Stop-Order long: Fuellung 100+0,25, Stop bei 94,9 -> 94,65
_c = tick_trade(_t[:4], np.array([100.5, 99.0, 98.0, 97.0]), 0, -1, 2, 99.0, 104.0, 89.0, 10**12, 3 * 10**9)
assert abs(_c[0] - (98.75 - 97.0)) < 1e-9 and _c[2] == 3, _c                         # Stop-Order short bei 99 -> 98,75; Zeitende bei Trade 3 (97) -> +1,75
_d = tick_trade(_t[:3], np.array([100.5, 100.25, 100.1]), 0, 1, 0, 100.0, 95.0, 110.0, 10**12, 10**12)
assert np.isnan(_d[0]) and _d[1] == -1, _d                                          # keine Fuellung ohne Trade 1 Tick durch
print("tick_trade-Handrechnungen: OK")

def tick_lauf(P, Dd, T, E, S, RR_, A, ziel_von_fill=True):
    """Setups wie fuer sim (Minutenindizes, angepasste Kurse). Liefert je Setup Tick-Ergebnis (Pkt nach Kommission) oder NaN."""
    out = np.full(len(P), np.nan); frei_ns = 0; tag_akt = None; tag_n = 0
    for s in range(len(P)):
        i = P[s]
        if i >= len(O): continue
        t0 = int(TS[i]) * 10**9
        if t0 < frei_ns: continue
        dat = pd.Timestamp(t0, unit="ns").strftime("%Y-%m-%d")
        if dat not in tage_da: continue
        ny_tag = TAG[i]
        if ny_tag != tag_akt: tag_akt = ny_tag; tag_n = 0
        if tag_n >= 3 or MI[i] >= 955: continue
        t, p, inst = ticks(dat)
        k0 = np.searchsorted(t, t0)
        if k0 >= len(t) or inst[min(k0, len(t) - 1)] != INST[i]: continue        # anderer Kontrakt in den Ticks -> auslassen
        off = ADJ[i - 1]; e = E[s] - off; sl = S[s] - off
        ny0 = pd.Timestamp(t0, unit="ns", tz="UTC").tz_convert("America/New_York")
        t_ende = int(pd.Timestamp(f"{ny0.date()} 15:55", tz="America/New_York").tz_convert("UTC").value)
        t_abl = int(TS[min(A[s], len(TS) - 1)]) * 10**9 if T[s] != 2 else t0 + 60 * 10**9
        d = int(Dd[s]); typ = int(T[s])
        if typ == 1: typ = 2; e = p[k0] - d * 0.25                                   # Markt = sofortige Stop-Fuellung zum naechsten Trade
        # Ziel ab tatsaechlichem Fuellkurs (wie sim): erst Fuellung bestimmen, dann R/Ziel
        res, j, kx = tick_trade(t, p, k0, d, typ, e, sl, 0.0, t_abl, t_ende)
        if j < 0: continue
        fe = e if typ == 0 else p[j] + d * 0.25; R = (fe - sl) * d
        if R < 4 or R > 150: continue
        tp = fe + d * RR_[s] * R if RR_[s] > 0 else 0.0
        res, j, kx = tick_trade(t, p, k0, d, typ, e, sl, tp, t_abl, t_ende)
        if np.isnan(res): continue
        out[s] = res - KOM; tag_n += 1; frei_ns = int(t[kx]) + 1
    return out

zeilen = []; vergleich = []
def vergleiche(name, su):
    P, Dd, T, E, S, RR_, A = su
    tick_ok = np.array([pd.Timestamp(int(TS[min(i, len(TS) - 1)]), unit="s").strftime("%Y-%m-%d") in tage_da for i in P])
    su_t = tuple(x[tick_ok] for x in su)
    m_out, m_fi, _ = I.sim(*su_t, O, H, L, C, MI, TAG, KOST)
    t_out = tick_lauf(*su_t)
    xm = m_out[:, 0]; xm = xm[~np.isnan(xm)]; xt = t_out[~np.isnan(t_out)]
    beide = ~np.isnan(m_out[:, 0]) & ~np.isnan(t_out)
    zeilen.append({"Kandidat": name, "N Minute": len(xm), "PF Minute": round(pf(xm), 2), "Pkt Minute": round(xm.mean(), 2),
                   "N Tick": len(xt), "PF Tick": round(pf(xt), 2), "Pkt Tick": round(xt.mean(), 2),
                   "gemeinsam": int(beide.sum()), "gleiches Vorzeichen %": round(100 * np.mean(np.sign(m_out[beide, 0]) == np.sign(t_out[beide])), 0) if beide.any() else np.nan,
                   "Korrelation": round(np.corrcoef(m_out[beide, 0], t_out[beide])[0, 1], 2) if beide.sum() > 5 else np.nan})
# K1
for rr in (2.0, 3.0): vergleiche(f"K1 Breaker 5m NY swing {rr:g}R", setups("F", 5, "NY 09:30-12", "swing", rr, None))
# K3: Durchbruch = Stop-Order (typ 2) in Gegenrichtung der Level-Rolle
o, h, l, c, i0h, endh, atr = I.htf_kerzen(D, 1440); ev_i, ev_lv, ev_ro, ev_art, ev_atr = I.msnr(o, h, l, c, endh, atr, H, L, C, 120)[:5]
mi = MI[ev_i]; k = np.flatnonzero((ev_art == 0) & (WT[ev_i] < 5) & np.isfinite(ev_atr) & (mi >= 570) & (mi < 900))
for sf, rr in itertools.product((0.15, 0.3), (2.0, 3.0)):
    d = -ev_ro[k].astype(np.int64); e = ev_lv[k]; R = np.clip(sf * ev_atr[k], 5, 140)
    # Minutenmodell: Stop-Order am Level ~ "gegen" des Limit-Abprallers; fuer den direkten Vergleich hier als Markt-Einstieg in der Beruehrungsminute nicht moeglich ->
    # Minute = sim(Limit-Abpraller) Spalte "gegen"; Tick = echte Stop-Order am Level
    su_lim = (ev_i[k].astype(np.int64), -d, np.zeros(len(k), np.int64), e, e + d * R, np.full(len(k), rr), ev_i[k].astype(np.int64) + 1)
    tick_ok = np.array([pd.Timestamp(int(TS[min(i, len(TS) - 1)]), unit="s").strftime("%Y-%m-%d") in tage_da for i in su_lim[0]])
    su_lim = tuple(x[tick_ok] for x in su_lim)
    m_out, m_fi, _ = I.sim(*su_lim, O, H, L, C, MI, TAG, KOST); xm_all = m_out[:, 1]
    # Tick: Stop-Order ab Beginn der Beruehrungsminute (gueltig 1 Minute: die Minute, in der die Beruehrung stattfand)
    su_stop = (su_lim[0], d[tick_ok], np.full(tick_ok.sum(), 2, np.int64), su_lim[3], su_lim[3] - d[tick_ok] * R[tick_ok], su_lim[5], su_lim[6])
    t_out = tick_lauf(*su_stop)
    xm = xm_all[~np.isnan(xm_all)]; xt = t_out[~np.isnan(t_out)]; beide = ~np.isnan(xm_all) & ~np.isnan(t_out)
    zeilen.append({"Kandidat": f"K3 MSNR-Tag Durchbruch {sf} ATR {rr:g}R", "N Minute": len(xm), "PF Minute": round(pf(xm), 2), "Pkt Minute": round(xm.mean(), 2),
                   "N Tick": len(xt), "PF Tick": round(pf(xt), 2), "Pkt Tick": round(xt.mean(), 2), "gemeinsam": int(beide.sum()),
                   "gleiches Vorzeichen %": round(100 * np.mean(np.sign(xm_all[beide]) == np.sign(t_out[beide])), 0) if beide.any() else np.nan,
                   "Korrelation": round(np.corrcoef(xm_all[beide], t_out[beide])[0, 1], 2) if beide.sum() > 5 else np.nan})
pd.set_option("display.width", 250); R_ = pd.DataFrame(zeilen); print(R_.to_string(index=False)); R_.to_csv("nacht/r566_tick_pruefung.csv", index=False)
