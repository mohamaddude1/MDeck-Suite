"""Phase 18 Team 3: native gate provenance citations, slim
source-generated floor, signing readiness. PC only; canonical
9.3.17-rc1 at Phase 18 integration, UNSIGNED, native QNX 0/15, car 0/11.
No bundle rebuilt/bumped, no exe, no push, no car.
"""
import collections
import hashlib
import io
import json
import pathlib
import sys
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
FW = ROOT / "framework"
sys.path.insert(0, str(FW))
sys.path.insert(0, str(FW / "signing"))


def lines(rel):
    return (ROOT / rel).read_text(errors="replace").splitlines()


def cited(rel, lo, hi, *tokens):
    ls = lines(rel)
    assert 1 <= lo <= hi <= len(ls), (rel, lo, hi, len(ls))
    text = "\n".join(ls[lo - 1:hi])
    for tok in tokens:
        assert tok in text, (rel, lo, hi, tok, text[:200])
    return text


class NativeCitationTests(unittest.TestCase):
    """Every headline gate citation resolves to the claimed
    upstream line(s) in the pinned clones."""

    CAL = "repos/Custom-ID6-Apps/source/native/build.sh"
    IDD = "repos/iDriveDeck/source/native/build.sh"
    OWL = "repos/dds-owldrive-mg1/tools/build.sh"

    def test_env_pair_path_variant_citations(self):
        for rel in (self.CAL, self.IDD):
            cited(rel, 4, 6, "QNX_HOST", "QNX_TARGET",
                  "QNX_CONFIGURATION")
            cited(rel, 7, 8, "NBTEVO_FRAMEWORKS_DIR",
                  "NBTEVO_RUNTIME_DIR")
            cited(rel, 9, 11, "libAppFramework.A.so",
                  "libCoreFramework.A.so", "Missing private")
            cited(rel, 12, 12, 'PATH="$QNX_HOST/usr/bin:$PATH"')
            cited(rel, 14, 18, "libm.so.2", "libsocket.so.3",
                  "libstdc++.so.6")
            cited(rel, 19, 20, "-dumpversion", "-dumpmachine")
        cited(self.OWL, 16, 20, "QNX_HOST", "QNX_TARGET",
              "QNX_CONFIGURATION", 'PATH="$QNX_HOST/usr/bin:$PATH"',
              "4.4.2,gcc_ntoarmv7le")

    def test_compile_link_flag_citations(self):
        cited(self.CAL, 21, 22, "-V4.4.2,gcc_ntoarmv7le",
              "-Wc,-std=c99", "_gpp", "-lang-c++",
              "-Wc,-std=gnu++98", "-Wall -Wextra -Werror")
        cited(self.IDD, 21, 22, "-include stddef.h",
              "-mno-unaligned-access", "-D_QNX_SOURCE")
        cited(self.CAL, 32, 32, "worker()", "-lm -lsocket")
        cited(self.IDD, 27, 27, "worker()", "-lm -lsocket")
        cited(self.CAL, 44, 46, "-Isdk", "-fno-exceptions",
              "-fPIC -shared", "--allow-shlib-undefined",
              "-soname,libMBoost.so")
        cited(self.IDD, 50, 52, "-Isdk", "-fno-exceptions",
              "--allow-shlib-undefined", "-soname,")
        cited(self.OWL, 35, 38, "-Wc,-std=gnu99",
              "-Wc,-std=gnu++98", "-fvisibility=hidden",
              "-fvisibility-inlines-hidden", "pluginAppInfo")
        self.assertNotIn("-Werror", lines(self.OWL)[34])
        cited(self.OWL, 81, 86, '-I"$SDK"', "--exclude-libs,ALL",
              "--allow-shlib-undefined", "-soname,lib$app.so",
              "libAppFramework.A.so", "-lm -lsocket", "$LIBGCC")
        cited(self.CAL, 122, 122, "-static", "fileops.c")
        cited(self.IDD, 47, 47, "-static", "fileops.c")

    def test_gate_and_divergence_citations(self):
        # Licence-exit: OwlDrive only.
        cited(self.OWL, 132, 132, "qcc -V", "not found/licensed")
        for rel in (self.CAL, self.IDD):
            self.assertNotIn("qcc -V >/dev/null",
                             "\n".join(lines(rel)))
        # MStrobe gates: upstream default 0, opposite MDeck.
        cited(self.CAL, 97, 99, "MSTROBE_GATES", "Default 0")
        # nm gate: iDriveDeck bd_ pattern.
        cited(self.IDD, 111, 119, "arm-unknown-nto-qnx6.5.0eabi-nm",
              "-D -u", "bd_")
        # OwlDrive aeabi/export are prints, not gates.
        cited(self.OWL, 90, 93, "__aeabi", "exports=", "printf")
        cited(self.OWL, 32, 33, "libgcc.a", "__aeabi")
        cited(self.OWL, 65, 65, "never staged or shipped")
        cited(self.OWL, 29, 30, 'sdk/"*.h',
              "libAppFramework.A.so")
        cited(self.OWL, 111, 118, "libscreen.so.1",
              "missing libscreen")
        # Licence-flake retry: CalgonDD mtools only.
        cited("repos/Custom-ID6-Apps/source/native/mtools/"
              "build_mtools.sh", 23, 23,
              "licence check sometimes fails once")
        cited("repos/Custom-ID6-Apps/source/native/mtools/"
              "build_mtools.sh", 32, 32, ".manifest", ".xml")
        # DescFiles copy: iDriveDeck fullscreen/companions.
        cited("repos/iDriveDeck/source/fullscreen/native/"
              "build.sh", 34, 34, ".manifest", ".xml")
        cited("repos/iDriveDeck/source/fullscreen/native/"
              "build.sh", 4, 5, "NBTEVO_FRAMEWORKS_DIR",
              "NBTEVO_RUNTIME_DIR")
        # Stub ABI honesty: upstream struct object.
        cited("repos/Custom-ID6-Apps/source/native/src/"
              "mboost.cpp", 783, 783,
              "PluginAppInfo pluginAppInfo")
        cited("repos/dds-owldrive-mg1/src/libHealthOwl.cpp",
              196, 198, 'visibility("default")',
              "PluginAppInfo pluginAppInfo")
        cited("repos/iDriveDeck/source/native/sdk/bmw_list.h",
              1, 5, "reconstructed", "libAppFramework.A.so")
        # Pair pins + SDP 8.0 != 6.5 + do-not-redistribute.
        cited("repos/iDriveDeck/source/docs/"
              "installer-profiles.json", 75, 82,
              "NBTevo_V20153I", "NBTevo_W20204I",
              "085b7f2a", "56705e56")
        cited("repos/iDriveDeck/source/docs/BUILD.md", 31, 34,
              "SDP 8.0", "does not establish entitlement")
        cited("repos/Custom-ID6-Apps/source/docs/BUILD.md",
              83, 83, "Do not redistribute")
        cited("repos/Custom-ID6-Apps/source/tools/"
              "build_native.py", 18, 25, 'which("qcc")',
              "licensed SDP 6.5", "Missing private framework")
        cited("repos/Custom-ID6-Apps/source/profiles.go", 4, 6,
              "SHA-256 pair", "accepted when")

    def test_mdeck_added_labels_and_qnxport_honesty(self):
        port = (FW / "QNX-PORT.md").read_text()
        # Stale Phase 7 scaffold claim is gone; refusal is exact.
        self.assertNotIn("make -C framework/native qnx\n#    =",
                         port)
        self.assertIn("`make -C framework/native qnx` REFUSES",
                      port)
        self.assertIn("make -C framework/native qnx-stub", port)
        self.assertIn("MDeck-added safety", port)
        # Phase 19: aeabi IS gated now (MDeck-added); the
        # Phase 18 "not gated" divergence is historical in
        # QNX-PORT s7, superseded by s8.
        self.assertIn("no undefined `__aeabi_*`", port)
        self.assertIn("Phase 19 addendum", port)
        self.assertIn("opposite** of the CalgonDD default 0",
                      port)
        self.assertIn("0/15", port)
        mk = (FW / "native/Makefile").read_text()
        cm = (FW / "native/CMakeLists.txt").read_text()
        for text in (mk, cm):
            self.assertIn("MDeck-added", text)
            self.assertIn("REFUSED: no real QNX payload", text)
            self.assertIn("QNX STUB link-shape only", text)
            self.assertIn("085b7f2a9f96734be51621a70a04c24d0"
                          "1525eb5e9852f45c845a7d2f4ae4c67", text)
            self.assertIn("56705e56c349d9ae57a7782bd39b795cfc0"
                          "1391ba8ff155046f32fbe8ffad2cb", text)
        from mdeck import native_readiness as nr
        self.assertEqual(len(nr.MAKEFILE_GATES), 28)  # +4 Phase 19
        self.assertEqual(len(nr.CMAKE_GATES), 23)  # +1 D18-04, +5 P19
        audit = nr.audit_native()
        gates = audit["makefile_gates"] + audit["cmake_gates"]
        self.assertTrue(all(g["present"] for g in gates),
                        [g for g in gates if not g["present"]])


