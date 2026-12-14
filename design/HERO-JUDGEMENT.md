# Hero car judgement pack — Phase 7 (v3)

Asset: `design/hero-car.png` (1440x540), drawn programmatically in
`design/src/hero.py` (`render_car(variant=3)`, original bezier/gradient
drawing, no traced assets, no logos, no photos). Also used at launcher
panel size on 01 (night + day) and onboarding 21/25.
**Likeness: UNVERIFIED pending the maintainer.** This pack is an honest cue-by-cue
audit, not a claim that it looks like his car. It is a flat side
illustration; "almost exact" is not achievable in this medium and is
not claimed.

Supersedes the likeness notes in `hero-judgement/README.md` where they
conflict: that pack predates the Phase 5 day-band fix (its "white
stripe" note is stale; checker samples the day door band, PASS) and
the Phase 6 cue fixes below. Its contact sheets show older rounds.

## Cue-by-cue vs pre-LCI F90

| Cue | Verdict | Notes |
|---|---|---|
| Silhouette / proportions | Grand-tourer, not F90 sedan (Phase 12 audit C) | Very long rear overhang, short front deck, cabin set too far forward; wheelbase 578/952 ≈ 61% of drawn length. Earlier 'long hood, short deck / front overhang long' wording was the opposite of the render and is withdrawn. |
| Headlights | Stylized, directionally right | Swept wedge + eyebrow + twin hexagonal DRL outlines = pre-LCI signature, not LCI slim lamps. But the lamp is too long (rear tip over the arch), hexagons float as glyphs, no lens depth. At launcher size it reads as "twin-hex DRL", nothing more. |
| Kidney grille | Wrong geometry, deliberate glyph | Two foreshortened slivers with double slats are visible in pure side profile, which a real side view would barely show. Reads as a BMW cue at small size; at hero size it looks like nostrils on the flank. Removing it makes the nose anonymous — the maintainer's call. |
| Front bumper / intake | Boxy | One large black trapezoid + fin + splitter line. No M side-intake shaping, no lower lip detail. Weakest front cue after the kidney. |
| Mirrors | Approximate | Angular cap on a stalk at the A-pillar base; shape is generic-M, stalk reads as a black wedge, mirror sits slightly low/floating. |
| Side gill | Present, oversized | Black vent + chrome spear ahead of the front arch (Phase 6: shrunk). Still reads as a badge more than a vent. |
| Wheels | Generic, improved | Double-5-spoke, drilled disc, blue caliper. Phase 6 enlarged the rim vs tyre (was balloon-sidewall). Still not the maintainer's S101SC or stock wheels, spokes too thin/bright, same caliper orientation both axles, arch gap illustrative. |
| Glasshouse / Hofmeister | Sail-like | Thick C-pillar with forward hook is drawn, but rear glass is a long triangle and the hook is a white arc inside the glass. Cabin reads taller/rounder than the real car; front door much longer than rear door. |
| Taillight | Red bar only | Phase 6 shortened it (was reaching toward the rear wheel). No L-shape internals, sits high. |
| Exhaust | Two tips drawn | Round near-side pair only; quad layout can't be verified from a pure side profile and is not claimed. |
| Shark fin | Fixed Phase 6 | Was mid-roof; moved to rear of roof. Still a plain triangle. |
| Colour / stance | Unknown | Generic dark blue-grey; the maintainer's car colour, ride height and wheel fitment are not matched and were not assumed. |
| Badges | Absent by design | No roundel/badges (no-BMW-logos rule). A photo would have them. |

Phase 6 changes to `hero.py` (only clearly-wrong cues): round exhaust
tips, shark fin to rear of roof, larger rim/tyre ratio, shorter
taillight, smaller side gill. Regenerated: `hero-car.png`,
01-launcher (night + day), 21-onboard-welcome, 25-onboard-done.
Screenshot-reviewed after regen; day door band still PASS
(day (63,82,104) vs night (59,78,100)).

## What "almost exact" would need

1. **the maintainer's own side photo** (best route): level, full-car side
   profile, plain background, wheels straight. Then cutout/grade to
   sit on night + day panels; plate cropped/blurred before any
   sharing. Exact colour/wheels/stance, but photographic — will clash
   with the flat UI unless treated (duotone/line overlay), which
   trades exactness back away. Personal use: his photo, his car;
   public distribution still carries car-design/trademark likeness
   questions.
2. **Licensed 3D model render**: licence must explicitly allow
   embedding renders in a distributed app; ship pixels, never the
   model; keep licence + receipt. Cost unknown until a model is
   chosen — no price claimed.
3. **Accept stylized v2**: zero cost/licence risk, consistent with the
   simple modern UI, works night + day. Downside: illustration, not
   his exact car.

Recommendation unchanged: ship stylized for v1; if the maintainer wants his exact
car on the home screen, route 1 beats route 2. **Decision pending
the maintainer; likeness UNVERIFIED until he judges it against his car.**

## Phase 7 final pass (v3, adopted)

One more judgement round vs pre-LCI F90 proportions, v2 vs v3
side-by-side at full size and launcher size (584px). Only clearly
wrong cues changed; silhouette, wheelbase (~61%), stance, colour
and wheels untouched:

- **Door ratio**: B-pillar/shut moved x486 -> x510; front:rear door
  206:128 (1.6x, coupe-like) -> 182:152, closer to the real sedan.
  Handles moved with it.
- **C-pillar / rear glass**: glass rear edge x300 -> x324, pillar
  thicker, rear glass shorter; Hofmeister hook retained. Cabin
  reads less sail-like, still taller/rounder than the real car.
- **Headlight**: wedge rear tip x796 -> x822 (no longer reaching
  over the arch), hex DRLs smaller and inside the housing.
  Still glyphs, no lens depth.
- **Kidney**: smaller and dimmer sliver pair; still a deliberate
  side-profile glyph a real side view would barely show.

Verdict: v3 is better on proportions and calmer at the nose at both
sizes, no worse anywhere, so v3 is the default (`variant=3`; v2
preserved in `hero-judgement/` contact sheets and rounds).
Regenerated: hero-car.png (md5 d18b1203ea7f86e8d774a02226c47ba5),
01-launcher (night + day), 21-onboard-welcome, 25-onboard-done;
day door band still PASS (day (65,84,106) vs night (61,80,102)).
**Honest limit unchanged: stylized illustration, not photo-exact,
likeness UNVERIFIED pending the maintainer.** Almost-exact still needs his own
side photo or licensed 3D artwork (routes above); recommendation
unchanged: ship stylized v3, own-photo route if he wants his exact
car.

## Phase 12 fix2 note (audit C C12-07)

Judgement-pack wording corrected against the actual render
(silhouette row above): the drawing is a stylized grand-tourer
profile, not the maintainer's exact pre-LCI F90, likeness UNVERIFIED, the maintainer
judges. What actually ships is neither this hero nor his car:
the bundle extras-usb/mtools-picture.png and MStrobe's upstream
M5 Competition picture are the car pictures in the bundle; do
not present any of the three as his exact car.
