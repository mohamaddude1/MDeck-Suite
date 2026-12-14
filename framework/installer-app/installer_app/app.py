"""Installer GUI-ready host app shell (Phase 9 Team 3).

Drives installer-core (InstallerCore + screen_state) through the
design screens 14-20 flow on a synthetic HU: inventory (14) ->
dry-run plan (15) -> backup (16) -> progress/stage+publish-local
(17) -> verify (18) -> rollback confirm + rollback (19) -> gate
refusal demo (20, wrong train, separate session).  Dry-run /
synthetic only: --apply to a real car is refused (exit 2), nothing
connects to a car.  The shell is toolkit-free: it renders each
screen_state to a self-contained HTML page (the GUI binding proof)
and, when Pillow is available, a PNG contact sheet.  A desktop GUI
(Tk/WebView/Go) binds the same screen_state dicts and button
actions; no decision logic lives in this shell.
"""
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]
                       / "installer-core"))

from installer_core.core import InstallerCore, screen_state  # noqa
from mdeck import demo, installer, writeops  # noqa: E402
from mdeck.installer import Refusal  # noqa: E402

FLOW = ["14-installer-inventory", "15-installer-dryrun",
        "16-installer-backup", "17-installer-progress",
        "18-installer-verify", "19-installer-rollback",
        "20-installer-gate"]


def run_flow(inventory_path, workdir, train="NBTevo_W20204I"):
    """Screens 14-20 end-to-end on a synthetic HU.  Returns
    {screens: [screen_state...], report...}; raises Refusal if any
    step fails or the synthetic HU does not return to pre-state."""
    workdir = Path(workdir)
    installer._check_local(workdir, workdir)
    if workdir.is_symlink() or (workdir.exists()
                                and any(workdir.iterdir())):
        raise Refusal(f"installer-app workdir {workdir} not fresh")
    inv_path = Path(inventory_path)
    if not inv_path.exists():
        raise Refusal(f"inventory {inv_path} does not exist")
    fixture = (installer.inventory_from_dir(inv_path)
               if inv_path.is_dir()
               else installer.inventory_from_json(inv_path))
    plugins, staging, backup = (workdir / "Plugins",
                               workdir / "staging",
                               workdir / "backup")
    workdir.mkdir(parents=True, exist_ok=True)
    backup.mkdir()
    demo.materialise_hu(fixture, plugins)
    pre = installer.snapshot_tree(plugins)
    core = InstallerCore()
    screens, results = [], []

    def take(result):
        results.append(result)
        state = screen_state(result)
        # Phase 9: write-feature summary rides on the plan screen so
        # the GUI shows write-capable payload + honest tier.
        if state["screen"] == "15-installer-dryrun":
            state["write_features"] = [
                {"connector": f["connector"], "feature": f["feature"],
                 "tier": f["tier"], "handback": f["handback"]}
                for f in writeops.FEATURES]
        screens.append(state)
        return result

    r = take(core.load_inventory(plugins, train=train))          # 14
    if not r.ok:
        raise Refusal(f"inventory failed: {r.summary}")
    selection = tuple(a.name for a in installer.APPS)  # 260-273 all
    r = take(core.make_plan(train, selection=selection,
                            tune_vendor_confirmed=True,
                            timestamp="P9"))                     # 15
    if not r.ok:
        raise Refusal(f"plan failed: {r.summary}")
    r = take(core.backup_preview(plugins))                       # 16
    if not r.ok:
        raise Refusal(f"backup preview failed: {r.summary}")
    r = core.stage(staging)
    if not r.ok:
        raise Refusal(f"stage failed: {r.summary}")
    verify_result = core.verify(staging)
    if not verify_result.ok:
        raise Refusal(f"staging verify failed: "
                      f"{verify_result.summary}")
    r = take(core.publish_local(staging, plugins, backup))       # 17
    if not r.ok:
        raise Refusal(f"publish-local failed: {r.summary}")
    live = sorted(p.connector for p in
                  installer.inventory_from_dir(plugins)
                  if p.kind == "mdeck")
    if live != list(range(260, 274)):
        raise Refusal(f"published connectors {live} != 260-273")
    # 18 presents the pre-publish staging verification (publish
    # moves the staging tree, so re-verifying it after would be a
    # false failure) plus the live-connector check above.
    take(verify_result)                                          # 18
    r = take(core.rollback_preview())                            # 19
    if not r.ok:
        raise Refusal(f"rollback preview failed: {r.summary}")
    r = core.rollback(staging, plugins, backup)
    if not r.ok or installer.snapshot_tree(plugins) != pre:
        raise Refusal("rollback did not restore exact pre-state")
    gate_core = InstallerCore()
    r = take(gate_core.load_inventory(plugins,
                                      train="NBTevo_Y21432J"))   # 20
    if r.ok:
        raise Refusal("wrong-train gate did not refuse")
    got = [s["screen"] for s in screens]
    if got != FLOW:
        raise Refusal(f"screen flow {got} != {FLOW}")
    return {"screens": screens, "flow": got, "live_connectors": live,
            "prestate_restored": True, "dry_run": True,
            "apply": "refused (exit 2); synthetic HU only"}


