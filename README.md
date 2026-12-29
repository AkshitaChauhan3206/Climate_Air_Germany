# Climate and Air Quality Germany

Heatwaves, warming trends and air pollution in 16 state capitals. Data: Open-Meteo.com (CC BY 4.0).

## Folders
- `src/` download, load, quality checks
- `sql/` schema, daily air table, heatwave query
- `app/` Streamlit dashboard
- `eda/` data preparation and ML model
- `report/` insights PDF builder
- `data/climate.db` small database used by the app

## Run it (from the project folder, Python 3.10+)
1. `python -m venv .venv`
2. Activate: Windows `.venv\Scripts\activate`, Mac/Linux `source .venv/bin/activate`
3. `pip install -r requirements.txt`
4. `python src/pipeline.py` (needs internet; 240 requests; should end with `SUCCESS`)
5. `python eda/eda_ml.py`
6. `python report/make_report.py`
7. `streamlit run app/dashboard.py`

If the download stops because of API limits, wait and run step 4 again. Saved files are skipped.
For new days only: `python src/pipeline.py --mode incremental`.

## Deploy
1. Check that `data/climate.db` is below 25 MB.
2. Upload the folder to GitHub, including `data/climate.db` (`data/raw/` stays out).
3. On share.streamlit.io choose the repository and set the main file to `app/dashboard.py`.

## Note
This version uses SQLite for easy running and deployment. The project brief also asks for
PostgreSQL, Prefect, pytest tests, all 16 SQL tasks and an ER diagram; these are not included yet.
