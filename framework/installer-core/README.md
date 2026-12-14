# installer-core/ — GUI-ready installer core (phase 5)

CLI→GUI separation: `installer_core/core.py` owns every decision and
returns structured, JSON-serialisable `Result`s; `cli.py` only
renders them. A future GUI binds to `screen_state(result)` — the
phase-4 mock fields (14 inventory, 15 dry-run, 16 backup, 17
progress, 18 verify, 19 rollback, 20 gate) — with no toolkit
dependency in the core. Nothing connects to a car; `apply_to_car()`
and CLI `--apply` are refused (exit 2). Publish/rollback is the
local synthetic-filesystem rehearsal only.

```sh
cd framework/installer-core
python3 -m installer_core.cli gate
python3 -m installer_core.cli plan --inventory ../fixtures/clean-car.json --json
python3 -m installer_core.cli stage --inventory ../fixtures/both-collisions.json \
    --staging /tmp/mdeck-staging --with-airplay
python3 -m installer_core.cli verify --staging /tmp/mdeck-staging
```

Session state machine: idle → inventoried → planned → staged →
verified → published → rolled-back; out-of-order calls return a
structured refusal. Backup sizes are measured from a local tree or
`null` — never invented. Progress is emitted as structured events
(`on_event` callback + `result.events`) for a GUI progress screen.
