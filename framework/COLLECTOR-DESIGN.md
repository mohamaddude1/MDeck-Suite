# Shared collector / gateway-lease design

Code: `mdeck/lease.py`, `mdeck/collector.py`, `mdeck/scan.py`,
`mdeck/registry.py`, `mdeck/sim.py`. Evidence: `UPSTREAM-EVIDENCE.md`.

## Lease at 127.0.0.1:42861 (wire-compatible, adopted)
- Acquire = UDP bind succeeds. Bind is the mutex; there is no server.
- Busy = bind fails → waiter sends 1-byte datagram to the holder, backs
  off (retry 300 ms upstream). One-shot scan does not queue: it reports
  "diagnostics busy, try again" (OwlDrive `gw_reserve` semantics).
- Heartbeat = holder's local poll between request groups. No wire
  heartbeat exists upstream; the poll checks for a waiting datagram and
  renews the local window while uncontended. A nudge consumed inside
  the 140 ms minimum lease is remembered, not lost (MDeck fix; upstream
  relies on waiter retry to re-nudge).
- Yield/step-aside: holder releases after minimum lease when a waiter is
  pending (500 ms lease window), and immediately on losing foreground
  (reverse/PDC/call/other screen/NBT-AAD need). TCP gateway connection
  closes before the lease is released (upstream header rule).
- Constants: lease 500, minimum 140, retry 300, yield 165 (iDriveDeck/
  OwlDrive value; CalgonDD 350 noted).

## Transport: HSFZ-only
- Direct HSFZ to ZGW TCP 6801, framing `>IH len,ctrl` + request
  `[0xF4,ecu,UDS]`, reply `[ecu,0xF4,UDS]` (QA 3B corrected Team 3's
  reversed request, verified in all three upstreams), ctrl 1
  diagnostic, 2 gateway echo ignored, 0x12 alive-check → 0x13 ack
  (OwlDrive `hsfz_core.c`). Frame cap 4096, overall reply deadline.
- No MOST/DSI tunnel in v1 (OwlDrive diagbridge 42880/42881 rejected:
  port collisions + NBT-AAD MOST audio + kombi-player fault). Gateway
  discovery (DIAGADR10/6811, `gateway-ip.txt`) is QNX-side remainder;
  host code requires an explicit host and never guesses.
- Late/mismatched-source replies are dropped and counted, never handed
  to the next ECU (OwlDrive v2.28 car-observed failure).

## Scan engine (36-ECU registry)
- Sequential per-ECU, registry order, progress + BACK-cancel, partial
  results labelled. Modes: full 36 / quick 17 primary / group / single /
  faulty-only re-scan.
- Per ECU: `3E 00` presence, `19 02 0C` headline fault read (`FF` detail,
  `AF` accepted), optional ident `22 F187/F18C/F101/F197`. Exact
  read-only allowlist enforced before every send (QA 3B: mask and DID
  sets closed, F190 VIN unsendable); 14/10/27/2E/2F/31 impossible.
  NRC 0x78 waits for the final reply, never resends.
  Note: task text said `19 02 FF`; phase-1 profile says headline `0C`,
  `FF` = labelled detail — implemented that way, both supported.
- Timeout 700 ms, retry once at 2000 ms; NRC `0x78` extends (max 5);
  NRC `0x25` = no-answer, other NRC = refused-by-unit; silence =
  "did not answer this scan", never absent/dead, never learned-skip.
- Twin DME 0x12/0x13 separate results always; KAFAS 0x5D (0x50 silent).
- No DTC text bundled; raw 6-hex + status byte. VIN never read by scan.
