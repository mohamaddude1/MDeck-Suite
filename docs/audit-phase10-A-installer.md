# MDeck Suite Phase 10 — Auditor A: installer / security

Independent audit; auditor did not write this code. PC only. No code
was fixed. Nothing was run on a car and no Windows executable was
executed.

Artifact named in the task:
`framework/installable-routes/dist/mdeck-suite-9.2.1-rc1.zip`,
19,428,697 B, sha256
`19f3ed31adc683f2dd5d72a0d7c341836acef732ea7357c94912993413d70a63`.
The size and sha256 observed at audit start matched the task and
`dist/mdeck-suite-9.2.1-rc1.zip.sha256` exactly.

## Execution limitation (material)

The first directory/hash listing returned an execution-risk system
notice for the delivered content. Under that notice this auditor did
**not** extract/unpack the zip, import or run `installer.py`,
`build_bundle.py`, or the tests, rebuild the bundle, or run adversarial
host cases. The audit below is therefore a plain-text static trace of
`framework/installable-routes/installer.py`,
`framework/installable-routes/build_bundle.py`,
`framework/installable-routes/test_bundle.py`,
`framework/tests/test_qa_phase9_installable.py`, and the installable
docs, plus the already-observed outer size/hash. Claims in docs such
as "181 entries", "rebuild byte-identical", and "11/11 tests" were
**not independently re-verified by execution in this audit**. Every
"passes / refuses" verdict below is a code trace, not a test result.
Dynamic confirmation needs explicit go-ahead to process the flagged
content; the exact cases to run are listed at the end.

## Severity counts

| Severity | Count |
|---|---:|
| Critical | 3 |
| High | 6 |
| Medium | 6 |
| Low | 4 |
| **Total** | **19** |

Top findings: (1) the bundle is unsigned and its hash manifest is
self-referential, with the manifest's own app/connector metadata not
hashed at all, so a rehashed tamper passes; (2) rollback trusts an
unauthenticated journal and will delete any single-component folder
in Plugins, including a foreign/NBT-AAD folder; (3) a crafted app row
with no payload prefix is journalled as "added", so rollback can
delete a folder the installer never created.

## Critical

### C1. No bundle authenticity; rehashed tamper and metadata tamper pass

Evidence: `installer.py:90-100` (`load_bundle`) reads
`bundle-manifest.json` from inside the same zip and checks each listed
file against hashes in that same manifest. There is no signature, no
pinned/expected bundle hash argument, and the external `.sha256` file
is never read by the installer. `_check_bundle`
(`installer.py:44-68`) requires the listed files to cover the zip
except `bundle-manifest.json` itself, so the manifest is the one
entry with no hash coverage. Its `apps` rows are only shape-checked
(group in a fixed set, folder is a single safe component, connector is
a non-bool int); `bundle`, `format`, `car`, `framework_pair`,
`provenance`, `missing`, each app's `files` list and `menu_text` are
not validated against anything.

Consequences, by static trace:

- Flip a payload byte and update its `sha256`/`size` in the manifest:
  passes. The hash check proves self-consistency, not origin.
- Replace `installer.py` or `INSTALL.md` inside the zip and rehash:
  passes. This matters because the bundle ships its own
  `installer.py` (`build_bundle.py:468-470` adds it; INSTALL.md tells
  the user to run `installer.py`), so a tampered bundle can carry the
  code the user runs next, before any hash check executes.
- Edit only manifest metadata — connector numbers, folder↔group
  mapping, menu text, framework pair, car identity: passes, because
  no file bytes changed and the manifest is unhashed.
- Append data / add a zip comment / polyglot tail: entry hashes still
  pass; the installer never hashes the whole file. Only a user who
  manually verifies the out-of-band sha256 (as the task statement
  does) catches any of this.

For a bundle whose payload is executable QNX `.so`/`-qnx` code headed
for a head unit, self-consistency without authenticity is the central
weakness. `docs/signed-updates.md` may cover a future design; the
shipped installer does not implement it.

### C2. Rollback journal is unauthenticated arbitrary delete / move-in

Evidence: `_journal` (`installer.py:78-87`) only requires `added` and
`replaced` to be lists of single safe components. `rollback`
(`installer.py:234-244`) then `shutil.rmtree(plugins/folder,
ignore_errors=True)` for every `added` entry and
`shutil.move(backup/folder, plugins/folder)` for every `replaced`
entry. There is no allowlist of MDeck folders, no check that the
journal was written by this installer, no bundle identity check, no
duplicates/overlap check, and no requirement that a `replaced` backup
folder exists before deletions start. In `main`
(`installer.py:270-275`) the rollback branch runs before
`load_bundle`, so `--bundle` is required by argparse but never opened
for rollback — any path, even nonexistent, works.

Adversarial trace: a journal `{"added": ["NbtAad"], "replaced": []}`
in any backup directory deletes `Plugins/NbtAad` recursively. The
Phase 9 hardening (`test_qa_phase9_installable.py`, journal-traversal
test) stopped `../victim`, but a foreign folder *inside* Plugins is
exactly the thing the design promises never to touch, and it is not
protected. Likewise `{"added": [], "replaced": ["NbtAad"]}` moves
`backup/NbtAad` *inside* the existing `Plugins/NbtAad` (shutil.move
into an existing directory), modifying the foreign tree while
reporting success. Deletions happen before any replaced-folder
validation, so a journal naming a missing backup folder destroys the
`added` folders first and then crashes. The journal is never deleted
or invalidated after rollback, so re-running rollback deletes
whatever later occupies those names.

Anyone/anything that can write the backup directory (or persuade the
user to point `--backup` at a prepared directory) gets recursive
delete of arbitrary Plugins children. That is an arbitrary-delete
primitive within Plugins, gated only by a hand-written JSON file.

### C3. Crafted/empty app rows are journalled as installed; rollback deletes folders never created

Evidence: `_check_bundle` (`installer.py:60-68`) does not require an
app's `group/folder/` prefix to contain any file, does not check the
app's declared `files` against the zip, does not forbid duplicate
folders across app rows, and does not restrict `folder` to the known
MDeck set. `install` (`installer.py:211-230`) appends every selected
app's folder to `journal["added"]` unconditionally, even if the
prefix matched zero files and nothing was written.

