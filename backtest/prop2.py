import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("prop.py").read().split('if __name__ == "__main__":')[0])
TR = {"Fib+Korb 30m": trades(["Fibonacci 30m"], True), "Kern+Fib+Korb 1m": trades(["COMEX-Ausbruch", "News 10:00", "FOMC 14:00", "Fibonacci 30m"], True)}
rows = []
for (nm, tr), firma, risiko in itertools.product(TR.items(), ("MFFU", "Lucid"), (200, 250, 300, 400)):
    rows.append(dict(strategie=nm, firma=firma, risiko=risiko, **sim(tr, risiko, firma)))
e = pd.DataFrame(rows); pd.set_option("display.width", 250)
print(e.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