class SlimFloorTests(unittest.TestCase):
    """Canonical slim census is at the source-generated floor:
    25 carved ELF + MStrobe pack (20/26 regenerated)."""

    @classmethod
    def setUpClass(cls):
        cls.path = (FW / "installable-routes/dist/"
                    "mdeck-suite-9.3.17-rc1-slim.zip")
        cls.z = zipfile.ZipFile(cls.path)
        cls.m = json.loads(cls.z.read("bundle-manifest.json"))

    def test_canonical_identity_and_census(self):
        data = self.path.read_bytes()
        self.assertEqual(len(data), 8913996)
        self.assertEqual(
            hashlib.sha256(data).hexdigest(),
            "c5b2379d396fee8300916d3af0a130e4a3fcfafca96212a5"
            "a2d3d0ce5f1803bb")
        self.assertEqual(len(self.z.namelist()), 120)
        counts = collections.Counter(
            v["source"] for v in self.m["files"].values())
        self.assertEqual(dict(counts), {
            "cal": 34, "cal-carved": 26,
            "cal-source-generated": 7, "idd-source": 4,
            "idd-source-generated": 2, "idd:road-jet.zip": 2,
            "idd:sportdeck.zip": 2, "mdeck-generated": 29,
            "owl": 5, "upstream licence/notice": 7})
        self.assertEqual(len(self.m["files"]), 118)

    def test_carved_floor_25_elf_plus_mstrobe_pack(self):
        carved = [k for k, v in self.m["files"].items()
                  if v["source"] == "cal-carved"]
        packs = [k for k in carved
                 if k.endswith("_ALL_Images.zip")]
        elf = [k for k in carved if k not in packs]
        self.assertEqual(packs,
                         ["apps/MStrobe/MStrobe_ALL_Images.zip"])
        self.assertEqual(len(elf), 25)
        for k in elf:
            self.assertEqual(self.z.read(k)[:4], b"\x7fELF", k)
        pack = zipfile.ZipFile(io.BytesIO(
            self.z.read(packs[0])))
        self.assertEqual(len(pack.namelist()), 26)
        carved_entries = {"57620.png", "57621.png", "57622.png",
                          "57623.png", "57624.png", "57626.png"}
        self.assertTrue(carved_entries <= set(pack.namelist()))
        asset = zipfile.ZipFile(
            FW / "installable-routes/assets/phase16/"
            "MStrobe_ALL_Images.zip")
        self.assertEqual(len(asset.namelist()), 20)
        self.assertFalse(carved_entries & set(asset.namelist()))
        # No generator in the pinned clone names the 6 entries:
        # only the XML layout + stage_payload ID list mention
        # them (spec, not a generator).
        hits = []
        for base in ("repos/Custom-ID6-Apps/source/native/tools",
                     "repos/Custom-ID6-Apps/source/tools"):
            for p in (ROOT / base).rglob("*"):
                if p.is_file() and p.suffix in (".py", ".xml"):
                    t = p.read_text(errors="replace")
                    if "57620" in t or "57626" in t:
                        hits.append(str(p.relative_to(ROOT)))
        self.assertEqual(sorted(hits), [
            "repos/Custom-ID6-Apps/source/native/tools/"
            "layouts/MStrobe.xml",
            "repos/Custom-ID6-Apps/source/tools/stage_payload.py"])

    def test_generated_and_inference_exact(self):
        gen = sorted(k for k, v in self.m["files"].items()
                     if v["source"].endswith("source-generated"))
        self.assertEqual(len(gen), 9)  # 7 cal + 2 idd
        self.assertTrue(all(k.endswith("_ALL_Images.zip")
                            for k in gen))
        inference = sorted(
            k for k, v in self.m["files"].items()
            if v["source"] in ("idd:sportdeck.zip",
                               "idd:road-jet.zip"))
        self.assertEqual(inference, [
            "apps/RoadJet/libRoadJet.so",
            "apps/RoadJet/road-jet-qnx",
            "apps/SportDeck/libSportDeck.so",
            "apps/SportDeck/sportdeck-collector-qnx"])
        for k in inference:
            self.assertEqual(self.z.read(k)[:4], b"\x7fELF", k)
        prov = self.m["provenance"]
        self.assertEqual(prov["calgondd_shipped_carved_files"], 26)
        self.assertEqual(
            prov["calgondd_shipped_carved_elf_files"], 25)
        self.assertEqual(
            prov["calgondd_shipped_carved_pack_files"], 1)
        self.assertEqual(
            prov["calgondd_shipped_cal_source_generated_files"], 7)