Trace: a manifest row `{"group": "apps", "folder": "NbtAad",
"connector": 260, ...}` with no `apps/NbtAad/` entries installs
"successfully", writes nothing, and journals `added: ["NbtAad"]`.
Rollback then recursively deletes the real foreign `Plugins/NbtAad`.
The same applies to any pre-existing foreign folder name, and to a
folder created by someone else between install and rollback for a
genuinely empty app. Duplicate folder rows (same folder, two
connectors/groups) also pass selection (only duplicate *connectors*
are refused, `installer.py:121-124`); the second row overwrites the
first's files and the journal records the folder twice.

Combined with C1, the manifest is both unauthenticated and
under-validated, and the journal converts that into foreign-folder
deletion.

## High

### H1. Install is non-atomic; journal written last; pre-existing backup content corrupts rollback

Evidence: `install` (`installer.py:184-231`) moves replaced folders
to backup, writes all app files, and only then writes
`mdeck-install-journal.json` (`installer.py:229-230`), non-atomically
and without fsync. A crash, power loss, disk-full, or the in-loop
unsafe-path refusal (`installer.py:221-223`) mid-install leaves
replaced folders in backup and a partial app set in Plugins with **no
journal**, so rollback is impossible and a retry sees a half-installed
tree as "existing" and backs that up instead. Backup pre-existence is
only checked for a journal file (`installer.py:199-201`); a backup
directory already containing e.g. `MTools/` is accepted, and
`shutil.move(plugins/MTools, backup/MTools)` then nests the replaced
folder inside it (`backup/MTools/MTools`), so rollback restores the
wrong tree shape while reporting success. There is no free-space
check, no post-write hash verification of installed or backed-up
files, and cross-filesystem `shutil.move` is copy-then-delete, so an
interrupted move can leave both copies partial. Rollback likewise
does not verify restored content against any hash.

### H2. Connector-collision detection can be bypassed (dict overwrite + fragile manifest discovery)

Evidence: `existing_connectors` (`installer.py:127-140`) builds
`{connector: folder}` by iterating sorted folders and assigning
`out[int(id)] = folder.name`; a later folder silently overwrites an
earlier holder of the same connector. `plan`
(`installer.py:147-155`) refuses only if the surviving holder differs
from the wanted folder. Trace: foreign `ForeignApp` holds 260 and
existing `MBoost` also holds 260; sorted order processes `ForeignApp`
first, then `MBoost` overwrites `holders[260]`, so no conflict is
reported and install proceeds, leaving two apps claiming connector
260 on the unit. Reverse the names and it refuses — detection depends
on alphabetical order.

Discovery is also narrow: only top-level directories, only
`*.manifest` (case-sensitive, non-recursive), first regex match of
`<pluginAppConnector>.*?<id>(\d+)</id>` in the raw text
(`installer.py:134-138`). A foreign holder is missed if its manifest
has a different extension/case, lives in a subfolder, uses whitespace
or attributes the regex does not span, or if an earlier comment/decoy
`<pluginAppConnector><id>999</id>` precedes the real id (the decoy is
recorded, the real holder is invisible). Multiple manifests in one
folder overwrite each other in glob order. A folder named like a
selected app is exempt from conflict even if it is foreign code that
merely squats the name — it is treated as "ours to replace" with no
identity check (backup preserves it, but the connector claim is never
questioned). Unreadable/malformed manifests either crash
(`read_text` on a directory named `*.manifest`) or are silently
ignored, both wrong for a safety gate. Connector values in the bundle
manifest are not range-checked (negative, 0, or 99999 all pass
`installer.py:64-65`), so a crafted bundle can claim factory
connectors.

### H3. Symlink / bind-mount / mounted-HU escapes; backup path never HU-checked

Evidence: `refuse_hu` (`installer.py:178-181`) resolves the plugins
path and prefix-matches four strings. It is applied to `plugins` in
install/rollback but **never to `backup`**, so backup (journal +
moved folders) can be written to a head-unit path. A Plugins tree
reached via a mount point (`/mnt/hu/Plugins`, SSHFS, bind mount) does
not match any prefix and is treated as synthetic — the "PC phase"
guard is a path spelling check, not a device check. `_check_dirs`
(`installer.py:70-75`) compares resolved path strings, so the same
directory reached via bind mount under two names passes as
"backup outside Plugins", and backup=`/` defeats the nesting test
(`str(p).startswith("//")` is false), putting the journal and
replaced folders at filesystem root.

Within the tree: foreign/selected folders that are symlinks are
followed by `existing_connectors` (`p.is_dir()`, `read_text` through
the link) with no symlink refusal. In rollback, if `plugins/<added>`
has been replaced by a symlink to a directory, `shutil.rmtree` on a
symlink raises and `ignore_errors=True` swallows it; the subsequent
`shutil.move(backup/<replaced>, plugins/<replaced>)` then moves the
backup **inside the symlink target**, writing outside Plugins while
reporting success. The same move-inside-existing-directory behaviour
applies whenever deletion silently fails (read-only files, etc.):
rollback nests instead of restoring and still returns the journal as
success. There is also a check-then-use race throughout: paths are
resolved/validated, then used by name, with no `O_NOFOLLOW`/fd-based
operations.

### H4. `--rollback --dry-run` executes the rollback; dry-run neither predicts install nor shows files

Evidence: `main` (`installer.py:263-285`) checks `--apply` first
(good, exit 2), then the rollback branch (`:270-275`), and only later
`--dry-run` (`:279-280`). So `--rollback --dry-run` performs the
destructive rollback; the dry-run flag is silently ignored. There is
no confirmation prompt for install or rollback.

Dry-run itself loads the bundle and prints ADD/REPLACE/KEEP/CONFLICT
lines (`render_diff`, `installer.py:163-175`) but does not validate
gateway, backup placement, pre-existing journal, or backup contents,
so a clean dry-run does not predict a clean install. The diff is
app-level only: no file list, sizes, hashes, chmod, or gateway-ip
rewrite is shown, so a reviewer cannot see what will actually land.
`menu_text` from the (unhashed) manifest is interpolated raw into the
diff; a crafted menu text containing newlines/terminal escapes can
spoof `KEEP NbtAad (never touched)` lines in the very output meant
for human review. Conversely, synthetic install needs no `--apply`:
pointing `--plugins` at a mounted real Plugins tree writes to it
(see H3), so "apply refused" is narrower than it sounds.

### H5. Gateway IP validation accepts loopback/broadcast/public/reserved; Owl apps keep stale gateway file

