# Kerzenformationen nach "Die ultimative Candlestick Patterns PDF" (Trading.de), mechanisch. Umkehrmuster nur nach einer Bewegung in die Gegenrichtung
# (Schluss vor dem Muster unter/ueber dem Schluss 5 Kerzen davor). muster(o,h,l,c,tick) -> {Name: (long_bool, short_bool, stop_long, stop_short)}
import numpy as np, pandas as pd
def sh(x, n=1): return np.r_[[np.nan] * n, x[:-n]]
def muster(o, h, l, c, tick):
    n = len(c); body = np.abs(c - o); rng = np.maximum(h - l, tick); up = h - np.maximum(o, c); lo = np.minimum(o, c) - l
    grn = c > o; red = c < o
    ab = sh(c) < sh(c, 6); auf = sh(c) > sh(c, 6)                     # Bewegung vor dem Muster (Kerzen -6 .. -1)
    atr = pd.Series(rng).rolling(14).mean().to_numpy()
    M = {}
    def reg(name, L, S, stl, sts): M[name] = (np.nan_to_num(L).astype(bool), np.nan_to_num(S).astype(bool), stl, sts)
    stl1 = l; sts1 = h
    hammer = (lo >= 2 * body) & (up <= 0.3 * np.maximum(body, 0.1 * rng)) & (body > 0)
    reg("Hammer / Hanging Man", hammer & ab, hammer & auf, stl1, sts1)
    inv = (up >= 2 * body) & (lo <= 0.3 * np.maximum(body, 0.1 * rng)) & (body > 0)
    reg("Inverted Hammer / Shooting Star", inv & ab, inv & auf, stl1, sts1)
    doji = body <= 0.1 * rng
    reg("Dragonfly / Gravestone Doji", doji & (up <= 0.1 * rng) & (lo >= 0.6 * rng) & ab, doji & (lo <= 0.1 * rng) & (up >= 0.6 * rng) & auf, stl1, sts1)
    reg("Doji nach Trend", doji & ab, doji & auf, stl1, sts1)
    spin = (body <= 0.3 * rng) & (up >= 0.3 * rng) & (lo >= 0.3 * rng)
    reg("Spinning Top nach Trend", spin & ab, spin & auf, stl1, sts1)
    maru = body >= 0.9 * rng
    reg("Marubozu (Fortsetzung)", maru & grn & (rng >= atr), maru & red & (rng >= atr), stl1, sts1)
    reg("Pin Bar", (lo >= 2 / 3 * rng), (up >= 2 / 3 * rng), stl1, sts1)
    po, pc, ph, pl = sh(o), sh(c), sh(h), sh(l); pbody = np.abs(pc - po)
    stl2 = np.fmin(l, pl); sts2 = np.fmax(h, ph)
    reg("Engulfing", (pc < po) & grn & (o <= pc) & (c >= po) & ab, (pc > po) & red & (o >= pc) & (c <= po) & auf, stl2, sts2)
    reg("Harami", (pc < po) & (pbody >= 0.6 * sh(rng)) & grn & (o > pc) & (c < po) & ab, (pc > po) & (pbody >= 0.6 * sh(rng)) & red & (o < pc) & (c > po) & auf, stl2, sts2)
    tw = np.abs(l - pl) <= 0.05 * atr; tt_ = np.abs(h - ph) <= 0.05 * atr
    reg("Tweezer Bottom / Top", tw & (pc < po) & grn & ab, tt_ & (pc > po) & red & auf, stl2, sts2)
    reg("Belt Hold", grn & (lo <= 0.05 * rng) & (body >= 0.6 * rng) & (rng >= atr) & ab, red & (up <= 0.05 * rng) & (body >= 0.6 * rng) & (rng >= atr) & auf, stl1, sts1)
    ins = (ph > h) & (pl < l)
    mH = sh(np.where(ins, ph, np.nan)); mL = sh(np.where(ins, pl, np.nan))            # Mutterkerze der Innenkerze (eine Kerze zurueck)
    reg("Inside Bar Ausbruch", c > mH, c < mL, mL, mH)
    outs = (h > ph) & (l < pl)
    reg("Outside Bar", outs & grn & (c > ph), outs & red & (c < pl), stl2, sts2)
    o2, c2, h2, l2 = sh(o, 2), sh(c, 2), sh(h, 2), sh(l, 2); b2 = np.abs(c2 - o2); r2 = np.maximum(h2 - l2, tick)
    mid2 = (o2 + c2) / 2; stl3 = np.fmin(np.fmin(l, pl), l2); sts3 = np.fmax(np.fmax(h, ph), h2)
    klein = pbody <= 0.3 * b2
    reg("Morning / Evening Star", (c2 < o2) & (b2 >= 0.6 * r2) & klein & (np.maximum(po, pc) <= c2 + 0.1 * b2) & grn & (c > mid2),
        (c2 > o2) & (b2 >= 0.6 * r2) & klein & (np.minimum(po, pc) >= c2 - 0.1 * b2) & red & (c < mid2), stl3, sts3)
    g3 = grn & (sh(c) > sh(o)) & (c2 > o2) & (c > pc) & (pc > c2) & (body >= 0.5 * rng) & (pbody >= 0.5 * sh(rng)) & (b2 >= 0.5 * r2) & (o >= po) & (o <= pc)
    r3 = red & (sh(c) < sh(o)) & (c2 < o2) & (c < pc) & (pc < c2) & (body >= 0.5 * rng) & (pbody >= 0.5 * sh(rng)) & (b2 >= 0.5 * r2) & (o <= po) & (o >= pc)
    reg("Three White Soldiers / Black Crows", g3, r3, stl3, sts3)
    d0 = doji; d1 = sh(doji.astype(float)) > 0; d2 = sh(doji.astype(float), 2) > 0
    reg("Tri Star", d0 & d1 & d2 & (pl < l) & (pl < l2) & ab, d0 & d1 & d2 & (ph > h) & (ph > h2) & auf, stl3, sts3)
    # Mat Hold: Kerze -4 lang, -3..-1 klein innerhalb ihrer Spanne, Kerze 0 schliesst ueber (unter) Schluss von -4
    o4, c4, h4, l4 = sh(o, 4), sh(c, 4), sh(h, 4), sh(l, 4); b4 = np.abs(c4 - o4)
    inner = np.ones(n, bool)
    for k in (1, 2, 3):
        inner &= (sh(h, k) <= h4) & (sh(l, k) >= l4) & (np.abs(sh(c, k) - sh(o, k)) <= 0.5 * b4)
    reg("Mat Hold", (c4 > o4) & (b4 >= atr) & inner & grn & (c > c4), (c4 < o4) & (b4 >= atr) & inner & red & (c < c4), np.fmin(l, sh(pd.Series(l).rolling(4).min().to_numpy())), np.fmax(h, sh(pd.Series(h).rolling(4).max().to_numpy())))
    reg("Rising / Falling Window", (l > ph) & grn, (h < pl) & red, pl, ph)
    return M
