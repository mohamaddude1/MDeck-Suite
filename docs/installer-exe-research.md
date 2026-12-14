# Upstream EXE installers — research for an MDeck installer

Static research only, 2026-12-14. Sources: the three clones under
`~/workspace/id6-f90-suite/repos/` (cited as `repo/path:line`) and public
GitHub/docs for Sq00ky NBT-AAD / NBTApps (URLs cited). **No executable in
`inputs/` was run, and no SSH credential value is reproduced anywhere in this
document** — credential *handling* only.

## 0. Lineage — these are not three independent designs

| Installer | Clone | Form | Licence of installer code |
|---|---|---|---|
| CalgonDD Custom-ID6-Apps | `Custom-ID6-Apps/source/` (Go) | Single Windows x64 `.exe`, WebView2 window, payload `go:embed`ed | MIT (`Custom-ID6-Apps/LICENSE:1-5`, `source/LICENSE:1-8`) |
| iDriveDeck (inotbarnacle) | `iDriveDeck/source/tools/desktop-installer/` (Go) | Windows x64+ARM64 `.exe` / universal macOS `.app`, opens local page in default browser, payload `go:embed`ed | MIT (`iDriveDeck/source/LICENSE:1-3`); note: no licence file at repo root, only under `source/` |
| OwlDrive (DDS Performance) | `dds-owldrive-mg1/installer/` (Python) | PyInstaller `--onefile` console exe + **external `apps/` folder beside it**, opens local page in browser | MIT (`dds-owldrive-mg1/LICENSE:1-3`) |
| NBT-AAD (Sq00ky/nanaisu) + NBTApps (tom-pryor) | public GitHub only | No upstream desktop exe: manual USB/SSH, third-party SSH-unlock tools, or phone + on-car agent | PolyForm Noncommercial 1.0.0 (NBT-AAD); PolyForm **Strict** 1.0.0 (NBTApps) — see §5 |

CalgonDD and iDriveDeck share an ancestor: near-identical `enet.go`,
`install.go`, `profiles.go`, the same 26-entry framework-profile list, the
same transaction/lock design, and each credits the other
(`Custom-ID6-Apps/source/LICENSE:4-8`;
`iDriveDeck/source/third-party/CalgonDD-Custom-ID6-Apps-LICENSE.txt`, copied
into releases by `desktop-installer/build-release.sh:31`). OwlDrive's
installer is its own code, but its framework-profile JSON is the same upstream
list (`installer/car_install.py:166-172` calls it "Upstream's list"), and its
notices credit ID6 Apps MIT code elsewhere in the project
(`THIRD-PARTY-NOTICES.md:5-11`, "the installer are our own").

Common ground all three: **none of them enables SSH.** Temporary root SSH is
obtained first with an external tool (Bavarian SSH Client is the one all three
name), and it dies at head-unit reboot
(`Custom-ID6-Apps/docs/CONNECT_AND_INSTALL.md:14,34-37`;
`iDriveDeck/Installer.md:5-9`; `dds-owldrive-mg1/INSTALL.md:14-15`). None uses
SFTP/SCP — the head unit has neither; files move as SSH exec stdin/stdout
(`cat > path` / `cat path`), verified byte-for-byte by readback. All install
into the same plugin tree and register the same way (§1.4).

---

## 1. CalgonDD — `ID6 App Installer.exe` (Go + WebView2)

### 1.1 ENET discovery / IP
- Enumerates local interfaces, keeps only usable link-local `169.254.x.x`
  addresses (rejects third octet 0/255); no such adapter = hard error
  (`source/enet.go:26-48`).
- Per local address, UDP broadcast to `169.254.255.255:6811` with a 6-byte
  HSFZ identification frame, 1.8 s deadline; replies are classified by a
  `DIAGADR(10|62|63)` tag in the payload — `10` = diagnostic gateway,
  `62/63` = head unit (`source/enet.go:84-130`).
- Head-unit IP is then confirmed from the gateway itself: HSFZ/UDS over TCP
  **6801**, ReadDataByIdentifier `0x172a` to ECU `0x63`, with alive-check
  (`0x12`/`0x13`) handling (`source/enet.go:155-223`). Fallback: if exactly
  one gateway and one head replied, pair them (`enet.go:57-59`).
- Every TCP dial (SSH 22, gateway 6801) is pinned to the chosen local
  link-local source address and re-checked after connect, so traffic cannot
  leak onto Wi-Fi/WSL/Hyper-V adapters (`enet.go:132-153`).
- Manual IP entry always available; docs warn the main processor is usually
  `169.254.199.119` and `169.254.199.99` is the J5 co-processor
  (`docs/CONNECT_AND_INSTALL.md:44-47`). The installer also *detects* the J5
  after login (`uname` contains `hu-jacinto`/`J5_Evo`) and refuses every
  action except diagnostics before touching anything
  (`source/install.go:1041-1057`).

### 1.2 SSH credentials
- **User-entered** root password (from their SSH-unlock tool); empty password
  is refused, nothing is baked in (`source/install.go:935-950`). User is
  `root`, port 22 (`install.go:937,960`).
- Legacy algorithms explicitly re-enabled for the old QNX sshd:
  `diffie-hellman-group14-sha1/group1-sha1`, `aes128/256-cbc`, `3des-cbc`,
  `hmac-sha1(-96)`, host keys `ssh-rsa`/`ssh-dss` (`install.go:938-944`).
