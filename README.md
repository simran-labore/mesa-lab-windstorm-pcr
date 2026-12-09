# Mesa Lab Downslope Windstorm Project (EAS ML Final Project)

**Simran LaBore**, Cornell University, EAS machine learning course, December 2026

Goal: predict the peak gust of downslope windstorm events at the NSF NCAR Mesa Lab
(Boulder, Colorado) from upstream ERA5 conditions using principal component regression (PCR).

## Results in brief
- 772 windstorm events (1997–2024); trained on 550 events from 18 cool seasons, tested on 222 events from 8 later seasons.
- Test RMSE 3.37 m/s (about 25% lower than a mean-guess baseline), R² = 0.43.
- Most important upstream variable: the cross-barrier height difference at 700 hPa (Δz700).
- Main limitation: the strongest events are consistently underpredicted (all top-5% test events; Marshall Fire 40.2 m/s predicted at 32.2 m/s).

## Folders
```
data/raw/mesa_lab/wxt_5min/  Zenodo anemometer files -- never edit, not in repo
data/raw/era5/gdex/          ERA5 values at each event's peak hour (from NCAR GDEX) -- never edit, not in repo
data/processed/              tables I build (event list, final model table)
notebooks/                   Windstorm_PCR_Project.ipynb (main analysis: labels -> features -> model)
                             download_era5.ipynb + download_era5_gdex.py (ERA5 download)
figures/                     saved plots for the report
related_docs/                final report and model card (PDF)
DATA_NOTES.md                my running log of data sources, quirks, and decisions
requirements.txt             Python packages needed to rerun the code
```
All paths in the code are relative to `notebooks/`.

## How to rerun
**Quick version (modeling only):** `data/processed/model_table_772.csv` is included, so you can
skip the downloads. Run cell [0] (imports), then start at the "Start here" cell in Part C and run
to the end (cells [16]–[33]).

**Full version (from raw data):**
1. Download the Mesa Lab WXT files from Zenodo into `data/raw/mesa_lab/wxt_5min/`.
2. Run Part A of `Windstorm_PCR_Project.ipynb` (cells [0]–[10]). Cell [10] saves the 840 events
   to `data/processed/events_18ms_8h_1h.csv`.
3. Run `download_era5.ipynb`, which runs `download_era5_gdex.py`. It pulls ERA5 at each event's
   peak hour from NCAR GDEX into `data/raw/era5/gdex/era5_events_gdex.csv`. This takes ~2
   hours for all 840 events; it is safe to stop and restart. If the server returns
   "HTTP Error 429: Too Many Requests," wait and rerun; saved events are skipped.
4. Run the rest of the notebook (cells [11]–[33]).

## Data sources
- **Labels:** NSF NCAR, *Anemometer data from NSF NCAR Mesa Lab*, Zenodo, 2024, doi: 10.5281/zenodo.14060801.
- **Features:** ERA5 hourly pressure-level analyses (Hersbach et al., 2020, *QJRMS*, doi: 10.1002/qj.3803),
  accessed from the NSF NCAR Geoscience Data Exchange, dataset d633000, doi: 10.5065/BH6N-5N20.
  Contains modified Copernicus Climate Change Service information.

## Software
Python 3 with numpy, pandas, matplotlib, netCDF4, and scikit-learn 1.4 or newer
(I used Python 3.12 and scikit-learn 1.4.2). Install with `pip install -r requirements.txt`.

## Use of AI
I used Claude (Anthropic) as a coding assistant. Cells where Claude helped write or debug code
are marked *(Claude-assisted)* in the notebooks. All modeling choices, analysis, and
interpretation are my own.

## Related documents
- Final report: [`related_docs/LaBore_2026_Windstorm_PCR_Report.pdf`](related_docs/LaBore_2026_Windstorm_PCR_Report.pdf)
- Model card: [`related_docs/LaBore_2026_Windstorm_PCR_Model_Card.pdf`](related_docs/LaBore_2026_Windstorm_PCR_Model_Card.pdf)