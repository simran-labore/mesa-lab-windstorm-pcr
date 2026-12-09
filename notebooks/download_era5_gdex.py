# download_era5_gdex.py  (Claude-assisted)
#
# Gets ERA5 HOURLY pressure-level data for each windstorm event from NCAR's
# archive (GDEX, dataset d633000) using its point-subset service (NCSS).
# Each request returns one variable at one grid point and one hour, all 37 levels,
# as a small CSV (~1 s), with no queue (unlike the Copernicus CDS).
#
# For each event (hour nearest its peak gust, UTC):
#   u, v, T at the upstream point (40.0N, 106.0W)          -> features
#   z (geopotential) at upstream AND downstream (104.75W)  -> dz700, dz500
# Keeps only 300 / 500 / 700 hPa.
#
# Input:  ../data/processed/events_18ms_8h_1h.csv (840 events, saved in [10] of the main notebook)
# Output: ../data/raw/era5/gdex/era5_events_gdex.csv (one row per event, loaded in [11])
# Safe to stop and restart: events already saved are skipped.

import io
import os
import time
import urllib.request
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed

EVENTS_FILE = "../data/processed/events_18ms_8h_1h.csv"
OUT_FOLDER = "../data/raw/era5/gdex"
OUT_FILE = f"{OUT_FOLDER}/era5_events_gdex.csv"
N_AT_ONCE = 4         # requests at the same time (be polite to the server)
TEST_N = None         # set to e.g. 3 to try only the first 3 events
LEVELS = [300, 500, 700]

BASE = "https://tds.gdex.ucar.edu/thredds/ncss/grid/files/g/d633000/e5.oper.an.pl"
FILE_CODES = {                       # variable -> part of the GDEX file name
    "U": "128_131_u.ll025uv",
    "V": "128_132_v.ll025uv",
    "T": "128_130_t.ll025sc",
    "Z": "128_129_z.ll025sc",
}
UPSTREAM = 254.0      # 106.0 W in degrees east
DOWNSTREAM = 255.25   # 104.75 W in degrees east

os.makedirs(OUT_FOLDER, exist_ok=True)

def get_point(var, when, lon):
    """One variable, one hour, one grid point -> {level: value} for my 3 levels."""
    day = when.strftime("%Y%m%d")
    url = (f"{BASE}/{when:%Y%m}/e5.oper.an.pl.{FILE_CODES[var]}.{day}00_{day}23.nc"
           f"?var={var}&latitude=40.0&longitude={lon}"
           f"&time={when:%Y-%m-%dT%H:00:00Z}&accept=csv")
    for attempt in range(4):                       # retry a few times on a hiccup
        try:
            # time limit: if the server doesn't answer in 60 s, give up and retry
            with urllib.request.urlopen(url, timeout=60) as response:
                table = pd.read_csv(io.BytesIO(response.read()))
            level_col = [c for c in table.columns if c.startswith("alt")][0]
            value_col = [c for c in table.columns if c.startswith(var + "[")][0]
            table = table[table[level_col].isin(LEVELS)]
            return dict(zip(table[level_col].astype(int), table[value_col]))
        except Exception as err:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))

def one_event(event_id, when):
    row = {"event_id": event_id, "era5_time": when}
    for var in ["U", "V", "T"]:                    # upstream only
        vals = get_point(var, when, UPSTREAM)
        for p in LEVELS:
            row[f"{var.lower()}{p}"] = vals[p]
    z_up = get_point("Z", when, UPSTREAM)          # geopotential, m^2/s^2
    z_dn = get_point("Z", when, DOWNSTREAM)
    for p in LEVELS:
        row[f"z{p}_up"] = z_up[p]
        row[f"z{p}_dn"] = z_dn[p]
    return row

# 1) events -> nearest ERA5 hour (ERA5 is hourly, on the hour, UTC)
events = pd.read_csv(EVENTS_FILE, parse_dates=["peak_time"])
events["era5_time"] = events["peak_time"].dt.round("h")   # 20:25 -> 20:00, 20:35 -> 21:00
if TEST_N:
    events = events.head(TEST_N)

# 2) skip events already saved (so the script can be restarted)
done = set()
if os.path.exists(OUT_FILE):
    done = set(pd.read_csv(OUT_FILE)["event_id"])
todo = events[~events["event_id"].isin(done)]
print(f"{len(events)} events, {len(done)} already saved, {len(todo)} to download")

# 3) download, N_AT_ONCE events at a time, saving each one as soon as it finishes
start = time.time()
finished = 0
with ThreadPoolExecutor(max_workers=N_AT_ONCE) as pool:
    futures = {pool.submit(one_event, r.event_id, r.era5_time): r.event_id
               for r in todo.itertuples()}
    for f in as_completed(futures):
        finished += 1
        try:
            row = pd.DataFrame([f.result()])
            row.to_csv(OUT_FILE, mode="a", header=not os.path.exists(OUT_FILE), index=False)
        except Exception as err:
            print(f"event {futures[f]} FAILED: {err}  (rerun to retry)")
        if finished % 25 == 0 or finished == len(todo):
            mins = (time.time() - start) / 60
            print(f"[{finished}/{len(todo)}] {mins:.1f} min elapsed")

print("FINISHED - rerun to retry any failed events")
