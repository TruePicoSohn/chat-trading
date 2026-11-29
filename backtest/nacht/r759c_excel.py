# r759c: r759b mit Korrektur im Speicher (neuere pandas: to_excel braucht sheet_name=...), schreibt die Excel-Datei.
import io, contextlib
s = open("nacht/r759b_auszahlungen_detail.py", encoding="utf-8").read().replace('to_excel(w, "', 'to_excel(w, sheet_name="')
with contextlib.redirect_stdout(io.StringIO()): exec(compile(s, "r759c", "exec"))
print("Excel geschrieben")
