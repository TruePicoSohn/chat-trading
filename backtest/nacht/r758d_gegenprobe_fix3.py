# r758d: wie r758c, plus Gold-Korrektur: ATR-Tagesende 16:55 = 1015 Minuten (r758 rechnete mit 1675 -> ATR nur aus 18:00-03:55, viel zu klein).
s = open("nacht/r758_gegenprobe.py", encoding="utf-8").read()
for alt, neu in (('exec(s[:s.index("BTC = pd.concat")], g)', 'exec(s[:s.index("BOTS = ")], g)'),
                 ('t = (E.zeit.astype("int64") // 10**9).values', 't = ((E.zeit - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype("int64")'),
                 ('SG = G[G.ts < (1675 - 1080) % 1440]', 'SG = G[G.ts < (1015 - 1080) % 1440]')):
    assert s.count(alt) == 1, alt; s = s.replace(alt, neu)
exec(compile(s, "r758d", "exec"))
