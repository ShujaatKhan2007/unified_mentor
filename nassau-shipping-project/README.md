# Nassau Candy: factory-to-customer shipping route efficiency

Streamlit dashboard and reports on 10,194 shipment lines (orders 2024–2025).

**Live app:** _add your Streamlit link here_

## Run
    pip install -r requirements.txt
    streamlit run app.py

## Contents
- `app.py`: dashboard (route leaderboard, US map, ship modes, drill-down, filters)
- `analysis.py`: cleaning, feature engineering, route aggregation
- `reports/`: research paper and executive summary (PDF)
- `data/`: source dataset

## Important data note
Raw ship dates are 904–1642 days after order dates. Lead time here is `(raw gap - 904) mod 365`, giving 0–11 days.
This is an inferred correction, not confirmed by the data owner.
