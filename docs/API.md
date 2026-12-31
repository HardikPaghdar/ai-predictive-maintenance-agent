# API reference — AI Predictive Maintenance Agent

Base URL: `http://localhost:8000`. Start the server first.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /health | Simulation health status |
| GET | /api/config | Dashboard schema and sample |
| POST | /api/runs | Validate and calculate result (201) |
| GET | /api/runs | Last 20 local run records |
| POST | /api/runs/:id/action | Record available review action once |
| GET | /api/runs/:id/download | Download result JSON |

Input: [default JSON](../examples/sample.json) or [clean JSON](../examples/clean.json). CSV rows are embedded as a string. The response contains run `id`, `created`, risk metrics, model validation metadata, table, model contributions, stages and allowed actions. All metrics are synthetic.

```bash
curl -X POST http://localhost:8000/api/runs/RUN_ID/action \
  -H 'Content-Type: application/json' \
  -d '{"action":"Record maintenance review plan"}'
```

Replace RUN_ID with a returned run ID. The action only records the plan in the local database. Invalid input returns 422; unknown run 404; repeated or disallowed action 409. The server is an unauthenticated trusted-local demo.
