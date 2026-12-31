# AI Predictive Maintenance Agent

![CI](https://github.com/HardikPaghdar/ai-predictive-maintenance-agent/actions/workflows/ci.yml/badge.svg)

Analyze synthetic pump telemetry, estimate equipment risk, and prepare a human-reviewed maintenance plan.

**Interactive local AI case study** · Python · NumPy · FastAPI · SQLite · browser dashboard · no API key

## Live application screenshots

Captured from the running FastAPI dashboard in a real Chromium browser via the [successful GitHub Actions workflow](https://github.com/HardikPaghdar/ai-predictive-maintenance-agent/actions/runs/52907550189). All data is synthetic.

### Workflow result

![Actual dashboard after running the sample](docs/images/browser-workflow.png)

### Human review recorded

![Actual dashboard after confirmation](docs/images/browser-confirmed.png)

[Mobile screenshot](docs/images/browser-mobile.png) · [API execution report](docs/images/workflow.png) · [API review report](docs/images/confirmed.png)

The API reports are rendered from executed API responses rather than mock application screenshots.

## Case study
An industrial operations team wants to understand how historical vibration, temperature, current and service interval could help prioritize maintenance reviews. The demo accepts a short fictional pump telemetry window and produces a transparent risk score, baseline comparison, hourly trend charts and a review plan.

### Demo scenarios
- Deteriorating pump: the supplied sample has rising temperature, vibration and motor current. The fitted model elevates the demo risk tier and flags channels outside a synthetic reference band.
- Stable pump: the clean fixture stays near the generated normal baseline and receives a routine monitoring plan.
- Custom synthetic readings: change the CSV and service hours; the risk is recalculated from the measurements rather than the selected fixture name.
- Human review: record a proposed reviewer queue and an illustrative review date in SQLite. No work order, notification or machine command is issued.

The risk score is produced by logistic regression fitted on seeded synthetic pump histories with simulated 7-day event labels. The health indicator is simply 100 × (1 − score); it is not a measured asset-health or safety rating. The baseline and review dates are illustrative demo rules only.

## Workflow

```mermaid
flowchart LR
    A[Load fictional data] --> B[Validate and extract features]
    B --> C[Fitted logistic model]
    C --> D[Risk tier and explainable evidence]
    D --> E{Human review}
    E --> F[Record local plan]
    F --> G[SQLite audit and JSON export]
```

## Quick start

```bash
git clone https://github.com/HardikPaghdar/ai-predictive-maintenance-agent.git
cd ai-predictive-maintenance-agent
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app:app --reload
```

Open [http://localhost:8000](http://localhost:8000). Click **Load sample**, then **Run workflow**; inspect the result and record the available review action. Runs persist locally in SQLite and can be exported as JSON. The app is designed for trusted local use only, with no authentication; use fictional inputs.

## Sample data and REST API

- [Default JSON sample](examples/sample.json) · [CSV rows](examples/sample.csv)
- [Clean JSON sample](examples/clean.json) · [CSV rows](examples/clean.csv)

```bash
curl -X POST http://localhost:8000/api/runs \
  -H 'Content-Type: application/json' \
  --data @examples/sample.json
```

[Swagger UI](http://localhost:8000/docs) (while server is running) · [API guide](docs/API.md) · [Postman collection](docs/postman_collection.json) · [Model card](docs/MODEL_CARD.md)

## Testing

```bash
python -m unittest discover -s tests -v
pip install playwright
python -m playwright install chromium
python scripts/capture_browser.py
```

CI runs the backend test suite and a real Chromium browser test covering the sample calculation, chart validation, human review, JSON download, persistence and mobile layout. Screenshots are generated from the actual browser workflow in `browser-screenshots/`.

## Docker

```bash
docker build -t ai-predictive-maintenance-agent .
docker run --rm -p 127.0.0.1:8000:8000 ai-predictive-maintenance-agent
```

Local database is ephemeral in the disposable container unless storage is configured. Set `DEMO_DB` to an appropriate writable local file path if needed (see `.env.example`). 

## Project structure

- `app.py` — API routes, SQLite history and approval
- `engine.py` — model, feature extraction, risk and actions
- `common.py` — deterministic logistic training and validation
- `static/` — dashboard and charts
- `demo.json`, `examples/` — generated fictional scenarios
- `tests/`, `scripts/` — API, model and browser validation
- `docs/` — API, model card and visual artifacts

## Scope and limitations

This is an educational prototype, not a production system or a real customer case study. It uses only synthetic data and outcomes, no external services and no autonomous execution. Model scores are demonstration outputs, not validated probabilities. Do not submit sensitive data. See the [model card](docs/MODEL_CARD.md) for evaluation and limitations.
