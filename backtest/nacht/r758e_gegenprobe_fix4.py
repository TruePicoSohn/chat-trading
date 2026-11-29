# r758e: wie r758d, plus Gold-Ausstieg korrigiert: Zeitfilter ueber die Sitzungsminute ts (18:00 = 0) statt Uhrzeit-Minute
# (r758 nahm als 16:25-Ausstieg die erste Kerze der Sitzung = 18:00 am Vorabend). Long ueber Nacht: Stop-Pruefung 16:25-17:00 und naechste Sitzung bis 02:00.
s = open("nacht/r758_gegenprobe.py", encoding="utf-8").read()
for alt, neu in (('exec(s[:s.index("BTC = pd.concat")], g)', 'exec(s[:s.index("BOTS = ")], g)'),
                 ('t = (E.zeit.astype("int64") // 10**9).values', 't = ((E.zeit - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype("int64")'),
                 ('SG = G[G.ts < (1675 - 1080) % 1440]', 'SG = G[G.ts < (1015 - 1080) % 1440]'),
                 ('weg = x[(x.mi >= 500) & (x.mi < 985)]', 'weg = x[(x.ts >= 860) & (x.ts < 1345)]'),
                 ('(x[x.mi >= 985].o.iloc[0] if (x.mi >= 985).any() else weg.c.iloc[-1])', '(x[x.ts >= 1345].o.iloc[0] if (x.ts >= 1345).any() else weg.c.iloc[-1])'),
                 ('y = G[(G.sess == sessions[j + 1]) & (G.mi < 120) & (G.ts >= 0) & (G.ts < 480)]', 'y = pd.concat([x[x.ts >= 1345], G[(G.sess == sessions[j + 1]) & (G.ts < 480)]])'),
                 ('aus = st if len(h2) else (y.o.iloc[-1] if len(y) else aus)', 'aus = st if len(h2) else (y.c.iloc[-1] if len(y) else aus)')):
    assert s.count(alt) == 1, alt; s = s.replace(alt, neu)
exec(compile(s, "r758e", "exec"))
