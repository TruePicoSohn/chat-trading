# Runde 383: Marktstruktur nach SMC-Logik (statt reinem Zickzack): Nutzer-Kritik "dein BOS ist falsch, unterscheide BOS und CHoCH".
# Regeln (Renko-Schluesse):
#  - Aufwaertstrend: Welle laeuft, solange neue Hochs ohne gueltigen Ruecksetzer -> KEIN BOS (gleiche Welle).
#    Gueltiger Ruecksetzer = Kurs faellt >= m Steine unter das Wellenhoch -> Wellenhoch wird Swing-Hoch.
#    BOS UP = Schluss ueber diesem Swing-Hoch nach gueltigem Ruecksetzer; das Ruecksetzer-Tief wird HL = GESCHUETZTES Tief.
#    CHoCH DOWN = Schluss unter dem geschuetzten HL (Tief, aus dem die letzte BOS-Welle startete). Abwaerts spiegelbildlich.
#  - Benennung: jedes Swing-Hoch gegen das vorige (HH / LH / EQH), jedes Swing-Tief gegen das vorige (HL / LL / EQL).
#  - Darstellung: gestrichelte Linie vom gebrochenen Swing bis zum Bruch-Stein = eindeutig, welches Niveau gebrochen wurde.
import sys; sys.argv = ["x"]
exec(open("nacht/r370.py").read().split("\nif __name__ == ")[0].split("BOX = (")[0])
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def struktur(C, box, m):
    ev = []; sw = []; n = len(C)
    k0 = 0; trend = 0
    for k in range(n):
        if C[k] >= C[0] + m * box: trend = 1; break
        if C[k] <= C[0] - m * box: trend = -1; break
    if trend == 0: return ev, sw
    ext = C[k]; iext = k; seg = C[:k + 1]
    prot = (seg.min(), int(seg.argmin())) if trend == 1 else (seg.max(), int(seg.argmax()))
    sw.append((prot[1], prot[0], "L" if trend == 1 else "H"))
    pull = False; pb = None; fixed = False
    for k in range(k + 1, n):
        c = C[k]
        if trend == 1:
            if c < prot[0]:
                ev.append((prot[1], k, prot[0], "CHoCH ↓"))
                if not fixed: sw.append((iext, ext, "H"))
                trend = -1; prot = (ext, iext); ext, iext = c, k; pull = False; pb = None; fixed = False; continue
            if c > ext:
                if pull:
                    ev.append((iext, k, ext, "BOS ↑")); sw.append((pb[1], pb[0], "L")); prot = pb
                ext, iext = c, k; pull = False; pb = None; fixed = False
            else:
                if pb is None or c < pb[0]: pb = (c, k)
                if ext - pb[0] >= m * box and not pull: pull = True; fixed = True; sw.append((iext, ext, "H"))
        else:
            if c > prot[0]:
                ev.append((prot[1], k, prot[0], "CHoCH ↑"))
                if not fixed: sw.append((iext, ext, "L"))
                trend = 1; prot = (ext, iext); ext, iext = c, k; pull = False; pb = None; fixed = False; continue
            if c < ext:
                if pull:
                    ev.append((iext, k, ext, "BOS ↓")); sw.append((pb[1], pb[0], "H")); prot = pb
                ext, iext = c, k; pull = False; pb = None; fixed = False
            else:
                if pb is None or c > pb[0]: pb = (c, k)
                if pb[0] - ext >= m * box and not pull: pull = True; fixed = True; sw.append((iext, ext, "L"))
    sw.sort(); lab = []; lh = ll = None
    for i, lev, t in sw:
        if t == "H": s = "H" if lh is None else ("HH" if lev > lh else ("EQH" if lev == lh else "LH")); lh = lev
        else: s = "L" if ll is None else ("HL" if lev > ll else ("EQL" if lev == ll else "LL")); ll = lev
        lab.append((i, lev, s))
    return ev, lab
