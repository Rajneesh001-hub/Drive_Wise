# DriveWise — Driver Earnings Optimization Agent

DriveWise is a Streamlit prototype that helps a rideshare driver explore their own earnings patterns alongside hourly market demand and surge signals. The repository begins with synthetic data: it does not connect to Uber or any live driver account. All projected earnings are estimates, not guarantees.

## Run the app

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Choose one of the ten synthetic demo drivers on the sign-in screen. The app includes a dashboard, strategy review, earnings history filters, and a short explanation of the recommendation process.

## Run the MCP server

The server uses stdio transport and exposes tools for a selected driver's synthetic earnings history, hourly market demand/surge by day and area, an all-area demand heatmap, dated synthetic surge history, surge summaries, strategy recommendations, and request guardrail checks. Driver-specific MCP tools accept `selected_driver_id` and reject a different `requested_driver_id`. The server supports both MCP SDK v1 and v2 imports.

```bash
python mcp_server.py
```

## Agent flow

The LangGraph workflow runs these steps in order: load the selected driver's history, summarize the current pattern, fetch day/area demand profiles, compare personal earnings by day, area, and start hour, identify an opportunity, draft a typed strategy, and queue it for driver review. LangChain tools provide the history, demand, and surge lookups. The Streamlit UI calls this local workflow directly, so the demo works without API credentials. If LangGraph is not installed, the same deterministic node sequence runs through a local fallback. All ten synthetic profiles are available at sign-in; the dashboard lets the driver inspect hourly demand, surge, and dated simulated surge history by area. The "All areas" demand view averages all six areas.

`eval_set.json` contains ten synthetic driver cases with expected recommendations. Run the backend checks with:

```bash
python -m unittest discover -s tests -v
```

## Data model

- `Driver`: synthetic driver ID, name, home area, and joined date.
- Shift history: date, day of week, area, start hour, hours, earnings, and earnings per hour. Values are generated deterministically for each demo driver.
- Market profile: synthetic hourly demand score and surge multiplier for each day and area.
- `Opportunity`: suggested day, time window, area, demand level, surge multiplier, evidence, estimated hourly earnings/uplift, and safety note.
- `EarningsStrategy`: driver ID, current pattern, suggested opportunities, approximate three-hour gross uplift, safety notes, and estimate disclaimer.

The Pydantic models live in `drivewise/models.py`. Synthetic data generation lives in `drivewise/data.py`; policy checks live in `drivewise/guardrails.py`.

## Guardrails and limitations

- Requests that seek another driver's data are rejected.
- Demo profile selection is not account authentication; production driver privacy requires a real identity provider and server-side authorization. The MCP `selected_driver_id` check demonstrates request scoping for this synthetic prototype only.
- Unsafe driving or fatigue-inducing tactics are rejected.
- Drivers review and choose whether to adopt a suggestion.
- Demand, surge, and uplift values are illustrative synthetic data, not real market measurements or guaranteed earnings.
- Uplift uses the driver's average recorded hourly earnings as a baseline and applies a bounded adjustment from the synthetic demand and surge signals. It is not a prediction of net income; expenses, traffic, trip mix, and platform policies are not modeled.

This is an educational prototype. It is not affiliated with or endorsed by Uber.
