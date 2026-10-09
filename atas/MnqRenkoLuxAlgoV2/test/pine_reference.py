"""Unabhaengige Nachbildung der LuxAlgo-SMC-Strukturlogik mit Pine-Seriensemantik.

Bewusst anders aufgebaut als der C#-Port: erst ganze Serien (leg, Pivot-Level je Bar),
dann die Bruchlogik mit ta.crossover(close, level) = close > level and close[1] <= level[1].
na wird als None gefuehrt; jeder Vergleich mit None ist falsch.

Aufruf: python3 pine_reference.py bricks.csv [internal=5] [swing=50]
Ausgabe (stdout, CSV): bar,internal,bullish,kind,level,pivot
"""
import csv
import sys
from decimal import Decimal


def lade(pfad):
    o, h, l, c = [], [], [], []
    with open(pfad) as f:
        for r in csv.DictReader(f):
            o.append(Decimal(r["o"]))
            h.append(Decimal(r["h"]))
            l.append(Decimal(r["l"]))
            c.append(Decimal(r["c"]))
    return o, h, l, c


def leg_serie(h, l, size):
    """leg(size): var leg = 0; high[size] > ta.highest(size) -> 0, sonst low[size] < ta.lowest(size) -> 1."""
    n = len(h)
    out = [0] * n
    leg = 0
    for i in range(n):
        if i >= size:  # high[size] und ta.highest(size) existieren
            highest = max(h[i - size + 1:i + 1])
            lowest = min(l[i - size + 1:i + 1])
            if h[i - size] > highest:
                leg = 0
            elif l[i - size] < lowest:
                leg = 1
        out[i] = leg
    return out


def pivot_serien(h, l, size):
    """getCurrentStructure: Level-Serien (nach Update auf der jeweiligen Bar) + Reset-Marken."""
    legs = leg_serie(h, l, size)
    n = len(h)
    hi, lo = [None] * n, [None] * n
    hi_bar, lo_bar = [None] * n, [None] * n
    hi_neu, lo_neu = [False] * n, [False] * n
    cur_hi = cur_lo = None
    cur_hi_bar = cur_lo_bar = None
    for i in range(n):
        change = None if i == 0 else legs[i] - legs[i - 1]
        if change == 1:      # startOfBullishLeg -> Pivot-Tief
            cur_lo, cur_lo_bar = l[i - size], i - size
            lo_neu[i] = True
        elif change == -1:   # startOfBearishLeg -> Pivot-Hoch
            cur_hi, cur_hi_bar = h[i - size], i - size
            hi_neu[i] = True
        hi[i], lo[i], hi_bar[i], lo_bar[i] = cur_hi, cur_lo, cur_hi_bar, cur_lo_bar
    return hi, lo, hi_bar, lo_bar, hi_neu, lo_neu


def gt(a, b):
    return a is not None and b is not None and a > b


def ge(a, b):
    return a is not None and b is not None and a >= b


def lt(a, b):
    return a is not None and b is not None and a < b


def le(a, b):
    return a is not None and b is not None and a <= b


def ne(a, b):
    return a is not None and b is not None and a != b


def ereignisse(o, h, l, c, internal=5, swing=50, confluence=False):
    n = len(c)
    S = pivot_serien(h, l, swing)
    I = pivot_serien(h, l, internal)
    out = []
    zustand = {
        True: {"hi_crossed": False, "lo_crossed": False, "bias": 0},
        False: {"hi_crossed": False, "lo_crossed": False, "bias": 0},
    }
    for i in range(n):
        # getCurrentStructure setzt crossed zurueck, wenn ein neuer Pivot entsteht
        for intern, P in ((False, S), (True, I)):
            if P[4][i]:
                zustand[intern]["hi_crossed"] = False
            if P[5][i]:
                zustand[intern]["lo_crossed"] = False

        bullish_bar = bearish_bar = True
        if confluence:
            oben = h[i] - max(c[i], o[i])
            unten = min(c[i], o[i] - l[i])
            bullish_bar, bearish_bar = oben > unten, oben < unten

        for intern, P in ((True, I), (False, S)):   # displayStructure(true), dann displayStructure()
            z = zustand[intern]
            hi, lo, hi_bar, lo_bar = P[0], P[1], P[2], P[3]
            prev = i - 1
            crossover = gt(c[i], hi[i]) and prev >= 0 and le(c[prev], hi[prev])
            extra = (ne(I[0][i], S[0][i]) and bullish_bar) if intern else True
            if crossover and not z["hi_crossed"] and extra:
                art = "Choch" if z["bias"] == -1 else "Bos"
                out.append((i, int(intern), 1, art, hi[i], hi_bar[i]))
                z["hi_crossed"] = True
                z["bias"] = 1

            crossunder = lt(c[i], lo[i]) and prev >= 0 and ge(c[prev], lo[prev])
            extra = (ne(I[1][i], S[1][i]) and bearish_bar) if intern else True
            if crossunder and not z["lo_crossed"] and extra:
                art = "Choch" if z["bias"] == 1 else "Bos"
                out.append((i, int(intern), 0, art, lo[i], lo_bar[i]))
                z["lo_crossed"] = True
                z["bias"] = -1
    return out


if __name__ == "__main__":
    pfad = sys.argv[1]
    internal = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    swing = int(sys.argv[3]) if len(sys.argv) > 3 else 50
    o, h, l, c = lade(pfad)
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(["bar", "internal", "bullish", "kind", "level", "pivot"])
    for e in ereignisse(o, h, l, c, internal, swing):
        w.writerow(e)
