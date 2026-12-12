# CLAUDE.md

Guidance for working in this repo. The README covers setup and method; this file covers what to keep in mind.

## Layout

- `welllog/`: the package. `petrophysics.py` (shale volume, porosity, Archie Sw, `pay_flag`), `volumetrics.py` (`net_pay_summary`, `ooip`, `ogip`), `plotting.py` (`plot_logs`), `__init__.py` (empty).
- `main.py`: the demo script. Loads the LAS well, runs the petrophysics, sets the pay cutoffs, and prints the volumetrics. It writes plots to `output/`.
- `tests/`: pytest tests for `welllog`.
- `data/`: `sample.las`, a small synthetic well for `main.py`. Not real data.
- `output/`: generated plots (git-ignored). Created by `main.py`.

## Pay cutoffs

The cutoffs are passed in by `main.py`, not defaulted in `welllog`:

- Shale volume `VSH` ≤ 0.4
- Porosity `PHI` ≥ 0.08
- Water saturation `SW` ≤ 0.5
- Missing data (NaN) is never pay. `pay_flag` returns False for any depth with a NaN input.

## Tests

Run from the repo root with the venv at `~/.venvs/well-log`:

```bash
python -m pytest
```

Tests must use made-up inline data (small arrays with hand-worked answers). Do not read `data/` from tests.

## welllog is the source of truth

`welllog` is the petrophysics engine for [PETE Production Analyzer](https://github.com/sarmstrong06/pete-production-analyzer), which installs it in editable mode. Treat the current behaviour of `welllog` as fixed unless the change is deliberate:

- Do not change the numerical results or signatures of the functions in `welllog` as part of unrelated work.
- After any edit to `welllog`, run the analyzer's tests as well as this repo's tests.