def zeichne(ax, C, D, box, ev, lab, ts_I, titel):
    for k in range(len(C)):
        o = C[k] - D[k] * box; ax.add_patch(plt.Rectangle((k - 0.4, min(o, C[k])), 0.8, box, color="#26a69a" if D[k] == 1 else "#ef5350"))
    for i, lev, s in lab:
        oben = s in ("H", "HH", "LH", "EQH"); ax.annotate(s, (i, lev + (box * 1.4 if oben else -box * 1.9)), ha="center", fontsize=9, fontweight="bold", color="#f5c542" if oben else "#7fd3ff")
    for a, b, lev, t in ev:
        col = "#ff9f43" if t.startswith("CHoCH") else "#ffffff"; ax.plot([a, b], [lev, lev], ls="--", lw=1.2, color=col)
        ax.text((a + b) / 2, lev + (0.35 * box if "↑" in t else -0.9 * box), t, color=col, fontsize=8.5, ha="center", fontweight="bold")
    st = max(1, len(C) // 10); ax.set_xticks(range(0, len(C), st)); ax.set_xticklabels([t.strftime("%H:%M") for t in ts_I[::st]], color="#ccc", fontsize=8)
    ax.set_facecolor("#131722"); ax.tick_params(colors="#ccc", labelsize=8); ax.grid(color="#2a2e39", lw=0.5); ax.yaxis.tick_right()
    ax.set_xlim(-1, len(C)); ax.set_ylim(C.min() - 4 * box, C.max() + 4 * box); ax.set_title(titel, color="#eee", fontsize=10)
if __name__ == "__main__":
    BOXT, M, FEN = 40, 3, 90
    gesucht = {"A Trend-Fortsetzung (nur BOS)": None, "B Trendwechsel (BOS -> CHoCH -> BOS)": None, "C Seitwaerts (CHoCH hin und her)": None}
    for sn in ("London", "NY-Vormittag", "NY-Nachmittag"):
        for tg, px, ts, sz, sg, ts0, te, vor in tage(sn):
            box = BOXT * TK; I, D, WL, WH = steine(px, box, 2); C = np.round(px[I] / box) * box
            for s0 in range(0, max(1, len(C) - FEN), 30):
                Cw = C[s0:s0 + FEN]; Dw = D[s0:s0 + FEN]; ev, lab = struktur(Cw, box, M); typ = [t for *_, t in ev]
                bos = sum(t.startswith("BOS") for t in typ); ch = [i for i, t in enumerate(typ) if t.startswith("CHoCH")]
                if gesucht["A Trend-Fortsetzung (nur BOS)"] is None and bos >= 4 and not ch: gesucht["A Trend-Fortsetzung (nur BOS)"] = (sn, tg, s0, px, ts, I, D, C)
                if gesucht["B Trendwechsel (BOS -> CHoCH -> BOS)"] is None and len(ch) == 1 and ch[0] >= 2 and len(typ) - ch[0] - 1 >= 2: gesucht["B Trendwechsel (BOS -> CHoCH -> BOS)"] = (sn, tg, s0, px, ts, I, D, C)
                if gesucht["C Seitwaerts (CHoCH hin und her)"] is None and len(ch) >= 3 and bos <= 2: gesucht["C Seitwaerts (CHoCH hin und her)"] = (sn, tg, s0, px, ts, I, D, C)
            if all(v is not None for v in gesucht.values()): break
        if all(v is not None for v in gesucht.values()): break
    for name, (sn, tg, s0, px, ts, I, D, C) in gesucht.items():
        box = BOXT * TK; Cw = C[s0:s0 + FEN]; Dw = D[s0:s0 + FEN]; ev, lab = struktur(Cw, box, M)
        z = pd.to_datetime(ts[I[s0:s0 + FEN]], unit="ms", utc=True).tz_convert("America/New_York")
        fig, ax = plt.subplots(figsize=(16, 6.5), facecolor="#131722")
        zeichne(ax, Cw, Dw, box, ev, lab, z, f"Szenario {name} – MNQ {sn} {tg}, Renko {BOXT} ({box:g} Pkt), gueltiger Ruecksetzer >= {M} Steine | weiss BOS, orange CHoCH, Linie = gebrochenes Niveau")
        f = f"nacht/bilder/r383_{name[0]}.png"; plt.tight_layout(); plt.savefig(f, dpi=105, facecolor="#131722"); plt.close()
        print(f, "|", " ; ".join(f"{z[b].strftime('%H:%M')} {t} @ {lev:g}" for a, b, lev, t in ev))
