# MDeck native apps — status 2026-12-19

Native NBTFoundry SDK apps (1440x540, bridge 1.20, 30 fps cap,
heartbeat before render) developed alongside this suite. Source
lives in each app's own repository; this repo carries status/docs.

| App | Catalogue beta | Current source | Notes |
| --- | --- | --- | --- |
| MDeck Gauges | 0.8.14 | 0.8.16 | Twin/single-DME dials, banks never averaged. Crash fix car-tested; 0.8.16 SaveWriter saves off main thread, car test pending, catalogue pin after car test. |
| MDeck Shift | 0.3.9 | 0.3.12 | SHIFT/LAUNCH/WARM-UP, car-data RPM primary, diag fallback. Crash fix car-tested; newer builds car test pending. |
| MDeck Engine Codes | 0.6.4 | 0.6.5 | Bridge-only 12 ECUs, fail-closed parked clear, Service beta read-only, no bundled fault catalogue. 0.6.5 car test pending. |
| MDeck MStrobe | — | 0.4.7 | Personal only, not in the catalogue. Sanitized source in its own repo; no personal logo/keys. |
| MDeck MRadar | — | personal | Personal only, not published here. |

Catalogue: Gauges 0.8.14, Shift 0.3.9 and Engine Codes 0.6.4 were
merged and released as beta (0.x) catalogue builds on 2026-12-19
(NBTFoundry/community-apps PR #24). Newer source versions above are
not catalogue builds until car-tested and submitted.

Manager contributions: diag tunnel 16 -> 64 bytes approved
(NBTFoundry/manager PR #11), awaiting a car log of a 28-byte
lighting routine via a maintainer test kit before stable release;
phone connection-mode setting (Automatic/Wi-Fi only/USB only/Off)
open as PR #16.

Excluded from every public repo: VIN/personal data, personal logo
artwork, fault catalogue, private head-unit framework libraries,
signing keys, CAFD/PSdZData and third-party payloads.
