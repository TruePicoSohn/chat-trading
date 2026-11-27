# Gold-Lader mit KORRIGIERTEN HistData-Zeiten (Lektion 203): exec(open("nacht/gold_lader_korr.py").read()) statt r646-Lader.
# Liefert dieselben Namen wie r646 (t, BO..AC, MO..MC, TSR, DAYR, JAHR_TAG, WT_TAG, ds, de, FLAT, BLOECKE, block_kz, sim3, ereignisse, atr, ema, ...).
import numpy as _np, pandas as _pd
def _korr(t_alt):
    tag = t_alt // 86400; u_tag, inv = _np.unique(tag, return_inverse=True)
    mittag = _pd.to_datetime(u_tag * 86400 + 43200, unit="s", utc=True)
    us = _np.asarray([x.utcoffset().total_seconds() == -14400 for x in mittag.tz_convert("America/New_York")])
    eu = _np.asarray([x.utcoffset().total_seconds() == 3600 for x in mittag.tz_convert("Europe/London")])
    flag = _np.where(mittag.year.values <= 2018, us, eu)
    return t_alt - 3600 * flag[inv].astype(_np.int64)
_src = open("nacht/r646_gold_breit.py").read().rsplit('if __name__ == "__main__":', 1)[0]
_alt = "assert (np.diff(t) > 0).all()"
assert _src.count(_alt) == 1
_src = _src.replace(_alt, _alt + "\nt = _korr(t); assert (np.diff(t) > 0).all()")
exec(_src)
