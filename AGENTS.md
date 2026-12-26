# Repository guidance

- Maintain Python 3.10+ compatibility and avoid adding runtime dependencies without a clear reason.
- Run `python -m unittest discover -s tests -v` after code changes.
- Preserve deterministic output and the default raw-value omission in reports.
- Treat duplicate keys as ambiguous; never silently pair duplicates.
- Use synthetic test fixtures only. Never commit real exports, credentials or personal data.
- Update README and changelog when public behavior changes.
