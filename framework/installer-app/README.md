# installer-app/ — GUI-ready installer host shell (Phase 9)

Drives `installer-core` through design screens 14-20 on a synthetic
HU: inventory -> dry-run (all connectors 260-273, write features +
honest built+mock-tested tier shown) -> backup -> progress
(stage+publish-local) -> verify -> rollback confirm/rollback ->
gate refusal (wrong train). Dry-run/synthetic only; `--apply`
refused exit 2; nothing connects to a car.

```sh
cd framework/installer-app
python3 -m installer_app.cli render \
  --inventory ../fixtures/both-collisions.json \
  --workdir /tmp/mdeck-gui --out /tmp/mdeck-gui-out
# -> 7 HTML pages (one per screen_state) + flow.json +
#    installer-screens-14-20.png contact sheet (Pillow if present)
python3 -m installer_app.cli flow \
  --inventory ../fixtures/clean-car.json --workdir /tmp/mdeck-gui2
```

The shell owns no decisions: every screen is `screen_state(result)`
from installer-core; a Tk/WebView/Go GUI binds the same dicts and
button actions. HTML rendering is the binding/render proof on this
headless box (no browser/display available here).