- **Host-key TOFU with a real trust step:** first connect runs with no auth
  and an empty expected fingerprint, captures `FingerprintSHA256`, and the UI
  makes the user press Trust; a *changed* key later is a hard stop with
  different wording, and auth/host-key failures are never retried while
  transient network failures retry up to 4×/20 s handshake
  (`install.go:859-971`, `vehicle_actions.go:401-416`).
- Optional "remember": password stored only as Windows **DPAPI**
  (`CryptProtectData`, current-user scope) base64 in
  `%AppData%\ID6AppInstaller\connection.json` (dir `0700`, file `0600`);
  unticking actively erases it; undecryptable-on-another-machine silently
  drops just the password (`source/persist.go:10-15,33-71,94-125`,
  `source/dpapi.go:8-19`). This is the best credential handling of the three.

### 1.3 Payload embedding
- `//go:embed payload` + `//go:embed web` + `//go:embed
  installer-profiles.json` (`install.go:23-26`, `main.go:14-15`,
  `profiles.go:13-14`). One exe, nothing beside it.
- `payload/` in the clone is only a README ("Generated locally") — payload is
  staged at build time by `tools/stage_payload.py`, which verifies ARM ELF
  type, manifest name/connector, image/text DB parameters, accent-map
  SHA-256s, and rejects stale files that would otherwise ship inside the
  embed (`tools/stage_payload.py:148-268`). Release build re-runs
  `stage_payload.py --check` first (`tools/build_release.py:16`).
- At install time the embedded set is allow-listed per app: exactly
  `<App>.manifest/.xml/_ALL_Images.zip/_ALL_Texts.zip/lib<App>.so/<worker>`
  plus declared `extras`, count-checked (`7+len(extras)` incl. generated
  `gateway-ip.txt`); any unexpected embedded file aborts
  (`install.go:1586-1611`).
- Variants are swapped from embedded subfolders (MStrobe car pictures,
  MHDLive V2 look) and the DescFile XML is rescaled in memory for the panel
  (`install.go:1439-1483,1604-1606`).

### 1.4 Plugin layout, DescFile, connector registration
- Live root: `/var/opt/hmi/data/ID5`, plugins at
  `/var/opt/hmi/data/ID5/Plugins/<App>/` (`install.go:28-35,1578-1579`).
  `Plugins/` is created if absent; ID5 itself must already be writable
  (`install.go:38-43,1543-1548`). An opt-in tick box remounts read-write,
  trying `/var/opt/hmi/data/ID5`, `…/data`, `…/hmi`, `/var/opt`, `/var` —
  never silently (`install.go:45-86`).
- Registration is purely by folder + manifest: `<App>.manifest` declares
  `config/dependencies/pluginAppConnector` (`type Etch`, numeric `id`,
  `asyncCallbacks`) and `parameters/DescFile = {pluginDir}/<App>.xml` plus
  `ImageDBFile`/`TextDBFile` (generated manifests, e.g.
  `native/tools/make_mservice.py:333-336`,
  `native/tools/make_drive_apps.py:26-32`). No registry file is edited;
  iDrive discovers `Plugins/*/​*.manifest` at start.
- Connector ids are hard-coded per app in the installer table (e.g. MBoost
  224, MShift 226, MApps 249, BM3 251, MGFlasher 252, MCodes 105) and
  cross-checked against the staged manifest at build time
  (`install.go:1182-1225`, `tools/stage_payload.py:181-196`).
- Before installing, **every** existing `Plugins/**/*.manifest` on the car is
  read and parsed; a connector clash with a different app/path refuses the
  install (`install.go:1285-1318`). Symlinked or manifest-less non-empty
  plugin paths are refused, never deleted (`install.go:1705-1725`).
- Each plugin folder also gets `gateway-ip.txt` (the discovered gateway) so
  workers can reach diagnostics after the cable is gone
  (`install.go:1590`). Workers/`-qnx` extras are `chmod 755`
  (`install.go:1629-1636`); app state/settings live as loose files in
  `/var/opt/hmi/data/ID5/` outside the plugin folder so reinstalls keep them
  (`install.go:2030-2063`).

### 1.5 Framework-pair selection
- Reads `/opt/sys/etc/nbt_version.txt`, requires the user-entered `NBTevo_…`
  code to match it if readable, requires `QNX 6.5.0 … armle`, then SHA-256s
  **both** `/opt/hmi/ID5/lib/libAppFramework.A.so` and
  `libCoreFramework.A.so` over SSH (`install.go:1059-1099`).
- Accepted only if the exact pair matches a non-`capture_only` entry in the
  embedded `installer-profiles.json` (26 profiles, 1 capture-only) —
  firmware *label* is irrelevant if the pair matches; capture-only,
  mismatched, and unknown pairs each get a distinct refusal, install
  disabled (`profiles.go:3-46`, `install.go:1100-1115`). Strictest gate of
  the three. Panel size is read via `LayerManagerControl` and a manual
  resolution that disagrees with the car is refused (`install.go:1116-1145`);
  gateway must answer on 6801 and report the same head-unit IP
  (`install.go:1151-1163`).

