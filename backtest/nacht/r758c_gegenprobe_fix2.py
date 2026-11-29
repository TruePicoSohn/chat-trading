# r758c: r758 mit zwei Korrekturen im Speicher: (1) ETH-Liste aus r752 laden (bis "BOTS ="), (2) Sekunden aus der Zeitspalte richtig berechnen
# (die Parquet-Zeit ist in Millisekunden gespeichert; astype("int64") // 1e9 ergab Tausender-Sekunden -> keine ETH-Signale).
s = open("nacht/r758_gegenprobe.py", encoding="utf-8").read()
for alt, neu in (('exec(s[:s.index("BTC = pd.concat")], g)', 'exec(s[:s.index("BOTS = ")], g)'),
                 ('t = (E.zeit.astype("int64") // 10**9).values', 't = ((E.zeit - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype("int64")')):
    assert s.count(alt) == 1, alt; s = s.replace(alt, neu)
exec(compile(s, "r758c", "exec"))
