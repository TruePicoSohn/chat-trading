# r758b: r758 mit Korrektur im Speicher (ETH-Liste aus r752 wurde nicht geladen: Ausfuehrung von r752 bis "BOTS =" statt bis "BTC = pd.concat").
s = open("nacht/r758_gegenprobe.py", encoding="utf-8").read()
alt = 'exec(s[:s.index("BTC = pd.concat")], g)'
assert s.count(alt) == 1
exec(compile(s.replace(alt, 'exec(s[:s.index("BOTS = ")], g)'), "r758b", "exec"))