### 1.6 Backup / rollback / uninstall
- Transactional rename design. A lock directory
  `/var/opt/hmi/data/ID5/AppInstaller-install-lock` (`mkdir` = atomic claim)
  is held through staging, publication, and readback (`install.go:30,1363-1376,1514-1542`).
- Each run stages into `AppInstaller-Backup-<16 hex>/new-<App>` on the car,
  uploads via `cat >` with `set -C`, readback-verifies every staged file,
  then publishes in **one QNX shell script over stdin**: live folder →
  `old-<App>`, staged → live, manifest+worker-executable check; a `trap`
  rolls everything back (including displaced MApps/tune apps) on any failure
  or signal, and keeps lock+backups if rollback itself fails
  (`install.go:1552-1671,1845-1946`). Published files are read back again
  byte-for-byte (`install.go:1645-1653`).
- A small QNX helper (`appinstaller-fileops`, embedded, `chmod 700`,
  self-checked) does the atomic moves/unlock (`install.go:1727-1747`).
- Interrupted installs are classified (`staged-only` vs needs-review) by
  inspecting transaction markers; only provably-staged-only locks can be
  cleared from the UI (`install.go:1749-1843`).
- Previous versions stay on-car as `old-<App>`; retention prunes only the
  superseded backup of the same app, only for completed transactions
  (`install.go:1386-1416`). Backups can be deleted from the UI, refused
  while a lock exists (`install.go:773-807`).
- Uninstall = same transaction in reverse: folders (and per-app stray state
  files) are *moved* into a fresh backup transaction, nothing deleted; it
  works even with a stale lock, which is preserved as `stale-lock` inside
  the backup (`install.go:1948-2011`). There is no one-click "restore
  backup" — recovery is manual from the named transaction folder.

