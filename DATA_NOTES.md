# Data Notes (running log)
> **Note:** This is my development log, written as I worked. Some early numbers and plans were later updated or dropped (e.g., the 3-h vs. 8-h gap comparison, the direction percentages, and the planned sensitivity tests). The final values are in `notebooks/Windstorm_PCR_Project.ipynb` and the report in `related_docs/`.

## Mesa Lab anemometer data (labels)
- Source: "Anemometer data from NSF NCAR Mesa Lab," Zenodo, DOI 10.5281/zenodo.14060801
  (NSF NCAR; curated by G. Granger; project lead G. Meehl). License CC BY 4.0.
- Downloaded: 2026-11-18. Stored in data/raw/mesa_lab/ (never edit raw files).
- Station: lat 39.98, lon -105.275, alt 1885 m.

### Folders
- wxt_5min/  = WXT anemometer, one file per UTC day, named mlab.YYYYMMDD
  - .cdf files: 1996-09-24 to 2020-12-03 (8,274 files)
  - .nc files:  2020-11-29 to 2024-03-25 (1,128 files)
- gill_5min/ = Gill WindObserver sonic anemometer, mlwind.YYYYMMDD.nc
  - 2020-11-29 to 2024-03-25, 5-minute records
  - NOTE: Zenodo page says Nov 29, 2021 and 1-minute; the files say 2020 and 5-minute.

### Variables I need
| Quantity | Old .cdf | New .nc | Units |
|---|---|---|---|
| Gust (5-min max wind) | wmax | wspd_max | m/s |
| Average wind (5-min) | wspd | wspd | m/s |
| Wind direction | wdir | wdir | degrees |
| Time | base_time + time_offset | time | seconds, UTC |

