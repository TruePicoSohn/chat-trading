import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("prop.py").read().split('if __name__ == "__main__":')[0])
tr = trades(["Fibonacci 30m"], False)
for firma, risiko in itertools.product(("MFFU", "Lucid"), (200, 300, 400, 500)):
    print(firma, risiko, {k: round(v, 2) for k, v in sim(tr, risiko, firma).items()})