### 1.7 UI flow
WebView2 window (1360×860, min 480×600) serving embedded HTML from a loopback
HTTP server on an ephemeral port (`main.go:21-92`). Numbered cards:
1 Connect over ENET (Find car → gateway/head IPs, password, resolution,
Connect → fingerprint Trust, Check compatibility, tick apps, Install),
2 status, 3 Uninstall, 4 Diagnostics (pull logs/framework hashes/crash dumps
to Desktop) (`docs/CONNECT_AND_INSTALL.md:39-82`,
`source/web/index.html:104-143`). Restart iDrive is offered after success via
`/opt/car/bin/OnOffDSICommander appreset`, refused while any installer lock
(including iDriveDeck's) is present (`restart_idrive.go:15-61`). Update =
install over the top, no uninstall first (`CONNECT_AND_INSTALL.md:58`).

### 1.8 Signing / SmartScreen
No Authenticode step anywhere: release = `GOOS=windows GOARCH=amd64
CGO_ENABLED=0 go build -mod=vendor -trimpath -ldflags "-s -w -H windowsgui"`
plus a `winres` manifest (icon, `as invoker`, no auto-elevate, per-monitor
DPI) compiled into `rsrc_windows_amd64.syso`; shipped as
`ID6-App-Installer-Windows-x64.zip` containing exe + `LICENSE` +
`third-party/` notices, with `SHA256SUMS.json` covering payload files, exe,
and zip (`tools/build_release.py:16-38`, `winres/winres.json:1-28`,
`docs/BUILD.md:118-128`). Expect SmartScreen "unknown publisher" on first
run; the user guide doesn't mention it (a gap MDeck should not copy).

### 1.9 Licence / reuse
MIT for the installer and apps, with layered copyright (CalgonDD, ID6 Apps
contributors, cauliflowermossgrape, translator) — reuse allowed including
commercially, keep notices (`LICENSE:1-5`). **Carve-outs inside the payload:**
the AirPlay receiver is a separate GPL-3 program (source zip in
`third-party/`, `docs/BUILD.md:100-106`, `install.go:1202-1207`) — bundling
that binary brings GPL-3 obligations for that component; NBT-AAD notices in
`third-party/` are PolyForm Noncommercial (see §5) and only relevant if
NBT-AAD itself is bundled. Go deps (x/crypto, x/sys, go-webview2,
go-winloader) ship their licences in `third-party/` (`go.mod:5-11`).

---

## 2. iDriveDeck — `ID6AppsInstaller.exe` / macOS app (Go, browser UI)

### 2.1 ENET discovery / IP
Same HSFZ broadcast (`169.254.255.255:6811`, `DIAGADR10|62|63`) and DID
`0x172a` over TCP 6801 as CalgonDD (`desktop-installer/enet.go:114-265`),
plus three additions:
- `findHead` probes candidate head IPs on TCP 22 and, if discovery fails,
  tries the standard pair `169.254.199.119` / `169.254.199.99`, then a
  batched scan of link-local candidates (48 at a time, 450 ms)
  (`enet.go:266-354`). A Wi-Fi ENET adapter mode relaxes the link-local-only
  rule to private addresses (`enet.go:26-67`, `easy.go:147-164`).
- Gateway defaults to `169.254.21.3` if left blank (`easy.go:263-269`), and a
  gateway that doesn't answer is a **warning, not a refusal**
  (`install.go:256-274`) — opposite choice to CalgonDD.
- EntryNav2 mode requires a manually entered head IP (`easy.go:90-94`).

### 2.2 SSH credentials
- NBT Evo: a **built-in default root password** compiled into the exe (value
  deliberately not reproduced here); the user never types it
  (`install.go:70-76`, `Installer.md:14` "The installer uses the default SSH
  password"). Convenient, but it means the credential ships to anyone who
  downloads the exe and cannot be rotated per car.
- EntryNav2: user-supplied password, and legacy SSH algorithms are *not*
  forced (`install.go:66-72`).
- Same legacy algorithm set and same fingerprint-trust flow as CalgonDD for
  NBT Evo (`install.go:55-96`, `easy.go:167-170`), but no retry wrapper and
  no credential persistence at all (nothing saved between runs).

### 2.3 Payload embedding
- `//go:embed payload` + embedded `index.html` + embedded profiles
  (`install.go:22-23`, `main.go:21-22`, `profiles.go:8-9`). `payload/` is
  absent from the clone; `stage-payload.py` builds it from the repo's
  `packages/*.zip`, verifying each file against the zip's `SHA256SUMS`,
  generating per-panel layout variants (`payload/layouts/<W>x<H>/`), copying
  EntryNav2 tars with digest checks, the `gaugedeck-fileops` helper, and
  `installer-profiles.json` (`stage-payload.py:135-236`,
  `desktop-installer/README.md:3-18`).
- Install-time allow-list is tighter than CalgonDD's: exactly
  manifest+xml+`lib<App>.so`+executables (+images zip if present, +library
  extras), missing/empty required file aborts, modes 0644/0755 applied
  during transfer (`install.go:527-585`). XML/images are fitted to the panel
  in memory (prebuilt layout, else rescale) (`install.go:549-561`,
  `layout.go`).
- **Download-on-demand exceptions** (not embedded): CarPlay Advanced and the
  NBT-AAD `.nbtpkg` are fetched from pinned GitHub release URLs and verified
  against hard-coded SHA-256 before use (`carplay.go:16-36`,
  `projection.go:14-37`; §5.3).

### 2.4 Plugin layout, DescFile, connector registration
Identical model: `/var/opt/hmi/data/ID5/Plugins/<App>/`, manifest-declared
Etch connector + `{pluginDir}/<App>.xml` DescFile, `gateway-ip.txt` in each
folder (`install.go:25-29,523-531`). Connector table covers standard menus
(100–123, 217/218, 243/244), full-screen set (229–248) and retired menus
(`install.go:283-329`). Clash check reads all on-car manifests like
CalgonDD, but additionally allows clashes with menus the same transaction is
retiring/replacing (`install.go:388-431`, `easy.go:227-242`). Full-screen
install backs up and retires the whole previous managed menu set
(`install.go:331-355`, `Installer.md:33-41`). EntryNav2 is a different tree:
`/opt/hmi/data/ro/Plugins/<dir>/` with a `.installed-by-entrynav-apps`
marker and its own `setup.sh` inside each archive (`entrynav.go:100-108,185-222`).

### 2.5 Framework-pair selection
Same pair-hash mechanism and same 26-profile list, but the gate is
**permissive**: an unapproved pair still installs as "early beta" with a
warning (`install.go:209-276`, `profiles.go:32-41`), except the full-screen
set, which is pinned to one profile (`NBTevo_N18032I`) (`easy.go:239-257`).
Firmware label is optional (detected from `/opt/sys/etc/nbt_version.txt`,
mismatch with a typed label still refused) (`install.go:172-203`). Panel
falls back to an 800×480 compact layout if undetected (`install.go:243-246`).
EntryNav2 selects an exact framework-matched archive from bundled
`profiles.json`, else a reference beta build, each archive self-checking
platform/storage/connector/loader deps (`entrynav.go:54-95,132-175`).

### 2.6 Backup / rollback / uninstall
Same transactional core as CalgonDD (lock `GaugeDeck-install-lock`,
`GaugeDeck-<16 hex>` transaction folder, staged `new-<App>`, one-shell
publication with trap rollback, fileops helper, staged-only lock recovery)
(`install.go:27,464-601,674-896`). Differences: uninstall first verifies each
folder's manifest name+connector matches this installer before moving it
(foreign folders are refused, empty folders are backed up as-is)
(`install.go:603-672`); restore is manual from the reported backup path
(`Installer.md:22-28,58-63`). EntryNav2 backs up the previous folder to
`/var/local/data/EntryNavApps/install-<nonce>` before running the archive's
`setup.sh` (`entrynav.go:185-222`).

### 2.7 UI flow
No native window: loopback HTTP server on `127.0.0.1:0` under a random
24-byte hex path prefix, Host/Origin/Content-Type checks, strict CSP,
single-operation mutex, 2 KB request cap; opens the system browser
(`main.go:24-104`). This is the strongest local-UI hardening of the three.
Flow: pick head unit (NBT Evo / full-screen / EntryNav2) → adapter/IP →
menus + tuning suite choice → Check compatibility (fingerprint trust) →
Install → restart iDrive (`Installer.md:11-20`). Also hosts the projection
routes (CarPlay Advanced, wired CarPlay, NBT-AAD via NBTApps agent).

### 2.8 Signing / SmartScreen
Windows exes unsigned (x64 + ARM64, `-trimpath`, `CGO_ENABLED=0`); macOS
universal binary is **ad-hoc** signed (`codesign --sign -`) and verified —
enough to run, not notarized (`build-release.sh:12-41`,
`desktop-installer/README.md:16-18`). Ships as zips with quick-start README
and a `Licenses/` folder (incl. NBT-AAD/CarPlayDeck PolyForm notices for the
download-on-demand routes). No SmartScreen guidance in `Installer.md`.

### 2.9 Licence / reuse
MIT (`source/LICENSE:1-3`, ID6 Apps contributors) — installer code reusable
with notice. Bundled/downloaded third parties keep their terms: CalgonDD MIT
notice, idrive7-apps MIT (`source/third-party/`), and the PolyForm
Noncommercial CarPlayDeck/NBT-AAD components, which are *downloaded at
runtime from upstream* rather than embedded — a deliberate licence-boundary
pattern worth copying (`Licenses/CarPlayDeck-NOTICE.txt`,
`Licenses/NBT-AAD-NOTICE.txt`, `carplay.go:16`, `projection.go:16`).

---

## 3. OwlDrive — `OwlDriveInstaller.exe` (Python + PyInstaller)

### 3.1 ENET discovery / IP
**No discovery at all.** Head IP defaults to `169.254.199.99` — the J5 node —
and the installer works *through* it via Qnet paths
(`/net/hu-omap/fs/sda1/opt/hmi/data/ID5/Plugins`,
`/net/hu-omap/fs/sda0/opt/hmi/ID5/lib`); if `uname` shows it actually landed
on the main node, it switches to local paths (`installer/car_install.py:35-42,154-186`).
The one networking trick it does have: binding the SSH socket's source to
each local `169.254.x.x` address in turn until one connects (multi-adapter
Windows routing fix) (`car_install.py:50-101`). Gateway is `"auto"` — apps
find it themselves; `gateway-ip.txt` is only rewritten if pinned
(`car_install.py:37,751-752`). No gateway reachability check, no 6801/6811
traffic.

### 3.2 SSH credentials
- Built-in default root password in source (value not reproduced here),
  overridable via `--password`/connection settings; one paramiko login for
  the whole run (`car_install.py:4-10,35-39,111-145,571`).
- **No host-key verification**: `AutoAddPolicy()` accepts any key silently
  (`car_install.py:125-130`). Weakest of the three; also no legacy-algorithm
  pinning (error message anticipates handshake failures,
  `car_install.py:131-134`). Pinned old paramiko/cryptography
  (`paramiko==2.8.1`, `cryptography==41.0.2`) presumably for the legacy sshd
  (`INSTALL.md:86`, `installer/build_package.py:32`).

### 3.3 Payload embedding
- **Not embedded.** PyInstaller `--onefile --console` bundles only the page,
  `apps.json`, `versions.json`, `framework_profiles.json`, and the installer
  core; the apps themselves ship as an external `apps/<App>/` folder that
  must stay beside the exe, and `backups/` is created beside it too
  (`build_package.py:5-14,157-175`, `deck_installer.py:32-43`,
  `INSTALL.md:24-38`). Upside: payload inspectable/swappable; downside: exe
  alone is useless and folder can be separated/corrupted.
- App folder contents are whatever files are present (manifest, xml,
  `lib<App>.so`, images zip, `diagbridge`/`fsrender` helpers,
  `gateway-ip.txt`); installer adds a `VERSION` stamp and `screen.txt` for
  full-screen apps (`car_install.py:262-266,746-765`). No build-time
  allow-list/ELF/manifest verification comparable to the Go installers.

### 3.4 Plugin layout, DescFile, connector registration
Same tree and manifest model (sample: `apps/SportOwl/SportOwl.manifest` —
Etch id, `DescFile {pluginDir}/SportOwl.xml`, `ImageDBFile`), reached via
the Qnet or local path above. Unique feature: **connector slot is
user-reassignable at install time** — the installer rewrites the single Etch
`<id>` in the manifest bytes (range 100–999, exactly-one-tag enforced) so
two apps that would clash can coexist (`car_install.py:388-411,678-713,749-750`).
Inventory reads every plugin folder's `VERSION` + manifest id, distinguishing
"ours, stamped" from foreign apps (`car_install.py:419-437`); clashes block
install unless `--allow-conflict` (`car_install.py:705-730`).

### 3.5 Framework-pair selection
Gate reads both framework libs (Qnet path, with an iStep-repository fallback
path), SHA-256s them, and compares against (a) the exact pair the apps were
built/tested on — pass; (b) another known pair from the upstream 26-profile
list — refused unless user explicitly allows early beta; (c) unknown —
refused unless `--skip-gate` (`car_install.py:154-172,189-251`). Also gates
QNX 6.5.0 ARM and wide panels only (1280×480/1440×540/1920×720)
(`car_install.py:160,195-197,246-250`). Middle strictness: one blessed pair
by default, informed override available.

### 3.6 Backup / rollback / uninstall
- **No transaction, no lock, no rollback.** Install is in-place per app:
  `rm -rf Plugins/<App>` then `mkdir` and upload each file with readback
  verify; a failure mid-app leaves that app missing/half-written (previous
  apps in the list already replaced) (`car_install.py:736-774`).
- Compensation is **PC-side backup**: before removing/replacing a *foreign*
  (unstamped) app, the whole folder is downloaded to
  `backups/<timestamp>/<App>/` with size verification and a
  `.deck-backup.json` recording executable files; failure to back up aborts
  before deletion (`car_install.py:440-481,543-559,739-742`). Own stamped
  builds are deleted without backup (reinstallable). Restore puts a saved
  folder back byte-for-byte with slot-clash check and exec-bit restoration
  (`car_install.py:498-541`) — the only true one-click restore of the three.
- Settings files are carried across same-name replacement
  (`car_install.py:282-296,766`); archived own apps are auto-removed;
  `--dry-run` prints the full plan writing nothing
  (`car_install.py:269-280,720-728`). Uninstall = remove selected folders
  (with the same backup rule) via the page's Keep/Remove list
  (`INSTALL.md:47-66`).

### 3.7 UI flow
Console window + browser page on `127.0.0.1:<ephemeral>` guarded by a
`secrets.token_urlsafe(18)` token (query + `X-Token` header, Host check)
(`deck_installer.py:49,274-362`). Six numbered steps: 1 Check car
(read-only) → 2 On the head unit now (Keep/Remove per folder, incl.
foreign) → 3 Choose apps (slot clash shown, slot editable) → 4 Confirm
(exact install/replace/remove/keep list, "Yes, do it") → 5 Saved copies
(restore) → 6 After install (`installer/index.html:93-139`,
`INSTALL.md:42-76`). Nothing changes until step 4 — the clearest consent
flow of the three. `--demo` runs the whole page against a simulated head
unit (`deck_installer.py:79-158`, `INSTALL.md:106-107`). The page core is a
thin wrapper that builds argv for `car_install.py` and streams its log
(`deck_installer.py:209-272`).

### 3.8 Signing / SmartScreen
Unsigned, and the docs say so plainly: "Windows may show 'Windows protected
your PC', because the program is not signed. Choose More info, then Run
anyway. Some virus scanners are also suspicious of self-contained programs
like this one" (`INSTALL.md:40-41`); same honesty for macOS Gatekeeper
(`build_package.py:81-83`). PyInstaller onefile + console window is the most
AV-flag-prone packaging of the three.

### 3.9 Licence / reuse
MIT (`LICENSE:1-3`, DDS Performance) including the installer
(`THIRD-PARTY-NOTICES.md:11` "the installer are our own"); ID6 Apps MIT
notice for adapted car-side code, Barlow Condensed OFL-1.1 for the font
(`THIRD-PARTY-NOTICES.md:5-47`). Paramiko/cryptography/PyInstaller licences
are **not** documented in the clone — verify and ship notices before
redistributing a PyInstaller build of anything derived from it.

---

## 4. Side-by-side

| Dimension | CalgonDD | iDriveDeck | OwlDrive |
|---|---|---|---|
| Stack | Go, WebView2 window | Go, browser page | Python/PyInstaller, browser page + console |
| Payload | `go:embed`, allow-listed | `go:embed`, allow-listed; 2 pinned downloads | External `apps/` folder |
| Discovery | HSFZ bcast 6811 + DID 0x172a/6801 | Same + port-22 probe/scan, Wi-Fi mode | None; fixed `.99` via Qnet |
| SSH node | Main `.119`, J5 refused | Main (`.119`/`.99` pair tolerated) | J5 `.99`, Qnet to hu-omap |
| Password | User-entered; DPAPI remember | Built-in default (NBT); user (EntryNav) | Built-in default, overridable |
| Host key | TOFU trust + changed-key stop | TOFU trust | `AutoAddPolicy` (none) |
| Framework gate | Approved pair only | Any pair (beta warning); FS pinned | Built pair; known pair w/ opt-in; `--skip-gate` |
| Connector clash | Refuse | Refuse unless retiring | Refuse; **slot rewritable** |
| Atomicity | Lock + staged rename txn + trap rollback | Same | In-place `rm -rf`; PC backup of foreign apps |
| Restore | Manual from on-car backup | Manual from on-car backup | One-click from PC `backups/` |
| Local UI hardening | Loopback, ephemeral port | Random path prefix, Origin/CSP/mutex | Token + Host check |
| Signing | None; zip + SHA256SUMS | None (Win); ad-hoc (mac) | None; docs warn re SmartScreen |
| Licence | MIT (+GPL-3 AirPlay part) | MIT (+PolyForm downloads) | MIT |

---

## 5. Sq00ky NBT-AAD / NBTApps route (public sources only)

There is **no official NBT-AAD desktop exe**. Three routes exist:

### 5.1 Manual / self-service (upstream-documented)
- SSH is enabled by third-party tools (Bavarian SSH Client; TurboCode proxy
  discovers the head-unit IP and forwards `127.0.0.1:6969 → 169.254.199.119:22`);
  payload arrives on a FAT32/exFAT USB stick, not over SSH
  (https://github.com/Sq00ky/Supra-iDrive6-Android-Auto/blob/main/install.md).
- Login is `root` with a password published in that guide (not reproduced
  here), legacy `ssh-dss`/`hmac-sha1` options required; then
  `mount -o remount rw /net/hu-omap/fs/sda0`, `on -f /net/hu-omap/ /bin/sh`
  (same guide). Note the different plugin tree: daemon in `/opt/aa/`
  (`nbt-aad`, `kombi-player`, `nbt-aad.env`), plugin in
  **`/opt/hmi/ID5/data/ro/Plugins/NbtAad/`** (system partition, read-only at
  boot) with the usual five files (`libNbtAad.so`, `NbtAad.manifest`,
  `NbtAad.xml`, texts/images zips), plus a packet-filter rule via `pf_aa` /
  `nbt-aad --pf-install` (same guide). This `data/ro/Plugins` tree is
  distinct from the writable `/var/opt/hmi/data/ID5/Plugins` the three
  installers above use — MDeck must not conflate them.
- The newer G30 script in the same guide is the model manual transaction:
  stage + `diff -q` verify, back up daemon/player/plugin/env to
  `/opt/aa/g30-backup-<pid>`, rename (never overwrite) the loaded plugin
  dir, `trap` restores read-only mount, documented rollback (same URL).
- No framework-pair gate: firmware is logged, not rejected; compatibility is
  a documented list (same URL; requirements.md linked from README
  https://github.com/Sq00ky/Supra-iDrive6-Android-Auto).

### 5.2 NBTApps (tom-pryor) — phone + on-car agent
- Bootstrap once from a root shell (USB stick or `cat`-over-SSH; head unit
  has no scp/sftp; ~7 logins can trip an SSH lockout): agent payload
  (`hu_install.sh`, `nbtagent`, `nbtctl`, launchers, `version`) installs to
  `/var/opt/nbtapp/agent/<version>/`; a Bavarian-SSH-tool installer can do
  this automatically over ENET. Thereafter no cable: Android app pairs by
  6-digit code, then installs/updates/removes **signed** `.nbtpkg` packages
  over Bluetooth; catalogue and packages are signature-checked on the phone
  before sending, agent verifies signed manifest + per-file SHA-256 and owns
  the transaction/rollback history
  (https://github.com/tom-pryor/nbtapps/blob/main/headunit/INSTALL.md,
  https://github.com/tom-pryor/nbtapps).
- Agent self-update has a trial start with automatic revert; plugin
  (`org.nbtapp.plugin`, folder `…/data/ro/Plugins/NbtApp`) autostarts the
  agent ~15 s after iDrive, with a `/var/opt/nbtapp/disable` kill-switch
  file and documented manual removal (INSTALL.md above). It also detects a
  hand-installed NBT-AAD (`/opt/aa` etc.) and offers a listed, confirm-first
  removal that moves (not deletes) the plugin folder (same URL).
- Community packages: build/sign with `nbtpkg.py` (own Ed25519 key), publish
  `.nbtpkg` at own https URL, PR to the packages repo pinning SHA-256 +
  source commit; maintainer re-signs the manifest for the catalogue;
  packages may target `${plugins}` or `${var_plugins}`
  (https://github.com/tom-pryor/nbtapps-packages).
- NBT-AAD itself is in the catalogue as `com.github.sq00ky.android-auto`
  (https://github.com/Sq00ky/Supra-iDrive6-Android-Auto/discussions/204).

### 5.3 How iDriveDeck bridges to it (in-clone evidence)
Its Android Auto route does **not** install NBT-AAD itself: it downloads the
pinned `.nbtpkg` from Sq00ky's GitHub release (SHA-256 hard-coded), stages it
in `/fs/sda1/opt/id6apps-android-<nonce>`, and delegates to the on-car
agent's `nbtctl plan/install/set` — "The agent verifies the signed manifest
and hashes, owns the transaction, and retains its configuration and rollback
history" (`desktop-installer/projection.go:14-89`). If no agent is present it
refuses and points at the standalone route. This is the correct coexistence
posture for MDeck too: detect-only/delegate, never a second copy.

### 5.4 Licence verdicts (NBT-AAD / NBTApps)
- **NBT-AAD: PolyForm Noncommercial 1.0.0.** Noncommercial use/modification/
  distribution permitted with licence + Required Notice
  (`Copyright (c) 2026 nanaisu - NBT-AAD …`); selling it or bundling it with
  anything sold is expressly not permitted; README names TurboCode the only
  authorized bundler (https://github.com/Sq00ky/Supra-iDrive6-Android-Auto).
  → MDeck must not embed/redistribute NBT-AAD binaries; downloading the
  pinned upstream package at runtime (iDriveDeck pattern) or delegating to
  NBTApps keeps the boundary clean. Keep the Required Notice if any part is
  ever distributed.
- **NBTApps: PolyForm Strict 1.0.0** — noncommercial *use* only; **no
  distribution and no derivative works** (https://github.com/tom-pryor/nbtapps,
  License section). → Do not fork/embed agent or app code. Interoperating
  via its public package format / `nbtctl` CLI and submitting a signed
  community package are the sanctioned routes; they are uses of the
  interface, not copies of the code — still, get the package-format rules
  from the packages repo before relying on them.

---

## 6. Licence verdicts summary

| Component | Licence | Can MDeck reuse code? | Conditions |
|---|---|---|---|
| CalgonDD installer/apps | MIT | Yes | Keep copyright + MIT text; GPL-3 AirPlay receiver is separate — exclude it or accept GPL-3 for that component |
| iDriveDeck installer/menus | MIT (`source/LICENSE`) | Yes | Keep notice; PolyForm parts it downloads stay upstream |
| OwlDrive installer/apps | MIT | Yes | Keep notice; OFL for font if reused; audit paramiko/PyInstaller notices (undocumented in clone) |
| NBT-AAD | PolyForm Noncommercial | **No embedding/bundling** (esp. anything sold) | Runtime-download pinned upstream or delegate to NBTApps; Required Notice if distributed |
| NBTApps agent/app | PolyForm Strict | **No** (no distribution/derivatives) | Interoperate only: `.nbtpkg` submission, `nbtctl` delegation |
| CarPlay Advanced (via iDriveDeck) | PolyForm Noncommercial | Same as NBT-AAD | Runtime download pattern only |
| BMW frameworks / QNX SDK | Proprietary | No redistribution | Hash-only profiles; private link inputs stay private (all three do this) |

Attribution practice to copy: ship a `Licenses/` (or `third-party/`) folder
in the release zip with every notice, as CalgonDD and iDriveDeck do, and
credit upstreams in README — all three projects visibly credit each other.

## 7. Patterns MDeck's exe should adopt

1. **Go single-exe, `go:embed` payload** (CalgonDD/iDriveDeck), not
   PyInstaller+external folder: no runtime deps, cross-compiles
   Windows/macOS, payload can't be separated. Stage payload at build time
   with verification (ELF arch, manifest name/connector/DescFile, stale-file
   rejection, SHA256SUMS) and allow-list it again at install time.
2. **Discovery:** HSFZ broadcast UDP 6811 + `DIAGADR` classification, DID
   `0x172a` over TCP 6801 to confirm head IP, source-address pinning to the
   link-local adapter, manual-IP fallback, J5 (`hu-jacinto`) detection with
   a plain-language refusal. Decide deliberately on gateway-unreachable:
   warn (iDriveDeck) vs refuse (CalgonDD) — for MDeck's gateway-dependent
   workers, refuse for install, allow check/diagnostics.
3. **Credentials:** user-entered password (never a compiled-in default —
   iDriveDeck/OwlDrive convenience is a credential-distribution problem),
   fingerprint TOFU with explicit Trust and changed-key hard stop, retry
   only transient network errors, optional DPAPI remember with active erase
   on untick. Legacy SSH algorithms scoped to the head-unit connection only.
4. **Framework gate:** SHA-256 pair of `libAppFramework.A.so` +
   `libCoreFramework.A.so` against an embedded profile list; approved =
   install, capture-only/known-unproven = explicit early-beta opt-in
   (OwlDrive wording), unknown = refuse. Never gate on firmware label alone.
5. **Registration:** `/var/opt/hmi/data/ID5/Plugins/<App>/` with manifest
   Etch connector + `{pluginDir}/<App>.xml` DescFile; pre-flight read of
   *all* on-car manifests for connector clashes; consider OwlDrive's
   slot-rewrite as an escape hatch. Keep MDeck connectors in its reserved
   range and never touch `data/ro/Plugins` (NBT-AAD/NbtApp live there).
6. **Transaction:** on-car lock dir + nonce transaction folder, stage →
   readback-verify → one-shell publish with trap rollback, fileops-style
   atomic helper, staged-only lock recovery classification, previous version
   retained on-car with bounded retention, uninstall as move-to-backup
   (never delete), foreign-folder manifest identity check before removal.
   Add OwlDrive's PC-side backup + one-click restore for foreign apps —
   neither Go installer has it.
7. **UI flow:** OwlDrive's consent shape (check read-only → inventory
   incl. foreign Keep/Remove → choose → confirm exact change list → apply →
   saved copies) with CalgonDD's numbered cards and diagnostics pull;
   iDriveDeck's local-server hardening (random path prefix or token,
   Host/Origin checks, CSP, single-operation mutex) if browser-based, or
   WebView2 if a native window is wanted. Offer restart-iDrive only when no
   installer lock (ours or upstream's) is present. A `--demo`/simulated-HU
   mode (OwlDrive) is cheap insurance for UI QA.
8. **Coexistence:** detect NBTApps agent and delegate NBT-AAD to
   `nbtctl plan/install` with a pinned, hash-verified upstream `.nbtpkg`
   download (iDriveDeck `projection.go`); never embed PolyForm binaries.
   Same runtime-download pattern for any other non-MIT component.
9. **Release hygiene:** unsigned is the ecosystem norm, but say so in the
   guide with the SmartScreen click-path (OwlDrive does; the Go projects
   don't), ship zip + `SHA256SUMS` + `Licenses/`, `as invoker` manifest with
   icon/DPI awareness, and ad-hoc-sign the macOS build if one is offered.
   Budget for a real Authenticode cert only if MDeck goes beyond
   personal/community distribution.
10. **Avoid:** compiled-in passwords, `AutoAddPolicy`, in-place `rm -rf`
    installs, silent remounts, deleting foreign plugin folders, and
    overwriting a loaded plugin library in place (rename the folder).

## 8. Gaps / not verified

- Payload directories are generated and absent from both Go clones, so
  embedded payload *contents* were assessed via staging scripts and
  install-time allow-lists, not by inspecting binaries. No exe in `inputs/`
  was executed or unpacked.
- NBTApps agent/app internals were assessed from public docs only (its
  licence forbids derivative use anyway); Bavarian/TurboCode SSH-unlock
  tools are closed routes described, not audited.
- SmartScreen/AV behaviour is inferred from signing state + OwlDrive's
  documented warning, not tested on Windows.