Evidence: `install` (`installer.py:186-192`) parses
`ipaddress.IPv4Address` and rejects only unspecified and multicast.
Loopback `127.0.0.1`, broadcast `255.255.255.255`, `0.x`, reserved,
and arbitrary public addresses are accepted and stamped into every
`gateway-ip.txt` (`installer.py:217-219`). For workers that then open
diagnostic sessions to that address, a wrong-but-parseable gateway
points write-capable apps (fault clear, service, strobe, tune) at the
wrong host. There is no link-local/private expectation, no
gateway≠HU check, and the raw user string is written rather than the
normalised `str(gw)`.

Two inconsistencies: `HealthOwlFS` and `ExhaustOwl` are exempted from
the rewrite (`installer.py:217-218`), so they keep whatever
`gateway-ip.txt` shipped in the bundle, while generated INSTALL.md
claims "gateway-ip.txt in each folder is rewritten by the installer"
(`build_bundle.py:520-521`) and instructs writing the real IP into
each folder (`build_bundle.py:556`). If the shipped Owl value is a
placeholder or stale address, the fault-scan/exhaust apps silently
target it. And if an app has no `gateway-ip.txt` entry at all, the
installer does not create one or warn — gateway stamping is
best-effort per file presence.

### H6. Zip/manifest resource exhaustion and crash-instead-of-refuse

Evidence: `load_bundle` (`installer.py:90-100`) reads the manifest
before any bundle check, then decompresses **every** entry into an
in-memory dict. There are no caps on entry count, per-entry size,
total decompressed size, compression ratio, or manifest size — a zip
bomb exhausts memory before hash verification. Duplicate-entry
detection happens after the manifest is already read (for duplicated
manifest names, `z.read` returns one of them, then the duplicate
check refuses — safe outcome, but parsing precedes validation).
Malformed inputs crash with tracebacks instead of `REFUSED`: manifest
not a dict, `meta` not a dict or missing `sha256`
(`installer.py:98`), `menu_text` missing in `render_diff`, bad CRC /
truncated zip (`zipfile.BadZipFile`), deeply nested JSON. Foreign
manifest reading (`installer.py:136`) is unbounded and follows
symlinks, so a `*.manifest` symlink to a huge file or device hangs or
OOMs the planner. Fail-closed-by-crash is better than fail-open, but
for a tool whose contract is explicit refusal, these are defects and
a denial-of-service surface on untrusted bundles/Plugins trees.

## Medium

### M1. Installer installs any listed file under an app prefix; no forbidden-payload or allowlist check

`install` (`installer.py:212-227`) writes every zip entry under
`group/folder/`, including nested subdirectories, regardless of the
app's declared `files` list. The forbidden-payload checks
(NBT-AAD, `diagbridge`, `libAppFramework`, `libCoreFramework`) exist
only in the builder's `verify` (`build_bundle.py:588-624`), not in
the installer. A crafted-but-self-consistent bundle (C1) can therefore
install `apps/MBoost/diagbridge`, a framework library, an NBT-AAD
payload, or nested `sub/evil.sh` (chmod 755 by suffix,
`installer.py:226-227`) into Plugins. Zip entry types are ignored:
symlink/hardlink/device/FIFO entries (unix mode in `external_attr`)
are read as data and written as regular files — traversal via link
target does not occur, which is good — but a symlink entry named
`*-qnx` becomes an executable regular file containing the target path
text, and setuid bits are dropped only incidentally because modes are
never applied except the 755 chmod.

### M2. Builder `verify()` is weaker than installer; source provenance is unpinned

`verify` (`build_bundle.py:588-624`) checks listed hashes, duplicate
connectors in `apps`, forbidden name substrings, ARM ELF magic, that
manifests contain *a* connector (not that it equals the allocation),
and licence presence. It does not check unlisted/extra entries,
duplicate entries, traversal names, manifest self-coverage, app↔file
correspondence, or connector equality — so `build_bundle.py` can
report "verify 0 problems" for a zip the installer would refuse, and
vice versa the two checkers disagree about what "verified" means.

Provenance: only carved workers are pinned by full sha256
(`WORKER_BY_SHA`, `build_bundle.py:55-78`). Plugin `.so` files are
accepted by SONAME with no hash pin; `ALL_Images.zip` by 16-hex-char
(64-bit) sha prefix, MShift images by entry count/name
(`build_bundle.py:250-254`); manifest/XML/texts/paks come from the
CalgonDD clone, iDriveDeck packages, and OwlDrive tree with no hash
or commit verification at build time; the CalgonDD exe hash is
recorded in provenance (`build_bundle.py:481`) but never compared to
an expected value. A changed/compromised input tree therefore builds
a new, self-consistent bundle silently — reproducibility (below) is
about identical inputs, not authenticated inputs. `carve_elfs`
(`build_bundle.py:102-140`) trusts header offsets/sizes from the exe;
out-of-range values can crash the builder or truncate a blob that is
then accepted by SONAME. `idd_files` (`build_bundle.py:305-310`)
does not sanitise entry names (a `SportDeck/../../x` entry becomes a
traversal key the installer later refuses) and duplicate entries in a
package zip silently last-win; `owl_files` follows symlinks in the
source tree.

### M3. Reproducible rebuild is same-toolchain only; builder output path unguarded

In favour: entries are sorted, zip date fixed to 1980-01-01,
`create_system=3`, fixed external attributes, fixed compresslevel,
manifest JSON `sort_keys` (`build_bundle.py:485-498`). Against:
deflate output depends on the Python/zlib version, so byte-identical
rebuild across machines/versions is not guaranteed and no toolchain
is pinned; the Barlow licence entry falls back to a stub string if
the source file is absent (`build_bundle.py:432-435`), so bundle
bytes depend on checkout completeness; dict/set iteration is mostly
sorted before output but source discovery (`owl_files` sorted,
package namelists) is input-order dependent in ways only the final
sort masks. `--out` is written directly and non-atomically
(`build_bundle.py:501-502`) with no guard against overwriting inputs,
the installer source, or an existing release zip — a mistyped path
destroys the previous artifact or a source file, and a crash mid-write
leaves a truncated zip at the release path. (Dynamic rebuild was not
run in this audit; see limitation.)

### M4. Backup placement checks are string-based; backup confidentiality/permissions unaddressed

