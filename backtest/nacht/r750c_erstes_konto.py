# r750c: Zeit bis Phase 1 / Freigabe / erste Auszahlung fuer das ERSTE FTMO-Konto (Neustarts nach Kontoverlust eingerechnet), Plan-Bots (r750), 10 % Puffer.
import sys, io, contextlib, pickle, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m = {"__name__": "modul"}; src = open("nacht/r750_skalierung_cfd.py").read()
exec(src[:src.index('if __name__ == "__main__":')], m)
g = {"__name__": "modul"}; s2 = open("nacht/r748b_ftmo_krypto_klein.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s2[:s2.index('VAR = {"A ')], g)
tg = g["var"](1250, 625, 0); KAL = g["KAL"]; j24 = (pd.Timestamp("2024-01-01") - pd.Timestamp("2000-01-01")).days; tg24 = [d for d, t in zip(tg, KAL) if t >= j24]
out = {}
for bn, T in (("Langzeit 2021-2026", tg), ("letzte Jahre 2024-2026", tg24)):
    rng = np.random.default_rng(7503); R = {"p1": [], "p3": [], "a1": []}
    for _ in range(2000):
        p = m["pfad"](T, 504, rng); kal = np.arange(504) * 7.0 / 5.0; k = m["Konto"]("FTMO"); t = {}
        for n, d in enumerate(p):
            ph0 = k.ph; a, e, pl = k.schritt(d, kal[n])
            if ph0 == 1 and k.ph == 2: t.setdefault("p1", kal[n])
            if ph0 == 2 and k.ph == 3: t.setdefault("p3", kal[n])
            if a > 0: t.setdefault("a1", kal[n]); break
        for x in R: R[x].append(t.get(x, np.nan))
    out[bn] = {x: (np.nanmedian(v) / 30.44, np.nanquantile(v, .75) / 30.44, 100 * np.mean(np.isnan(v))) for x, v in R.items()}
    print(bn, {x: tuple(round(y, 1) for y in v) for x, v in out[bn].items()})
pickle.dump(out, open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r750c.pkl", "wb"))