def render_html(state):
    """One self-contained HTML page per screen_state (no external
    assets, escaped throughout).  This is the render proof a GUI
    toolkit would bind; layout mirrors design 14-20 shell."""
    e = html.escape
    rail = "".join(
        f'<span class="rail {e(s["state"])}">{e(s["label"])}</span>'
        for s in state["step_rail"])
    rows = "".join(
        f'<div class="row"><b>{e(str(r.get("label", "")))}</b>'
        f'<span>{e(str(r.get("detail", "")))}</span>'
        f'<em>{e(str(r.get("state", "")))}</em></div>'
        for r in state["rows"])
    buttons = "".join(
        f'<button {"disabled" if not b["enabled"] else ""} '
        f'class="{"primary" if b["role"] == "primary" else ""}'
        f'{" focus" if b.get("default_focus") else ""}">'
        f'{e(b["label"])}</button>'
        for b in state["buttons"])
    write = ""
    if state.get("write_features"):
        items = "".join(
            f'<li>{f["connector"]} {e(f["feature"])} — '
            f'{e(f["tier"])}; hand-back: {e(f["handback"])}</li>'
            for f in state["write_features"])
        write = (f'<section class="write"><h2>Write-capable '
                 f'payload (built + mock-tested, not car-proven)'
                 f'</h2><ul>{items}</ul></section>')
    gaps = "".join(f'<li>{e(g["element"])}: {e(g["gap"])}</li>'
                   for g in state.get("gaps", []))
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{e(state['screen'])} — MDeck Installer</title>
<style>
body{{font-family:sans-serif;background:#101418;color:#e8edf2;
margin:0;padding:32px}} .chip{{background:#1d2733;padding:4px 10px;
border-radius:999px}} .rail{{margin-right:14px;opacity:.45}}
.rail.active{{opacity:1;color:#e8a33d}} .rail.done{{opacity:.8}}
.row{{display:flex;gap:16px;justify-content:space-between;
background:#171f28;padding:12px 16px;margin:8px 0;border-radius:8px}}
button{{padding:12px 20px;margin:16px 8px 0 0;border-radius:8px;
border:1px solid #3a4756;background:#1d2733;color:#e8edf2}}
button.primary{{background:#e8a33d;color:#101418}}
button.focus{{outline:2px solid #fff}} button:disabled{{opacity:.4}}
.write li,.gaps li{{margin:4px 0}} footer{{opacity:.6;margin-top:20px}}
</style></head><body>
<header><b>MDeck Suite</b> Installer
<span class="chip">{e(state['chip']['label'])}</span>
<span class="chip">Android Auto: Untouched</span></header>
<nav>{rail}</nav>
<h1>{e(state['title'] or '')}</h1><p>{e(state['subtitle'] or '')}</p>
<p>{e(state['headline'])}</p>
{rows}{write}
<div>{buttons}</div>
{f'<section class="gaps"><h2>Honest gaps</h2><ul>{gaps}</ul></section>' if gaps else ''}
<footer>{e(' '.join(state['footer_note'] or []))} ·
Dry-run / synthetic only — --apply refused.</footer>
</body></html>
"""


def render_all(flow, outdir):
    """Write HTML per screen + flow.json; PNG contact sheet when
    Pillow is available (returns png path or None, stated)."""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    written = []
    for state in flow["screens"]:
        p = outdir / f"{state['screen']}.html"
        p.write_text(render_html(state))
        written.append(str(p))
    (outdir / "flow.json").write_text(json.dumps(
        {k: flow[k] for k in ("flow", "live_connectors",
                              "prestate_restored", "dry_run",
                              "apply")}, indent=1) + "\n")
    png = None
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return written, None
    W, H = 640, 400
    sheet = Image.new("RGB", (W * 2, H * 4), (16, 20, 24))
    d = ImageDraw.Draw(sheet)
    for i, state in enumerate(flow["screens"]):
        x, y = (i % 2) * W, (i // 2) * H
        d.rectangle([x + 8, y + 8, x + W - 8, y + H - 8],
                    outline=(58, 71, 86))
        lines = [state["screen"], state["title"] or "",
                 state["subtitle"] or "", state["headline"][:72]]
        lines += [f"- {r.get('label', '')}: "
                  f"{str(r.get('detail', ''))[:52]}"
                  for r in state["rows"][:6]]
        lines += ["[ " + " ]  [ ".join(b["label"]
                                       for b in state["buttons"])
                  + " ]"]
        for j, line in enumerate(lines):
            d.text((x + 24, y + 24 + j * 26), line[:78],
                   fill=(232, 163, 61) if j == 0 else (232, 237, 242))
    png = outdir / "installer-screens-14-20.png"
    sheet.save(png)
    return written, str(png)