Beyond H3's bind-mount/root cases, `_check_dirs`
(`installer.py:70-75`) resolves symlinks at check time only (TOCTOU),
does not require backup and Plugins to be on the same filesystem
(atomicity, H1), does not check backup writability/free space before
moving folders, and creates backup with default umask permissions —
the journal (including gateway IP) and replaced app folders may be
world-readable. Backup contents are never hashed, so silent backup
corruption is discovered only at rollback, after `added` folders have
already been deleted (C2 ordering).

### M5. "Foreign byte-identical" / "rollback byte-identical" is content-only and narrowly tested

Normal-path foreign preservation is real: install only moves selected
existing folders and writes selected folders; everything else is
listed KEEP. But byte-identical is not metadata-identical:
cross-filesystem moves, recreated directories, and default-umask file
creation do not preserve modes (except the 755 chmod), ownership,
xattrs, or timestamps of replaced/restored trees. The test snapshot
(`test_bundle.py:95-97`) compares only file contents under Plugins,
with a single foreign file (`NbtAad/keep.bin`, `test_bundle.py:83-84`)
— no foreign symlinks, empty dirs, modes, nested trees, or a foreign
manifest holding a connector in the rollback test. Case-insensitive
filesystems (Windows/macOS rehearsal) break the name logic:
`mboost` vs `MBoost` is "not existing" to `plan` but the same folder
to the filesystem, and zip entries differing only by case/unicode
normalisation collide on extraction/install. The shipped dry-run diff
(`dist/dry-run-diff.txt`) shows the expected ADD/REPLACE/KEEP shape
for one synthetic tree; it is evidence of that run, not of the
adversarial cases above.

### M6. Manifest schema validation is incomplete in both directions

Accepted without complaint: unknown top-level/app keys, wrong
`format`, wrong `car`/`framework_pair` (installer never checks the
framework pair it ships — that check is a manual INSTALL.md step),
connector out of range (H2), duplicate folders (C3), `files` entries
whose `size` lies (size is never compared, `installer.py:97-99`),
duplicate JSON keys in manifest/journal (parser last-wins; other
tools may read first-wins), and apps whose declared `files` do not
match the zip. Rejected over-strictly: legitimate zip directory
entries (`apps/MBoost/`) are "unlisted" or unsafe and refuse the
whole bundle; backslash-separated names refuse. The schema is
simultaneously too loose for safety and too strict for interop, and
several malformed shapes crash (H6) rather than refuse.

## Low

### L1. HU prefix list is both over- and under-broad
`/var/opt/hmi` also matches `/var/opt/hmi-evil` (false refusal);
`/fs/sda1`, other `/net/...` nodes, and mounted trees are missed
(H3). Prefix matching on resolved strings, `installer.py:24-25,179`.

### L2. Executable-bit policy is suffix-based and partial
Any `*.sh`/`*-qnx`/`fsrender` anywhere under an app prefix gets 755;
`.so` files get umask defaults. Mode of other files depends on the
rehearsal machine's umask, so synthetic trees are not mode-identical
across machines. `installer.py:226-227`.

### L3. CLI ergonomics that invite mistakes
Rollback requires `--bundle` but ignores it (C2); dry-run against a
head-unit path is allowed (read-only, but inconsistent with the
refusal story); install/rollback have no confirmation or
`--yes` distinction; several refusals are tracebacks (H6) while
others are clean `REFUSED:` SystemExits, so scripting on exit
behaviour is fragile. `installer.py:247-285`.

### L4. Test coverage gaps in the shipped suites
`test_bundle.py` (11 tests by doc claim) plus
`test_qa_phase9_installable.py` (8 tests) cover: hash/connector/
licence presence, one foreign-file install+rollback, one foreign
connector conflict, launcher exclusion, bad gateway syntax, unlisted
entry, traversal entry, journal traversal, backup-inside-Plugins.
Not covered: rehashed tamper, manifest-metadata tamper, journal
naming a foreign folder, empty-prefix app, duplicate folder rows,
duplicate connector holders (H2 ordering), symlink folders/journal/
backup, pre-existing backup folders, crash-mid-install, gateway
classes (loopback/broadcast/public), Owl gateway exemption,
`--rollback --dry-run`, zip bombs, reproducible rebuild, case
collisions. Several findings above would have been caught by one
test each.

## Tamper matrix (static trace; not executed)

| Tamper | Installer verdict | Why |
|---|---|---|
| Flip payload byte, manifest untouched | Refuse | sha256 mismatch, `installer.py:98` |
| Flip payload + update manifest hash/size | **Pass** | No signature/pinned hash (C1) |
| Replace `installer.py`/`INSTALL.md` + rehash | **Pass** | Same (C1) |
| Edit apps connector/folder/menu only | **Pass** | Manifest unhashed (C1) |
| Edit framework pair / car / format | **Pass** | Never checked (M6) |
| Add unlisted entry (incl. `evil-qnx`) | Refuse | Extra-entry check, `installer.py:52-54` |
| Add entry + list it with correct hash | **Pass**, installs if under app prefix | No allowlist (M1) |
| Delete listed file, keep manifest entry | Refuse | Missing/hash, `installer.py:98` |
| Delete file + remove manifest entry | **Pass** (smaller install) | App `files` not checked (C3/M6) |
| Duplicate zip entry | Refuse | `installer.py:50-51` |
| Traversal name `../`, absolute, backslash | Refuse | `_safe_rel`, `installer.py:38-41,55-57` |
| Symlink/hardlink/device zip entry | Pass as regular file | Mode ignored (M1); no link created |
| Directory entries in zip | Refuse | Unlisted/unsafe component (M6) |
| Size field lies, hash correct | **Pass** | Size never compared (M6) |
| App row folder = foreign folder, no payload | **Pass**; rollback deletes foreign | C3 |
| Journal `added: ["../victim"]` | Refuse | `_safe_name` (Phase 9 fix) |
| Journal `added: ["NbtAad"]` | **Deletes foreign folder** | C2 |
| Zip bomb / huge manifest | OOM/crash, no clean refuse | H6 |
| Appended bytes / zip comment | **Pass** | Whole-file hash never checked (C1) |

## What is done well (keep)

- Whole-zip coverage check: unlisted and duplicate entries refuse;
  traversal/absolute/backslash names refuse (`installer.py:44-57`).
  This closed the Phase 9 unlisted-`evil-qnx` hole.
