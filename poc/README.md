# FabricIQ proof of concept

AI inventory and purchase planner for garment units. A Streamlit app running on made-up sample data.

## Run locally (from the "AND AI project" folder)

```bash
python3 -m venv .venv
.venv/bin/pip install -r poc/requirements.txt
.venv/bin/python -m streamlit run poc/app.py
```

The app creates its sample data on the first run. To make it again, run `.venv/bin/python poc/sample_data.py`.

The Claude features (column mapping and Ask FabricIQ) need Claude API access: run `ant auth login`, or paste an API key in the sidebar, or set `ANTHROPIC_API_KEY`. Everything else works without it.

## Deploy on Streamlit Community Cloud

1. Push the project to GitHub without `.venv`. If you push with git, the `.gitignore` leaves it out.
2. On share.streamlit.io: create an app, pick the repo and branch, and set the main file to `poc/app.py`.
3. Under Advanced settings, add the secrets:

```toml
ANTHROPIC_API_KEY = "your Claude API key"
APP_PASSWORD = "a password for your team"
```

Every push to that branch updates the live app. A change to `requirements.txt` triggers a full redeploy, which takes a few minutes.

## Settings (app secrets or environment variables)

| Name | Default | What it does |
|---|---|---|
| `ANTHROPIC_API_KEY` | none | Claude access for the whole app |
| `APP_PASSWORD` | none, so no password | Asks for a password before showing the app |
| `CLAUDE_CALLS_PER_VISITOR` | 15 | Claude requests each visit can make |
| `CLAUDE_CALLS_PER_DAY` | 200 | Daily cap on requests that use the app's own key |
| `CLAUDE_COOLDOWN_SECONDS` | 5 | Minimum gap between one visitor's requests |

A question that was already asked gets the saved answer, without a new Claude request. The same goes for a file whose columns were already mapped.

## Files and owners

| File | What it does | Owner |
|---|---|---|
| `app.py` | Streamlit screens, password, Claude limits and saved answers | P5 |
| `engine.py` | Forecast, purchase plan, dye-lot check, rule-based column mapping | P2, P3 |
| `ai.py` | Claude: `map_columns()`, `ask()`, readable error messages | P4 |
| `sample_data.py` | Makes the sample data, including a messy Tally-style Excel export | P2 |

## Screens

1. **Purchase plan:** which fabric to buy, how much, the order-by date and the cash needed.
2. **Forecast:** festival-aware forecast compared with "same week last year".
3. **Dye lots:** open orders checked against fabric lots, flagging orders that need more than one lot.
4. **Smart import:** turns a messy Excel or CSV export into our format, with the built-in rules or, on request, Claude.
5. **Ask FabricIQ:** questions in Hindi or English, answered only from the computed tables.

## Not built yet

WhatsApp alerts, live Tally sync, reading supplier bills, user logins, a database.