### Gotchas for the code
1. Two file formats with different variable names (switch around Dec 2020).
2. Times are UTC. I keep everything in UTC (changed from my DP#3 plan of MST).
3. Old files store missing values as -99.9 with NO fill flag -> mask by hand with <= -90
   (== -99.9 finds zero matches because of decimal storage).
4. Duplicate timestamps -> drop duplicates after combining. Sources:
   - new files have 289 records (include next day's 00:00)
   - 2020-11-29 to 2020-12-03 exist in both formats
   - most (~30,000) are in Nov 2003: the logger repeated timestamps (dead sensor, see below)
5. Units check: on the overlap days, old wmax and new wspd_max are identical -> both m/s.
6. New-file metadata labels U as "Northward" and V as "Eastward" (swapped vs. convention).
   Not used in this project.

### Data-quality findings (Nov 18)
- Raw load: 2,712,311 readings -> 2,677,654 after cleaning; ~2.4% of gusts missing.
- Missing data looks different in each format: NaN in new .nc files, -99.9 in old .cdf files.
- **Corrupted timestamp:** one record in mlab.20120718.cdf is dated 2055 -> dropped.
- **Dead sensor (mostly Nov 2003 - Feb 2004):** gust = 0 with no direction, often repeated
  timestamps. A 0 looks like real calm air, so I set these to missing
  (12,035 rows before de-duplication, ~4,200 unique).
- **2023-24 outage:** Jul-Oct 2023 ~70% missing, Nov 2023 33%, Feb-Mar 2024 100% missing
  (EOL station page says station winds are broken). Test set loses most of its last season.
- **2002-03:** zero events survive the filters (check: likely missing data that season).
- **Missing direction with valid gust** (~48,000 old readings, mostly 2003): none have gust >= 18,
  so the direction filter is never blocked.
- **Instrument spikes:** 107 readings flagged and removed (gust >= 18 AND gust > 5x 5-min average
  AND gust > 2x both neighbors). 85 of them are from the 1996-97 season.
  Example: 1996-10-07 13:05, gust 61.0 m/s with average 6.3 and neighbors ~9.
- **Suspicious readings not caught by the spike rule:** average almost equal to gust and
  northerly direction (e.g., 2007-04-07: gust 65.6, average 65.6, 23 deg). Removed by the
  direction filter or by hand review.

### Marshall Fire (2021-12-30)
- In the record with no missing data; final event table keeps it.
- Peak at 20:25 UTC (13:25 MST):
  - WXT  = 40.2 m/s, direction 247 deg (average 18.2)
  - Gill = 50.0 m/s, direction 228 deg
- Gill ~25% higher at the same time -> WXT labels may understate the strongest gusts.
  Cause unknown (sensor type, sampling, exposure?). Possible check: compare both
  sensors for every event in the 2020-2024 overlap.
- ERA5 test hour (2021-12-30 20 UTC): dz700 = 2923.4 - 2891.6 = +31.8 m.

## Label-building decisions (notebook cells [6]-[10])
| Step | Rule | Why |
|---|---|---|
| Time zone | Keep UTC (not MST) | Event definition makes the time zone irrelevant; ERA5 is UTC |
| Season | Oct-Apr; season label like "2021-22" | Windstorm season; season crosses New Year |
| Spikes | see above (107 removed) | Instrument errors would become fake top events |
| Event | gust >= 18 m/s (Mercer et al., 2008); same event unless >= 8 h of measured calm between | Runs declustering (Coles, 2001); 8 h from my summer research |
| Gap choice | 8 h, not 3 h | 3-h gap: 26-40% of events had another peak within 24 h (same storm split); 8 h: 8-15% |
| Missing in gap | missing readings do NOT count as calm | data gaps shouldn't split a storm |
| Direction | 200-340 deg at the peak | 59% of events peak at 247-292 (W-WNW); SW 200-225 only ~3%; Marshall Fire 247 |
| Missing data | <= 10% of 5-min readings in the event | a gap could hide the true peak |
| Duration | >= 12 readings >= 18 m/s (~1 h) | keeps sustained events; loosely like NWS High Wind Warning (40 mph sustained >= 1 h) |
| Break-in season | drop 1996-97 | 85 of 107 spikes; questionable readings remain |
| Hand review | drop 2010-03-24 (spring snowstorm) and 2011-01-31 (Arctic front) | synoptic events, not downslope; TODO: cite primary sources |

### Event counts
- 60,013 readings >= 18 m/s -> 1,895 candidate events
- after direction + missing + duration filters: 877
- after dropping 1996-97 and the two synoptic events: **840**
  - train (1997-98 to 2015-16): 600 / test (2016-17 to 2023-24): 240 -> test share 0.286
  - median peak gust 26.7 m/s, max 44.8 m/s
- Only 18 training seasons have events (2002-03 has none) -> 18 CV folds, not 19.
- Saved: data/processed/events_18ms_8h_1h.csv
- Sensitivity versions to build later: threshold 15/18/20 m/s, gap 4/8/12 h, duration 15 min / 1 h.

### Lesson: synoptic events
Selecting events by gust + surface direction alone lets in fronts and storms.
Plan: **Screen 1** = keep only events with ERA5 700 hPa wind from 240-350 deg at >= 8 m/s
(following Mercer et al., 2008). Selecting on an input (x) doesn't bias the regression; it limits
the model to cases with cross-barrier flow. (Selecting on the label y, i.e. the 18 m/s threshold,
is the selection that truncates and contributes to underpredicting extremes.)

## ERA5 (features)
- Need: u, v, T at 300/500/700 hPa at 40.0N, 106.0W, plus geopotential at 40.0N, 106.0W
  and 40.0N, 104.75W (for dz700, dz500), at the hour nearest each event's peak (UTC).

### Attempt 1: Copernicus Climate Data Store (CDS) -- abandoned
- CDS account + ~/.cdsapirc set up 2026-11-18; license accepted.
- "ERA5 hourly data on pressure levels":
  - test request (1 hour, 1 variable): ~3 min
  - full-year request: rejected ("cost limits exceeded")
  - full-month request (Oct 1996): accepted, took ~4-5 hours
  - only the event days, grouped by month (167 small requests), several at once:
    all rejected ("Maximum number queued requests... request data sequentially")
  - one at a time: stuck in queue; CDS queue status showed Running: 100, Queued: 2,440
- "ERA5 time-series on pressure levels" (6-hourly, single point, always all 13 levels):
  - even ~5-month and 1-day requests returned "cost limits exceeded" (likely a per-user
    limit while earlier requests were still queued); no data received
- Conclusion: CDS too congested to finish on my timeline. Old scripts deleted.

### Attempt 2: NCAR GDEX (Geoscience Data Exchange), dataset d633000 -- current
- Same ERA5 hourly pressure-level data (37 levels, 0.25 deg), one file per variable per day:
  e5.oper.an.pl.128_131_u.ll025uv.YYYYMMDD00_YYYYMMDD23.nc   (u; v = 128_132_v.ll025uv,
  T = 128_130_t.ll025sc, z = 128_129_z.ll025sc). Longitudes are 0-360 E (106 W = 254 E).
- OPeNDAP (open file remotely): works, but ~40 s per file open (first one 172 s);
  ~3,300 files needed -> ~37 hours. Too slow.
- **NCSS point-subset service: ~1.2 s per request**, returns one variable at one grid point
  and hour, all 37 levels, as CSV. 5 requests per event (u, v, T upstream; z at both points).
- Script: notebooks/download_era5_gdex.py (4 requests at once, resumable).
  Output: data/raw/era5/gdex/era5_events_gdex.csv (one row per event; z in m^2/s^2).
- Started 2026-11-18 ~18:40 ET (3-event test first).
- Bonus: hourly data, so each event matches ERA5 within 30 min of its peak (better than the
  6-hourly fallback I had planned).

### Download result (finished Nov 19)
- All 840 events saved; no duplicates, no missing values.
- This took about 2 hours for all 840 events (plus a short rerun for requests that timed out); it is safe to stop and restart.
- Cross-check: Marshall Fire (event 1770) dz700 = +31.8 m from GDEX, identical to the CDS test
  file for the same hour (2021-12-30 20 UTC) -> two download routes agree.

### Feature findings (notebook cells [11]-[12], Nov 21)
- 500/300 hPa: strong westerlies (u500 median 19.0, u300 median 23.2, max 76.4 m/s) and mostly
  northerly flow aloft (v500 median -11.0, v300 median -12.5 m/s). Fits NW flow over the Divide.
- dz500 centered near zero (median +4.8 m, std 15.7). T700 250-283 K, T500 237-266 K.
- **700 hPa caution:** u700 and v700 are weak and narrow (medians 4.8 and 0.8 m/s; max 12.1 and 6.8).
  dz700 is almost always positive (median +23.5 m, std 9.9). 700 hPa (~2.9-3.1 km) is likely near
  ERA5's model terrain at 40N 106W, so these may act like near-surface values.
  NOT confirmed (could check ERA5 surface geopotential at both points). Interpret 700 hPa results
  with caution; keep all 10 features and let PCA/the model show whether they carry signal.
- **Screen 1 as planned (Mercer: 700 hPa wind >= 8 m/s) fails here:** 13% of events pass,
  and the Marshall Fire (u700 = 5.9 m/s; u500 = 25.7 m/s) would be removed.
  Plan: base Screen 1 on 500 hPa instead; choose cutoff after plotting.
- Plan: **Screen 1** = keep only events with ERA5 700 hPa wind from 240-350 deg at >= 8 m/s (following Mercer et al., 2008). (Final: applied at 500 hPa instead, same cutoffs; see Feature findings.)

## Open to-dos
- [ ] Confirm the two synoptic events with primary sources (NWS Boulder / news archives).
- [ ] Check why 2002-03 has no events (missing-data fraction that season).
- [x] Screen 1: 500 hPa, Mercer's cutoffs (240-350 deg, >= 8 m/s); 772 events pass.
- [ ] Optional: check ERA5 surface height at 40N 106W and 104.75W (700 hPa near terrain?).
- [ ] Compare WXT vs. Gill peak gusts for events in 2020-2024.
- [ ] Sensitivity event lists (these will need extra ERA5 hours for events not in the main list).
