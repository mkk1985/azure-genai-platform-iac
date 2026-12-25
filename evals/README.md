# Platform guardrail evaluation
Run `python -m evals.run` to check the offline sandbox configuration. After compilation:

```bash
az bicep build --file infra/main.bicep --stdout > /tmp/portfolio-arm.json
python -m evals.run --arm-template /tmp/portfolio-arm.json
```

The second gate checks structured compiled ARM JSON including nested AI resources and fails if required resources or security settings are missing. Unit tests use an illustrative ARM fixture and deliberately mutate shared key, ingress and search settings to test the checker. Fixture success does not establish that the real Bicep compiled. CI runs both static and compiled checks. Static checks are lightweight and string-based; deployment policy, networking, permissions, cost, regional constraints and actual identity operation require sandbox validation.