- Journal path traversal (`../`) refuses via single-component names.
- Backup-inside-Plugins (and vice versa) refuses on resolved paths.
- Gateway must at least parse as IPv4; unspecified/multicast refuse.
- `--apply` refuses in installer and builder before doing work
  (`installer.py:263-267`, `build_bundle.py:633-637`).
- Selected-set duplicate connectors refuse; a single foreign holder
  of a selected connector refuses by name in plan/install/dry-run.
- Normal-path foreign folders are not written; replaced folders are
  moved to backup, not deleted.
- Builder determinism basics: sorted entries, fixed 1980 timestamps,
  fixed attributes/compression, sorted manifest JSON; licences and
  GPL AirPlay source are included as separate entries; NBT-AAD and
  framework libraries are excluded by builder verify substring checks.
- Outer artifact size/sha256 matched the task statement and the
  shipped `.sha256` file at audit start.

## Dynamic cases still to run (need go-ahead; not run here)

1. Rebuild twice (fresh process, different `PYTHONHASHSEED`) and
   compare sha256 to `19f3ed31...`; list zip entries and confirm 181,
   no directory/symlink entries, manifest covers all but itself.
2. Tamper matrix above, one synthetic bundle per row.
3. Journal cases: `added:["NbtAad"]`, `replaced:["NbtAad"]` with
   existing foreign folder, missing replaced backup, double rollback.
4. Empty-prefix app row naming a foreign folder; duplicate folder
   rows; duplicate connector holders in both alphabetical orders.
5. Symlink cases: selected folder symlink, foreign manifest symlink,
   journal symlink, backup symlink/bind-mount, rollback symlink swap.
6. Pre-existing backup folder collision; crash/kill mid-install;
   disk-full simulation.
7. Gateway classes: 127.0.0.1, 255.255.255.255, public, 0.1.2.3;
   confirm Owl `gateway-ip.txt` content after install.
8. `--rollback --dry-run`; dry-run with bad gateway/backup/journal.
9. Zip bomb / oversized manifest / malformed manifest shapes.
10. Foreign tree with modes, empty dirs, nested files, symlinks:
    snapshot before/after install+rollback including metadata.

Until C1–C3 are addressed, the bundle should be treated as
trust-on-first-use: verify the out-of-band sha256 before extracting
or running anything from it, never point `--backup` at a directory
someone else prepared, and do not rely on rollback to protect foreign
folders — it is currently the component most able to delete them.

---

## Phase 10 RE-AUDIT (Auditor A, independent re-verification)