class SigningReadinessTests(unittest.TestCase):
    def test_pins_slots_and_no_key_material(self):
        import ceremony_dryrun as cd
        import mdeck_sign
        self.assertEqual(mdeck_sign.MIN_SIGNABLE_VERSION,
                         (9, 3, 17, 1))
        self.assertEqual(
            [(c[0], c[2], c[4]) for c in cd.CANONICAL],
            [("slim", 8913996, 120), ("full", 18689911, 215)])
        for _name, rel, size, sha, entries in cd.CANONICAL:
            p = ROOT / rel
            data = p.read_bytes()
            self.assertEqual(len(data), size)
            self.assertEqual(hashlib.sha256(data).hexdigest(), sha)
            self.assertEqual(len(zipfile.ZipFile(p).namelist()),
                             entries)
            self.assertFalse(pathlib.Path(
                str(p) + ".sig.json").exists())
        installer = (FW / "installable-routes/installer.py"
                     ).read_text()
        self.assertIn("PINNED_PUBKEYS_HEX = ()", installer)
        self.assertIn("REVOKED_KEY_IDS = frozenset()", installer)
        for base in (FW / "signing",
                     FW / "installable-routes/dist"):
            for pat in ("*.key", "*.sig.json", "pin.json"):
                self.assertEqual(list(base.glob(pat)), [],
                                 (base, pat))
        summary = cd.checklist_summary()
        self.assertEqual(summary["total"], 14)
        self.assertEqual(summary["blocking"], 13)
        # Report phase must not lag the canonical pins again.
        src = (FW / "signing/ceremony_dryrun.py").read_text()
        self.assertIn('"phase": 19,', src)


if __name__ == "__main__":
    unittest.main()
