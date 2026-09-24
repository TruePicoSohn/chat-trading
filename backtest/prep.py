import sys; sys.path.insert(0, "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mgc")
import lib, numpy as np, pandas as pd
sek, mn, vp = lib.lade()
mn = lib.vwap_spalten(mn)
L = pd.read_parquet(lib.HIER + "levels.parquet")
SA = (sek["sek"].to_numpy(np.int64), sek["o"].to_numpy(), sek["h"].to_numpy(), sek["l"].to_numpy(),
      sek["c"].to_numpy(), sek["nymin"].to_numpy(np.int64))
HALB = int(pd.Timestamp("2026-03-24", tz="UTC").timestamp())