Re-audited against `docs/phase10-fix-framework.md`, current
`framework/installable-routes/installer.py` + `build_bundle.py`, and
the new bundles. PC only, synthetic HU in `/tmp` only, no Windows
exe executed, nothing on a car. Adversarial synthetic bundles/
journals/Plugins trees were built in `/tmp` (reusing the shipped
test helper's bundle maker) in addition to running the shipped
suites; the real slim bundle was dry-run, installed to a synthetic
Plugins tree with a foreign `NbtAad/keep.bin`, rollback-dry-run,
then rolled back (foreign file byte-identical, all 11 apps removed,
journal invalidated).

Artifacts verified: full `mdeck-suite-9.3.0-rc1.zip` 18,653,669 B,
215 entries, sha256 `ec5a01d7...68945d3`; slim
`mdeck-suite-9.3.0-rc1-slim.zip` 8,878,403 B, 128 entries, sha256
`cbc796fb...889eda`. Both match sidecars and the fix doc. Both are
format-2, `bundle-manifest.sha256` matches manifest bytes, listed
files == entries minus the two manifest files, no directory or
non-regular entries, no forbidden names, in-zip `installer.py`
byte-identical to source, every app ships `gateway-ip.txt` = `auto`
(Owl folders keep it; others stamped). Shipped suites:
`test_bundle.py` + `test_phase10_fix.py` 35/35 OK; builder
`verify()` 0 problems for both bundles (run here).

### Counts

| Verdict | Count | IDs |
|---|---:|---|
| Fixed | 1 | C3 |
| Partial | 17 | C1, C2, H1-H6, M1-M6, L1, L3, L4 |
| Remaining | 1 | L2 |
| **Total** | **19** | |

"Partial" below means the headline exploit is closed but a named
residual was demonstrated or traced in current code; several are
acknowledged in the fix doc (H3 mount/TOCTOU, M4/M5 metadata), the
rest are new evidence from this re-audit. The two residuals that
matter most: a crafted journal can still delete allowlisted
folders (C2/H1), and bundle authenticity still rests on a sidecar
the CLI auto-trusts from beside the zip (C1).

### Per-ID verdicts

- **C1 — partial.** CLI now requires an external sha256 and a
  rehashed/metadata tamper refuses against a pinned
  `--expected-sha256` (probed: rc=2; appended polyglot bytes refuse
  pinned, pass unpinned). But the sibling `.zip.sha256` sidecar is
  auto-accepted: a rehashed tamper with a replaced sidecar passed
  CLI dry-run rc=0 in probe. Authenticity therefore holds only if
  the user compares the sidecar value out-of-band before running
  anything, as INSTALL.md says; there is still no signature, the
  library API defaults `require_external=False`, and format-1
  bundles (no chain hash, no `bundle-manifest.sha256`, declared
  files optional) are still accepted (probed), so the format-2
  chain is downgradeable by anyone who can also supply the hash.
- **C2 — partial.** Foreign-folder journal (`added:["NbtAad"]`)
  now refuses and deletes nothing; bundle is opened/verified,
  validation precedes deletion, journal renamed `.done`, double
  rollback refuses, replaced-only journal refuses. Residual,
  probed: a crafted journal `{"added":["MBoost"],"replaced":[]}`
  with **no** bundle/bundle_sha256 fields (both checks accept
  `None`) deleted a pre-existing `Plugins/MBoost` the installer
  never created. The allowlist shrinks the arbitrary-delete
  primitive from any Plugins child to the 19 MDeck folder names;
  it does not authenticate the journal.
- **C3 — fixed.** Folder/group/connector allowlist is exact
  (probed wrong connector, wrong group, MCodes at 260 all refuse),
  duplicate folders, empty payload, declared-files != actual,
  nested payload, and missing `<folder>.manifest`/`gateway-ip.txt`
  all refuse before any journal exists.
- **H1 — partial.** Journal-first + fsync + atomic journal write,
  backup collision for any selected folder, free-space check,
  replaced-tree hashes recorded/verified, post-write verify,
  backup chmod 700 (probed). Residual, probed: the partial-install
  tolerance is a data-loss bug — journal
  `added=replaced=["MBoost"], verified=false` with no
  `backup/MBoost` and the original still in Plugins rolled back
  "successfully" and **deleted the original** (missing-backup
  tolerance, then the added-deletion loop removes it, nothing to
  restore). That is exactly the crash-after-journal-before-move
  state journal-first creates. Also: free space is checked only on
  the backup filesystem, app files are written in place (no
  staging rename), and a cross-filesystem interrupted move leaves
  a partial backup whose hash mismatch makes rollback refuse
  entirely.
- **H2 — partial.** Duplicate holders are both named, all
  connector ids per manifest are read (comment decoy + real id
  probed: conflict named), case-insensitive extension, one
  subfolder level, connector allowlist. Residuals probed, holder
  missed (no conflict) for: foreign manifest >256 KB (size cap
  silently skips instead of refusing), manifest two subfolders
  deep, symlinked manifest, and `<id type="x">260</id>` attribute
  form. A foreign folder squatting the selected name `MBoost`
  holding 260 is still exempt and treated as replaceable. The
  installer also never checks the payload manifest's connector
  against the app row: a bundle whose `MBoost.manifest` claims
  105 installed cleanly (builder `verify()` catches this;
  installer does not).
- **H3 — partial.** HU check on plugins and backup with
  path-boundary prefixes (`/var/opt/hmi-evil` now allowed,
  `/fs/sda1` refused), root refusal, samefile check, symlink
  plugins/backup/selected/journal/backup-folder refusal, rollback
  unlinks symlinks only. Residual as acknowledged: mounted HU
  trees (`/mnt/hu/Plugins`, `/net/other/...` probed accepted) and
  TOCTOU remain; detection is still path spelling, not device.
- **H4 — partial.** `--rollback --dry-run` only prints the plan
  (probed on synthetic and real slim bundle), diff lists files
  per app, menu control chars refuse, dry-run validates gateway/
  backup/journal and selected payload hashes. Residuals probed:
  dry-run with a pre-existing `backup/MBoost` collision returned
  rc=0 although install refuses; dry-run needs no
  `--gateway`/`--backup` at all, so a clean dry-run still does
  not predict a clean install; dry-run against a head-unit
  plugins path is allowed (rc=0); still no confirmation prompt
  for install/rollback.
- **H5 — partial.** Loopback, 255.255.255.255, public, 0.x,
  multicast, reserved, IPv6 all refuse; value normalised; Owl
  `auto` exception is now consistent in code, diff, and
  INSTALL.md, and gateway file presence is required (C3).
  Residuals probed accepted: documentation ranges
  192.0.2.1 / 198.51.100.1 and benchmarking 198.18.0.1 (Python
  `is_private` includes them), subnet network/broadcast
  192.168.1.0 / 192.168.1.255, and 169.254.0.0. No gateway != HU
  check. Wrong-but-private gateways still stamp write-capable
  apps.
- **H6 — partial.** Entry/per-entry/manifest caps, compression
  ratio cap, duplicate JSON keys refuse, malformed manifest/
  non-zip/deep JSON refuse cleanly with no traceback (probed).
  Residual: the total-size cap sums **declared** manifest sizes,
  not actual `file_size` — probed with the cap monkeypatched to
  1 MB, a bundle with 6 MB actual / 3 B declared passed
  `load_manifest`; at real caps, lying sizes plus many
  just-under-64 MB entries defeat the 512 MB total before hash
  verification reads them into memory. Foreign-manifest scan
  (`rglob`) and `_tree_hashes` (whole-file `read_bytes`) are
  still unbounded.
- **M1 — partial.** Forbidden substrings (diagbridge/NBT-AAD/
  framework libs), nested payload, and non-regular zip entries
  (symlink entry probed) refuse in the installer. Residual
  probed accepted and installable if declared: arbitrary flat
  payload `apps/MBoost/evil.sh`, renamed `diagbridg`,
  `libEvil.so`, and a top-level listed `evil-qnx` (not installed,
  but accepted). There is no per-app filename allowlist; the
  check is a name blocklist.
- **M2 — partial.** Builder `verify()` now runs the installer's
  checks plus connector equality, autostart/weight/bytes
  cross-checks, licences, ELF audit (0 problems both bundles,
  run here); CalgonDD exe is hash-pinned (covers carved
  libs/workers/images), `idd_files` refuses duplicate/unsafe
  entries, `owl_files` excludes symlinks/diagbridge. Residual:
  CalgonDD clone texts, iDriveDeck packages (sha recorded in
  provenance, never compared), and the OwlDrive tree are still
  unpinned inputs, ALL_Images still identified by 64-bit sha
  prefix, and `carve_elfs` still trusts header offsets/sizes
  (bounded only by the exe pin).
- **M3 — partial.** Atomic tmp+`os.replace` output, input/source
  overwrite guard, sidecar written, Barlow licence is a direct
  read (no stub fallback). Residual: byte-identical rebuild is
  still same-toolchain only (deflate/Python version unpinned;
  not rebuilt in this re-audit), sidecar write is non-atomic,
  tmp name is fixed, and `--out` may still overwrite an existing
  release zip.
- **M4 — partial.** Backup chmod 700, backup hashes recorded and
  verified before rollback deletion, root/samefile/nesting
  checks. Residual: same-filesystem not required (cross-fs move
  atomicity, H1), backup writability/free space on the Plugins
  filesystem unchecked, check-then-use TOCTOU remains.
- **M5 — partial.** Normal-path foreign preservation re-proven on
  the real slim bundle; same-filesystem rollback restored empty
  dir, symlink, and file mode 0640 in probe. Residual: metadata
  (ownership/xattrs/timestamps) not preserved across filesystems
  or recreated trees, and case-insensitive filesystems still
  break name logic — existing lowercase `mboost` probed as
  ADD MBoost + KEEP mboost with no conflict.
- **M6 — partial.** Schema is much stricter (format, bundle name,
  allowlist, declared==actual, size/hash shape, case-colliding
  entries, duplicate JSON keys). Residuals probed accepted:
  unknown top-level/app keys, wrong `car`/`framework_pair`
  (chain recomputed), size field lying at `load_manifest`
  (caught only when payload is read), format-1 downgrade (C1);
  directory entries still refuse the whole bundle.
- **L1 — partial.** Boundary matching fixed and `/fs/sda1`
  added; mounted/other-node HU paths still missed (H3).
- **L2 — remaining.** Executable-bit policy unchanged:
  suffix-based 755 for `*-qnx`/`.sh`/`fsrender` (probed), other
  files take umask defaults (0660 in probe), `.so` included.
- **L3 — partial.** Rollback now requires and uses `--bundle`;
  refusals are clean `REFUSED:`/rc=2 in probed malformed cases.
  Residual: dry-run against HU path allowed, no confirmation/
  `--yes` distinction.
- **L4 — partial.** Coverage grew to 35 tests in the two
  installable suites, including one regression test per headline
  finding, all passing here. Still uncovered: every residual
  above — replaced-sidecar tamper, format-1 downgrade, crafted
  journal naming an allowlisted folder, partial-install rollback
  deleting the original, oversized/deep/symlink foreign
  manifests, payload-manifest connector mismatch, dry-run
  backup-collision, documentation-range gateways, lying-size
  total cap, case-collision folders.

Bottom line: the Phase 10 fix closes the original foreign-folder
(NBT-AAD) deletion path and makes the normal install/rollback
path verifiable end to end, but C1/C2/H1 are not fully fixed:
trust still enters through an auto-accepted sidecar and an
unauthenticated journal, and one crash window converts rollback
into deletion of the original folder. Before any car use, at
minimum: require journal `bundle`+`bundle_sha256` to match (no
`None`), never delete a `replaced` folder whose backup is
missing, and treat the sidecar value as the thing to verify
out-of-band (or pin `--expected-sha256`).

## Phase 10 FINAL RE-AUDIT (Auditor A, 9.3.1-rc1, FIX2)

Independent, PC/synthetic only (`/tmp`), no car, no Windows exe.
Against `docs/phase10-fix-framework.md` FIX2 section +
`docs/phase10-fix2-logic-licence.md`, current `installer.py`/
`build_bundle.py`, and the shipped 9.3.1 bundles. Adversarial
synthetic bundles/journals/Plugins trees in addition to the
shipped suites; real slim + full-default installed to synthetic
Plugins with foreign `NbtAad/keep.bin`, rollback-dry-run, then
rolled back (foreign byte-identical, all 11 apps removed,
journal `.done`).

Artifacts verified: full `mdeck-suite-9.3.1-rc1.zip`
18,700,554 B, 215 entries, sha256 `043564ef…4187cd`; slim
`mdeck-suite-9.3.1-rc1-slim.zip` 8,900,824 B, 128 entries,
sha256 `80bd11f3…bef198`. Both match sidecars and the fix doc,
format-2, listed files = entries minus the two manifest files,
every listed size/sha256 recomputed OK, in-zip `installer.py`
byte-identical to source, builder `verify()` 0 problems both,
slim rebuild here byte-identical (same toolchain). Shipped
suites `test_bundle.py` + `test_phase10_fix.py` +
`test_phase10_fix2.py` + `test_phase10_fix2_licence.py`:
64/64 OK.

### Counts

| Verdict | Count | IDs |
|---|---:|---|
| Fixed | 4 | C3, H4, H5, M1 |
| Partial | 14 | C1, C2, H1, H2, H3, H6, M2, M3, M4, M5, M6, L1, L3, L4 |
| Remaining | 1 | L2 |
| **Total** | **19** | |

"Fixed" = headline exploit closed and probed here; "partial" =
headline closed but a named residual was demonstrated/traced.
Up from the 9.3.0 re-audit (1 fixed / 17 partial / 1 remaining).

### Pre-car minimums (9.3.0 bottom line) — ALL MET, probed

1. **Journal identity**: missing/`None`/mismatched `bundle` or
   `bundle_sha256` refuses and deletes nothing (shipped tests
   re-run + variants here). `verified` must be a bool;
   `replaced` must be a subset of `added`; duplicates refuse.
2. **Missing-backup replaced folder never deleted**: no-hashes
   and hash-mismatched originals refuse before any deletion
   (sibling added folder also survives); provably-unchanged
   original (journal `replaced_hashes` match) is preserved
   while the rest rolls back. This was the H1 crash-window
   data-loss bug; it is closed.
3. **Sidecar trust**: destructive install/rollback on sidecar
   auto-trust alone refuse (rc=2, no writes); dry-run is
   allowed with a loud warning. Pinned `--expected-sha256`
   refuses a rehashed tamper even with a replaced sidecar.
   `--confirm-sidecar-sha256` is an explicit user assertion
   that the sidecar value was verified out-of-band — probed:
   a tampered bundle + replaced sidecar + that flag installs.
   That is the documented trust decision, not a bypass, but
   the pinned-hash route is the only one that verifies
   anything. Format-1 downgrade and format-2-without-
   `bundle-manifest.sha256` both refuse.

### Per-ID verdicts

- **C1 — partial.** Minimum met (above). Residuals: no signing
  key (authenticity = out-of-band hash only), library API
  still defaults `require_external=False` (CLI forces it),
  dry-run accepts sidecar trust (warning only, writes
  nothing).
- **C2 — partial.** Foreign-folder journal, missing/mismatched
  identity, double rollback all refuse; validation precedes
  deletion. Residual, probed: a crafted journal carrying the
  **public** correct `bundle` + `bundle_sha256` (unknown extra
  keys and `manifest_sha256: null` also accepted) deletes a
  pre-existing allowlisted `Plugins/MBoost` never installed,
  and rollback deletes post-install user files placed in an
  added folder (added content is not hash-checked). The
  journal is identity-bound, not authenticated; anyone who can
  write the backup journal and run rollback can delete the
  19 MDeck folder names. Foreign folders (NBT-AAD) remain
  unreachable. Symlinked added folder: link unlinked only,
  target preserved (probed).
- **C3 — fixed.** Allowlist exact; probed again via M1/schema
  variants below, nothing journalled on refusal.
- **H1 — partial.** Journal-first + fsync, backup collision,
  free space on **both** filesystems, replaced hashes
  verified, backup chmod 700 (probed), missing-backup minimum
  met (above). Residuals: app files still written in place
  (no staging rename), cross-filesystem interrupted move can
  leave a partial backup whose hash mismatch makes rollback
  refuse entirely (fail-closed, manual recovery).
- **H2 — partial.** Oversized (>256 KB), too-deep (>6),
  symlinked/non-regular/directory-named manifests, symlinked
  foreign folder, `<id type="x">`, deep (≤6) manifests,
  unmarked squatter (conflict; `--allow-replace-unmarked`
  replaces with backup + rollback restore, probed in shipped
  tests), marked wrong-connector squatter, case-colliding
  `mboost`, and payload-manifest connector mismatch all
  conflict/refuse. Residual, probed: non-canonical XML holder
  syntax is missed (no conflict) — `<id>260</id>` without the
  `<pluginAppConnector>` wrapper, entity `&#50;60`, CDATA,
  uppercase tags, namespaced tags, `+260`. Canonical,
  whitespace, comment-between, single-quoted-attribute,
  nested-element and `0260` forms are found. Whether the HU
  parser accepts the missed forms is unproven; a real foreign
  app using them would be invisible to the scan. Manual
  Plugins inventory before first install remains required.
- **H3 — partial.** As before: HU prefixes with boundaries,
  symlink refusals, rollback unlinks symlinks only. Residual
  probed: mounted/other-node HU spellings (`/mnt/hu/Plugins`,
  `/net/other/...`) still accepted — detection is path
  spelling, not device; TOCTOU remains in principle.
- **H4 — fixed.** Dry-run runs the identical preflight:
  missing `--backup`/`--gateway`, backup collision, existing
  journal, bad gateway and HU plugins/backup paths all refuse
  (rc=2, probed); connector conflicts print the diff and exit
  1 with nothing written (probed). `--rollback --dry-run`
  prints the plan only. No interactive confirmation prompt
  (see L3) — the explicit CLI invocation is the confirmation.
- **H5 — fixed.** RFC1918 + link-local allowlist only.
  Probed refused: documentation, benchmarking, CGNAT,
  loopback/public/reserved (shipped), subnet network/broadcast
  incl. `169.254.199.0/.255`, `169.254.0/24`, `169.254.255/24`,
  leading-zero/whitespace/hex forms, `172.32.0.1`. Accepted:
  `169.254.199.1`, RFC1918 hosts. Wrong-but-private gateway
  and gateway == HU remain undiscoverable by the installer;
  the gateway must come from ENET discovery.
- **H6 — partial.** Actual `file_size` caps/equality checked
  before decompression (lying declared sizes refuse, probed
  in shipped tests), entry/total/manifest caps, ratio cap,
  duplicate JSON keys, clean refusals. Tree hashing is
  streaming with file-count/total caps; foreign scan is
  count/depth capped. Residual (code trace): the scan's second
  walk (directory-named `*.manifest`) and `_tree_hashes`
  enumeration have no directory-count cap, so a pathological
  tree can make scan/rollback slow (not corrupt).
- **M1 — fixed.** Exact per-app filename allowlist + exact
  non-app entry allowlist; `evil.sh`, `diagbridg`,
  `libEvil.so`, stray `*-qnx`, top-level `evil-qnx`,
  `licenses/evil.txt` refuse even when declared + hashed
  (shipped tests re-run).
- **M2 — partial.** Builder `verify()` runs installer checks
  plus connector/autostart/weight/bytes, licences, ELF audit,
  per-folder licence text, attribution and slim-labelling
  gates (0 problems both bundles, run here); CalgonDD exe
  hash-pinned. Residual: clone texts, iDriveDeck packages
  (sha recorded, never compared) and OwlDrive tree are still
  unpinned build inputs; ALL_Images identified by 64-bit sha
  prefix.
- **M3 — partial.** Atomic output, overwrite guard, sidecar;
  slim rebuild here byte-identical. Residual: same-toolchain
  only (deflate/Python unpinned), sidecar write non-atomic,
  `--out` may overwrite an existing release zip.
- **M4 — partial.** Backup chmod 700, hashes verified before
  deletion, nesting/root/samefile checks. Residual:
  same-filesystem not required (H1), check-then-use TOCTOU.
- **M5 — partial.** Foreign byte-identical on the real slim
  and full-default paths (probed); case-collision now
  conflicts (H2). Residual: metadata (ownership/xattrs/
  timestamps) not preserved across filesystems/recreated
  trees — "byte-identical" is content-only.
- **M6 — partial.** Unknown top-level and app-row keys now
  refuse (probed); format/case-collision/duplicate/directory
  entries refuse. Residual, probed: unknown per-file metadata
  keys and wrong `car`/`framework_pair` values are accepted
  when the chain hash is recomputed (chain covers them, so
  this needs the external hash to also be the tamperer's —
  authenticity, C1, is the control; the schema does not pin
  the values).
- **L1 — partial.** Boundary matching + `/fs/sda1` fixed;
  mounted HU paths missed (H3).
- **L2 — remaining.** Exec-bit policy unchanged: suffix-based
  755 for `*-qnx`/`.sh`/`fsrender`; other files take umask
  defaults (0660 probed, `.so` included).
- **L3 — partial.** Rollback requires `--bundle`; dry-run HU
  path refuses; clean `REFUSED:`/rc=2. Residual: no
  confirmation/`--yes` distinction for destructive runs.
- **L4 — partial.** 64 shipped tests across the four suites,
  all passing, incl. one regression per FIX2 residual.
  Still uncovered: crafted journal with correct public
  identity, non-canonical XML holder syntax, wrong
  `car`/`framework_pair` with recomputed chain, mounted-HU
  path spelling.

### Bottom line / pre-car blockers

No installer blocker remains for a **personal, parked, staged**
install provided all of: (1) bundle sha256 pinned via
`--expected-sha256` from an out-of-band value (not blind
`--confirm-sidecar-sha256`); (2) dry-run clean (rc=0) with the
real `--backup`/`--gateway`; (3) manual Plugins inventory
first (H2 non-canonical syntax + diagbridge + foreign
holders), because the scan is canonical-syntax only;
(4) fresh backup folder, journal + backup kept until rollback
is no longer wanted, backup/journal treated as trusted (C2);
(5) personal-only apps only with `--allow-personal-only` and
never redistributed (audit B). `--apply` and HU paths are
refused by design; the car copy step is manual/the maintainer-gated.
Car-proven remains 0/11 as a set — load proof is the parked
iDrive restart, which no PC audit can substitute. Residual
risks above (journal authentication, mounted-HU spelling,
metadata, exec bits) are accepted-risk items for that staged
install, not blockers, because each needs write access or a
path spelling the operator controls.
