# Runde 119: MNQ ORB 09:15 CE-Retest nach den genauen Nutzer-Regeln:
#  Range 09:15-09:30 NY. Erster Bruch = erste 1m-Kerze, die ueber dem Hoch / unter dem Tief SCHLIESST. CE (50 %) muss danach
#  beruehrt (Docht) oder gebrochen werden. Dann Buy-Stop (Sell-Stop) am CE +1 Tick in Richtung des ersten Bruchs = Rueckeroberung.
#  KEIN Abbruch, wenn der Kurs vorher das andere Range-Ende holt. Stop 1 Tick hinter dem anderen Range-Ende, Ziel k x Risiko.
#  Fuellung realistisch: oeffnet die Kerze schon hinter der Order, dann zum Eroeffnungskurs. Schlupf 1 Tick, 1,24 $ je Seite.
#  Einstieg bis 'bis' (NY-Minuten), flat 16:10. Max. 1 Trade je Tag.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, bib, markt, scalp
def tage(m, k=4.0, bis=720, stopfirst=True, gleiche=False, rs=555, btf=1):
    d, S, ctx = bib.signale(m); tick, pv = markt.SPEC[m]; minst = 3 * (2 * tick * pv + 1.24) / pv
    t = d.t.to_numpy(); o = d.o.to_numpy(); h = d.h.to_numpy(); l = d.l.to_numpy(); c = d.c.to_numpy(); nm = d.nymin.to_numpy(); tag = d.tag.to_numpy()
    g = np.flatnonzero(np.r_[True, tag[1:] != tag[:-1], True]); rows = []
    for a0, a1 in zip(g[:-1], g[1:]):
        n_ = nm[a0:a1]; rg = (n_ >= rs) & (n_ < rs + 15)
        if rg.sum() < 14: continue
        H = h[a0:a1][rg].max(); L = l[a0:a1][rg].min(); CE = (H + L) / 2; nach = np.flatnonzero((n_ >= rs + 15) & (n_ < 1020))
        if not len(nach): continue
        datum = pd.Timestamp(t[a0 + nach[0]], unit="s", tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %a")
        r = dict(datum=datum, H=H, L=L, CE=CE, bruch="-", bruch_zeit="", ce_zeit="", ein_zeit="", ein=np.nan, sl=np.nan, tp=np.nan, ergebnis="kein Bruch", R=np.nan)
        ph = 0; dr = 0; zt = lambda i: f"{nm[i] // 60:02d}:{nm[i] % 60:02d}"
        for i in a0 + nach:
            if nm[i] >= 970 or (ph < 3 and nm[i] >= bis):
                r["ergebnis"] = {0: "kein Bruch", 1: "CE nicht erreicht", 2: "CE nicht zurueckerobert"}[ph] + f" bis {bis // 60:02d}:{bis % 60:02d}"; break
            if ph == 0:
                if nm[i] % btf == btf - 1 and (c[i] > H or c[i] < L):
                    dr = 1 if c[i] > H else -1; ph = 1; r.update(bruch="hoch" if dr == 1 else "runter", bruch_zeit=zt(i))
                continue
            if ph == 1:
                if (dr == 1 and l[i] <= CE) or (dr == -1 and h[i] >= CE):
                    ph = 2; r["ce_zeit"] = zt(i)
                    # gleiche Kerze: oeffnet ueber dem CE, Docht durch das CE, SCHLUSS wieder ueber CE+1 Tick -> Rueckeroberung in dieser Kerze
                    if not (gleiche and ((dr == 1 and o[i] > CE and c[i] > CE + tick) or (dr == -1 and o[i] < CE and c[i] < CE - tick))): continue
                else: continue
            if ph == 2:  # Order liegt ab der Kerze nach der CE-Beruehrung
                lvl = CE + dr * tick
                if (dr == 1 and h[i] >= lvl) or (dr == -1 and l[i] <= lvl):
                    sl = L - tick if dr == 1 else H + tick
                    fill = (lvl if (gleiche and r['ce_zeit'] == zt(i)) else (max(lvl, o[i]) if dr == 1 else min(lvl, o[i]))) + dr * tick; risk = abs(fill - sl)
                    if risk < minst: r["ergebnis"] = "Stop zu klein"; break
                    tp = fill + dr * k * risk; r.update(ein_zeit=zt(i), ein=fill, sl=sl, tp=tp); res = None; j = i
                    # Einstiegskerze: lag das Tief/Hoch dieser Kerze schon hinter dem Stop, ist unklar, ob vor oder nach dem Einstieg -> konservativ Stop
                    if stopfirst and ((dr == 1 and l[i] <= sl) or (dr == -1 and h[i] >= sl)): res = ("SL", sl - dr * tick)
                    j = i + 1
                    while res is None and j < a1:
                        if nm[j] >= 970: res = ("16:10", c[j - 1]); break
                        if (dr == 1 and l[j] <= sl) or (dr == -1 and h[j] >= sl): res = ("SL", sl - dr * tick); break
                        if (dr == 1 and h[j] >= tp) or (dr == -1 and l[j] <= tp): res = ("TP", tp); break
                        j += 1
                    if res is None: res = ("Schluss", c[a1 - 1])
                    r["ergebnis"] = res[0] + " " + zt(min(j, a1 - 1)); r["R"] = ((res[1] - fill) * dr * pv - 2 * 1.24) / (risk * pv); ph = 3; break
        rows.append(r)
    e = pd.DataFrame(rows); e["jahr"] = e.datum.str[:4]; return e
if __name__ == "__main__" and len(sys.argv) > 1:
    for m in ("MNQ", "MNQD"):
        for k in (4, 3, 2):
            e = tage(m, k, 720, gleiche=True); R = e.R.dropna().to_numpy()
            print(f"== {m} gleiche Kerze, bis 12:00, 1:{k}: Trades {len(R)} ({len(R) / len(e):.0%} der Tage) Treffer {np.mean(R > 0):.0%} PF {scalp.pf(R):.2f} | Jahre: " + " | ".join(f"{y}: {scalp.pf(gg.R.dropna().to_numpy()):.2f}" for y, gg in e.groupby("jahr")), flush=True)
            if m == "MNQ" and k == 4: e.to_csv("nacht/r119_mnq_tage_gleich.csv", index=False)
elif __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
    for m in ("MNQ", "MNQD"):
        for bis in (720, 900):
            for k in (4, 3, 2):
                e = tage(m, k, bis); R = e.R.dropna().to_numpy()
                print(f"\n== {m} Einstieg bis {bis // 60}:00 Ziel 1:{k}: Tage {len(e)} Trades {len(R)} ({len(R) / len(e):.0%} der Tage) Treffer {np.mean(R > 0):.0%} PF {scalp.pf(R):.2f} ØR {R.mean():+.2f}")
                print("   Jahre: " + " | ".join(f"{y}: {gg.R.notna().sum()} Tr {np.mean(gg.R.dropna() > 0):.0%} PF {scalp.pf(gg.R.dropna().to_numpy()):.2f}" for y, gg in e.groupby("jahr")))
                if m == "MNQ" and bis == 720 and k == 4:
                    print(e.ergebnis.str.replace(r" \d\d:\d\d$", "", regex=True).value_counts().to_string())
                    print(e.tail(40)[["datum", "H", "L", "CE", "bruch", "bruch_zeit", "ce_zeit", "ein_zeit", "ein", "sl", "tp", "ergebnis", "R"]].to_string(index=False, float_format=lambda v: f"{v:.2f}"))
                    e.to_csv("nacht/r119_mnq_tage.csv", index=False)
