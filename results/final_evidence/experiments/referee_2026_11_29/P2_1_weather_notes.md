# P2.1 — Expanded ERA5 weather acquisition

## Product

- Open-Meteo Archive API → **ERA5** (`archive-api.open-meteo.com/v1/era5`)
- Docs: https://open-meteo.com/en/docs/historical-weather-api
- Native grid ~0.25°; not ERA5-Land / Best Match; not point-scale measurements.

## Dates (matched to pilot for old/new comparison)

- Cool: 2025-01-15
- Hot: 2025-07-15

## Points acquired (16 files)

Casablanca, Rabat, Tangier, Fes, Marrakech, Agadir, Settat-approx, Benguerir-approx × 2 dates.

Raw JSON + SHA-256 under `weather_raw/`; table `D-T_weather_expanded_era5_sample.csv`.

## Pilot vs expanded

- Pilot: 3 points (Casablanca/Marrakech/Agadir) via fixtures.
- Expanded: adds northern/eastern coverage (Tangier/Rabat/Fes) and service-area approximates.
- Baseline protocol remains **pilot cool/hot fixtures** unless a demonstrated baseline error requires correction. Expanded data are sensitivity inputs.

## Status

`acquired` — see `P2_1_weather_acquisition_report.json`.
