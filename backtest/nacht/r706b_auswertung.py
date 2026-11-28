# r706b: Auswertung r706 (= r705 alle Zonen + Absorption 1:1, plus Volumenfilter). Vorab: nacht/r705_vorab.json, nacht/r706_vorab.json.
import sys, pickle, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
sys.argv = [sys.argv[0]]
_m = {"__name__": "modul"}
src = open("nacht/r706_zonen_volumen.py").read().split('\nif __name__ == "__main__":')[0]
exec(src, _m)
SETUPS, NUTZER, VHAUPT, TYPEN, J1_ENDE = _m["SETUPS"], _m["NUTZER"], _m["VHAUPT"], _m["TYPEN"], _m["J1_ENDE"]
KOST = 0.62
out = pickle.load(open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r706_roh.pkl", "rb"))
tage = sorted(t for t, _ in out); n1 = sum(1 for t in tage if t <= J1_ENDE); n2 = len(tage) - n1
sam = {}
for tag, res in out:
    j = 1 if tag <= J1_ENDE else 2
    for key, arr in res.items(): sam.setdefault((key, j), []).append(arr)


def name(S_):
    if S_["art"] == "Zone ohne Abs": return "Zone ohne Absorption"
    v = S_.get("vol"); vt = " + ".join({"rv": "RVOL>=", "dv": "Docht>=", "bts": "BT>="}[a] + (f"{b:g}" if a != "dv" else f"{int(b * 100)}%") for a, b in v) if v else "ohne Vol"
    return f"{S_['art']} tol{S_['tol']} {S_['bed']} ext{S_['ext']} | {vt}"


def kennz(A, ntage):
    if A is None or len(A) == 0: return dict(n=0, Treffer=np.nan, PF=np.nan, R=np.nan, Stop=np.nan, USD_Tag=0.0)
    net = A[:, 2] - KOST; R = A[:, 3]; pos, neg = net[net > 0].sum(), -net[net < 0].sum()
    return dict(n=len(net), Treffer=round(100 * np.mean(net > 0), 1), PF=round(pos / neg, 2) if neg > 0 else np.inf, R=round(float(np.mean(net / R)), 3),
                Stop=round(float(np.median(R)), 2), USD_Tag=round(net.sum() * 2 / ntage, 1))


def arr(si, rr, j):
    a = sam.get(((si, rr), j), []); return np.vstack(a) if a else None


def zufall(si, j, rr=1, n=200):
    A = arr(si, rr, j); A = A[~np.isnan(A[:, 4])]; a, b, R = A[:, 2] - KOST, A[:, 4] - KOST, A[:, 3]
    rng = np.random.default_rng(706 + si + 10 * j); z = [float(np.mean(np.where(rng.random(len(a)) < 0.5, a, b) / R)) for _ in range(n)]
    return float(np.mean(a / R)), float(np.quantile(z, 0.95)), float(np.mean(b / R))


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
    print(f"Sitzungen: Jahr 1 {n1}, Jahr 2 {n2}; Kosten 0,62 Pkt + 1 Tick Schlupf; Betrag je Tag bei 1 MNQ")
    rows = []
    for si, S_ in enumerate(SETUPS):
        for rr in (1, 2, 3):
            if ((si, rr), 1) not in sam and ((si, rr), 2) not in sam: continue
            r = dict(si=si, Setup=name(S_), Ziel=f"{rr}R")
            for j, nt in ((1, n1), (2, n2)):
                for k_, v_ in kennz(arr(si, rr, j), nt).items(): r[f"{k_}_J{j}"] = v_
            rows.append(r)
    Z = pd.DataFrame(rows); Z.to_csv("nacht/r706_varianten.csv", index=False)
    sp = ["si", "Setup", "Ziel", "n_J1", "Treffer_J1", "PF_J1", "R_J1", "n_J2", "Treffer_J2", "PF_J2", "R_J2", "Stop_J2", "USD_Tag_J2"]
    print("\n=== 1:1 (Nutzer-Ziel) - alle Setups ===")
    print(Z[Z.Ziel == "1R"][sp].to_string(index=False))
    print("\n=== Nutzer-Regel und V-HAUPT mit 2R/3R ===")
    print(Z[Z.si.isin([NUTZER, VHAUPT])][sp].to_string(index=False))
    print("\n=== Zufallsrichtung (200 Laeufe), 1R ===")
    zz = {}
    for si in (NUTZER, VHAUPT):
        for j in (1, 2):
            echt, q95, gegen = zufall(si, j); zz[(si, j)] = (echt, q95)
            print(f"  {name(SETUPS[si])}  Jahr {j}: R echt {echt:+.3f} | 95-%-Quantil Zufall {q95:+.3f} | Gegenrichtung {gegen:+.3f} -> {'ueber' if echt > q95 else 'NICHT ueber'} Zufall")
    g = lambda si, j, k: Z[(Z.si == si) & (Z.Ziel == "1R")].iloc[0][f"{k}_J{j}"]
    ohne = SETUPS.index(dict(art="Abs ohne Zone", tol=4, bed="Haupt", ext=0)); ohne_v = len(SETUPS) - 1
    ok705 = all(g(NUTZER, j, "PF") > 1.2 and g(NUTZER, j, "R") > 0 and zz[(NUTZER, j)][0] > zz[(NUTZER, j)][1] and g(NUTZER, j, "R") > g(ohne, j, "R") for j in (1, 2))
    ok706 = all(g(VHAUPT, j, "PF") > 1.2 and g(VHAUPT, j, "R") > 0 and zz[(VHAUPT, j)][0] > zz[(VHAUPT, j)][1] and g(VHAUPT, j, "R") > g(NUTZER, j, "R") and g(VHAUPT, j, "R") > g(ohne_v, j, "R") for j in (1, 2))
    print(f"\nErfolg r705 (Nutzer-Regel ohne Volumen): {'JA' if ok705 else 'NEIN'}")
    print(f"Erfolg r706 (V-HAUPT, RVOL >= 2): {'JA' if ok706 else 'NEIN'}")
    print("\n=== Aufschluesselung nach Zonentyp (Nutzer-Regel bzw. V-HAUPT, 1R, beide Jahre; ein Trade zaehlt bei jedem beruehrten Typ) - nur beschreibend ===")
    for si in (NUTZER, VHAUPT):
        A = np.vstack([x for x in (arr(si, 1, 1), arr(si, 1, 2)) if x is not None]); net = A[:, 2] - KOST; R = A[:, 3]; bm = A[:, 5].astype(np.int64); zr = []
        for i, ty in enumerate(TYPEN):
            m = (bm >> i) & 1 == 1
            if m.sum() == 0: continue
            pos, neg = net[m][net[m] > 0].sum(), -net[m][net[m] < 0].sum()
            zr.append(dict(Zone=ty, n=int(m.sum()), Treffer=round(100 * np.mean(net[m] > 0), 1), PF=round(pos / neg, 2) if neg > 0 else np.inf, R=round(float(np.mean(net[m] / R[m])), 3)))
        nz = np.array([bin(x).count("1") for x in bm])
        print(f"\n{name(SETUPS[si])}: Trades {len(A)}, Zonen je Trade Median {np.median(nz):.0f}")
        print(pd.DataFrame(zr).sort_values("n", ascending=False).to_string(index=False))
        for lo, hi in ((1, 1), (2, 3), (4, 99)):
            m = (nz >= lo) & (nz <= hi)
            if m.sum(): print(f"  {lo}-{hi} Zonen gleichzeitig: n {m.sum()}, Treffer {100 * np.mean(net[m] > 0):.1f} %, R {np.mean(net[m] / R[m]):+.3f}")
