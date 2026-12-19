"""Phase 12 (Team 1): native-payload readiness, mechanically checked.

PC-only host logic. Nothing here connects to a car, stages a bundle,
edits installer code, contacts an author, or buys anything. It answers
three questions with evidence instead of prose:

1. Native workers readiness -- parse the portable C99 headers, sources,
   parity harnesses and shared vectors in ``framework/native/`` and
   report, per function, declared / defined / harness-exercised, plus
   the Makefile flag and refusal gates. A declared function with no
   harness kind is a parity gap (Phase 12 found and closed six in the
   workers header; see docs/phase12-team1-improvement.md).
2. SDP acquisition routes -- the route table from
   ``docs/qnx-host-options.md``, each claim tied to a citation
   (repo-relative path + exact needle) that ``verify_sdp_evidence``
   re-checks against the clones in ``repos/``. Docs in repos only:
   no web, no purchase, no author contact. Costs that no clone states
   stay UNVERIFIED; no dollar figure is invented here.
3. Twin-bank / 36-registry payload gaps -- what config/resource routes
   already close, what is bounded or label-only in the shipped
   payload, and what remains SDP-only, car-capture, or a the maintainer decision.
   Built from ``mdeck.payload_config`` + ``mdeck.registry`` so the
   counts are computed, not re-typed.

Plus ``measure_logic`` / ``measure_startup``: host performance and
startup measurements of the scan/logic paths, with checksums so a
fast-but-wrong run cannot pass unnoticed. Host timings say nothing
about QNX head-unit timing (upstream BUILD.md says the same).

Honest tiers are inputs, not outputs of this module: installable
candidate 11/11 default connectors, car-proven 0/11, MDeck-native
QNX payload 0/15. Nothing measured here raises those numbers; only a
licensed SDP 6.5 build plus a parked-car restart can.
"""
import re
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

from . import payload_config, registry, workers

FRAMEWORK_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = FRAMEWORK_ROOT.parent

# ----------------------------------------------------------------------
# 1. Native workers readiness (mechanical audit)
# ----------------------------------------------------------------------

# Declared in mdeck_logic.h, exercised by the Phase 6 sanitizer edge
# snippet (tests/test_phase6_native.py) and called internally by
# mdeck_voltage_guard_init, but with no shared parity vector kind:
# it fills a config struct with float defaults, so a canonical
# integer vector line would not prove parity. Classified, not hidden.
LOGIC_EDGE_ONLY = ("mdeck_voltage_config_default",)


def _read(path):
    try:
        return Path(path).read_text(errors="replace")
    except OSError:
        return ""


def _strip_c_comments(text, strip_literals=False):
    """Remove /* */ and // comments (Phase 15 D-L6: a name in
    a comment is not a declaration, definition or harness
    use).  With strip_literals, string/char literal contents
    go too (Phase 16 R-L3: "\\"mw_fake(int);\\"" declares
    nothing); _harness_kinds keeps literals because the kind
    names live in strcmp strings.  The audit stays textual --
    labelled as such in audit_native() -- but a comment- or
    string-only regression no longer passes it."""
    out, i, n = [], 0, len(text)
    while i < n:
        if text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            out.append(" ")
        elif text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif text[i] in "\"'":
            quote, j = text[i], i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == quote:
                    j += 1
                    break
                j += 1
            out.append('""' if strip_literals else text[i:j])
            i = j
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def _strip_hash_comments(text):
    """Strip full-line and trailing # comments (Makefile and
    CMake; Phase 16 R-L3: `FOO=bar # -V4.4.2,...` is not a
    gate).  A # inside single/double quotes or escaped \\#
    is kept, so quoted refusal/banner needles still count."""
    out_lines = []
    for line in text.splitlines():
        buf, quote, i = [], None, 0
        while i < len(line):
            ch = line[i]
            if quote:
                buf.append(ch)
                if ch == "\\" and i + 1 < len(line):
                    buf.append(line[i + 1])
                    i += 2
                    continue
                if ch == quote:
                    quote = None
                i += 1
            elif ch in "\"'":
                quote = ch
                buf.append(ch)
                i += 1
            elif ch == "\\" and i + 1 < len(line) \
                    and line[i + 1] == "#":
                buf.append("#")
                i += 2
            elif ch == "#":
                break
            else:
                buf.append(ch)
                i += 1
        out_lines.append("".join(buf))
    return "\n".join(out_lines)


# Back-compat name (Phase 15 tests/callers).
_strip_make_comments = _strip_hash_comments


# ----------------------------------------------------------------------
# Phase 19 D19-09: preprocessor-disabled and dead-branch code is
# not declared/defined/used.  The audit is still textual (not a
# compiler proof), but `#if 0 ... mw_fake ... #endif` and
# `if (0) mw_fake(1);` no longer count.  Object-like macros
# defined in the file are tracked (include guards work);
# identifiers with no in-file definition evaluate to 0, exactly
# as the C preprocessor treats them.  Compiler-predefined names
# (__cplusplus, __GNUC__) therefore read as undefined here --
# the blocks they guard in this tree hold no mw_/mdeck_
# declarations, and the label stays textual.
# ----------------------------------------------------------------------

_PP_TOKEN = re.compile(
    r"\s*(?:(0[xX][0-9a-fA-F]+|\d+)[uUlL]*"
    r"|([A-Za-z_]\w*)"
    r"|(<<|>>|<=|>=|==|!=|&&|\|\||[-+*/%<>&^|!~?:()]))")


def _pp_eval(expr, macros, depth=0):
    """Integer value of a #if expression, or None if it cannot
    be evaluated textually (caller treats None as disabled --
    fail closed for an audit).  Recursive descent over the C
    operator precedence ladder; division/modulo by zero and
    oversized shifts refuse."""
    if depth > 8:
        return None
    tokens = []
    pos = 0
    expr = expr.strip()
    while pos < len(expr):
        m = _PP_TOKEN.match(expr, pos)
        if not m or m.end() == pos:
            return None
        pos = m.end()
        num, ident, op = m.groups()
        if num is not None:
            tokens.append(("num", int(num, 0)))
        elif ident is not None:
            tokens.append(("id", ident))
        else:
            tokens.append(("op", op))
    tokens.append(("end", None))
    state = {"i": 0}

    def peek():
        return tokens[state["i"]]

    def take(kind=None, val=None):
        tok = tokens[state["i"]]
        if kind is not None and tok[0] != kind:
            raise ValueError
        if val is not None and tok[1] != val:
            raise ValueError
        state["i"] += 1
        return tok

    def primary():
        kind, val = peek()
        if kind == "num":
            take()
            return val
        if kind == "id":
            take()
            if val == "defined":
                if peek() == ("op", "("):
                    take()
                    name = take("id")[1]
                    take("op", ")")
                else:
                    name = take("id")[1]
                return 1 if name in macros else 0
            if val in macros:
                inner = _pp_eval(macros[val], macros, depth + 1)
                if inner is None:
                    raise ValueError
                return inner
            return 0     # undefined identifier: 0, as in C
        if (kind, val) == ("op", "("):
            take()
            v = ternary()
            take("op", ")")
            return v
        raise ValueError

    def unary():
        kind, val = peek()
        if (kind, val) in (("op", "!"), ("op", "~"),
                           ("op", "-"), ("op", "+")):
            take()
            v = unary()
            return {"!": 0 if v else 1, "~": ~v,
                    "-": -v, "+": v}[val]
        return primary()

    def binary(level):
        ops = (("|",), ("^",), ("&",), ("==", "!="),
               ("<", "<=", ">", ">="), ("<<", ">>"),
               ("+", "-"), ("*", "/", "%"))
        if level == len(ops):
            return unary()
        left = binary(level + 1)
        while peek()[0] == "op" and peek()[1] in ops[level]:
            op = take()[1]
            right = binary(level + 1)
            if op == "|":
                left = left | right
            elif op == "^":
                left = left ^ right
            elif op == "&":
                left = left & right
            elif op == "==":
                left = 1 if left == right else 0
            elif op == "!=":
                left = 1 if left != right else 0
            elif op == "<":
                left = 1 if left < right else 0
            elif op == "<=":
                left = 1 if left <= right else 0
            elif op == ">":
                left = 1 if left > right else 0
            elif op == ">=":
                left = 1 if left >= right else 0
            elif op in ("<<", ">>"):
                if not 0 <= right < 63:
                    raise ValueError
                left = left << right if op == "<<" else left >> right
            elif op == "+":
                left = left + right
            elif op == "-":
                left = left - right
            elif op == "*":
                left = left * right
            elif op == "/":
                if right == 0:
                    raise ValueError
                left = abs(left) // abs(right) * \
                    (1 if (left < 0) == (right < 0) else -1)
            elif op == "%":
                if right == 0:
                    raise ValueError
                left = left - (abs(left) // abs(right) *
                               (1 if (left < 0) == (right < 0)
                                else -1)) * right
        return left

    def logic_or():
        left = logic_and()
        while peek() == ("op", "||"):
            take()
            right = logic_and()
            left = 1 if (left or right) else 0
        return left

    def logic_and():
        left = binary(0)
        while peek() == ("op", "&&"):
            take()
            right = binary(0)
            left = 1 if (left and right) else 0
        return left

    def ternary():
        cond = logic_or()
        if peek() == ("op", "?"):
            take()
            yes = ternary()
            take("op", ":")
            no = ternary()
            return yes if cond else no
        return cond

    try:
        value = ternary()
        if peek()[0] != "end":
            return None
        return value
    except (ValueError, IndexError, RecursionError):
        return None


def _strip_pp_disabled(text):
    """Remove preprocessor-disabled blocks (#if 0 / #ifdef
    UNDEFINED / #elif / #else chains) and the directive lines
    themselves.  In-file object-like #define values are tracked
    for later #if evaluation; function-like macros are recorded
    as defined with no evaluable value.  Unterminated or
    unevaluable conditionals disable their block (fail closed).
    Input is expected comment-stripped."""
    # Join backslash-continued lines first (directives and
    # macro definitions may span them).
    text = re.sub(r"\\\n", " ", text)
    macros = {}
    out = []
    # Stack frames: [parent_active, branch_taken, active]
    stack = []
    active = True
    for line in text.splitlines():
        m = re.match(r"\s*#\s*(\w+)\b[ \t]*(.*)$", line)
        if m:
            directive, rest = m.group(1), m.group(2).strip()
            if directive in ("if", "ifdef", "ifndef"):
                if directive == "if":
                    value = _pp_eval(rest, macros) if active else 0
                    cond = bool(value)
                elif directive == "ifdef":
                    name = rest.split()[0] if rest.split() else ""
                    cond = name in macros
                else:
                    name = rest.split()[0] if rest.split() else ""
                    cond = name not in macros
                stack.append([active, cond, active and cond])
                active = stack[-1][2]
                continue
            if directive == "elif" and stack:
                parent, taken, _was = stack[-1]
                if taken or not parent:
                    stack[-1][2] = False
                else:
                    cond = bool(_pp_eval(rest, macros))
                    stack[-1][1] = cond
                    stack[-1][2] = cond
                active = stack[-1][2]
                continue
            if directive == "else" and stack:
                parent, taken, _was = stack[-1]
                stack[-1][1] = True
                stack[-1][2] = parent and not taken
                active = stack[-1][2]
                continue
            if directive == "endif" and stack:
                stack.pop()
                active = stack[-1][2] if stack else True
                continue
            if directive == "define" and active:
                dm = re.match(r"([A-Za-z_]\w*)(\([^)]*\))?"
                              r"[ \t]*(.*)$", rest)
                if dm:
                    macros[dm.group(1)] = \
                        "" if dm.group(2) else dm.group(3).strip()
                continue
            if directive == "undef" and active:
                macros.pop(rest.split()[0] if rest.split() else "",
                           None)
                continue
            continue    # include/pragma/error/...: not code
        if active:
            out.append(line)
    return "\n".join(out)


def _strip_dead_branches(text):
    """Remove `if (0) stmt;`, `if (0) { ... }` (keeping any
    else branch) and `while (0) ...` from comment/literal-
    stripped C text (Phase 19 D19-09).  Textual only: constant
    folding beyond a literal 0 is the compiler's job."""
    pattern = re.compile(r"\b(?:if|while)\s*\(\s*0\s*\)")
    while True:
        m = pattern.search(text)
        if not m:
            return text
        i = m.end()
        while i < len(text) and text[i].isspace():
            i += 1
        if i < len(text) and text[i] == "{":
            depth, j = 0, i
            while j < len(text):
                if text[j] == "{":
                    depth += 1
                elif text[j] == "}":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            end = j + 1
        else:
            semi = text.find(";", i)
            if semi < 0:
                return text[:m.start()] + " " + text[m.end():]
            end = semi + 1
        # Keep an else branch: `if (0) A else B` -> `B` shape is
        # approximated by dropping only through the else keyword
        # when the dead branch was a block/statement, leaving B.
        rest = text[end:]
        else_m = re.match(r"\s*else\b", rest) \
            if text[m.start():].startswith("if") else None
        if else_m:
            text = text[:m.start()] + " " + rest[else_m.end():]
        else:
            text = text[:m.start()] + " " + text[end:]


def _c_active_text(text, strip_literals=True):
    """Comment/literal-stripped, preprocessor-active,
    dead-branch-stripped C text for the textual audit."""
    stripped = _strip_c_comments(
        text, strip_literals=strip_literals)
    return _strip_dead_branches(_strip_pp_disabled(stripped))


def _declared(header_text):
    return set(re.findall(
        r"\b(mw_\w+|mdeck_\w+)\s*\(",
        _c_active_text(header_text)))


def _defined(source_text):
    return set(re.findall(
        r"^(?:static\s+)?[\w\*\s]+?\b(mw_\w+|mdeck_\w+)\s*"
        r"\([^;]*\)\s*\{",
        _c_active_text(source_text), re.M))


def _harness_used(harness_text):
    return set(re.findall(
        r"\b(mw_\w+|mdeck_\w+)\s*\(",
        _c_active_text(harness_text)))


def _vector_kinds(vector_text):
    kinds = {}
    for line in vector_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        kind = line.split()[0]
        kinds[kind] = kinds.get(kind, 0) + 1
    return kinds


def _harness_kinds(harness_text):
    return set(re.findall(
        r'strcmp\(kind, "([a-z_0-9]+)"\)',
        _c_active_text(harness_text, strip_literals=False)))


def _audit_unit(root, header, source, harness, vectors):
    decl = _declared(_read(root / header))
    defs = _defined(_read(root / source))
    used = _harness_used(_read(root / harness))
    vector_text = _read(root / vectors)
    kinds = _vector_kinds(vector_text)
    unique = len({line.strip() for line in vector_text.splitlines()
                  if line.strip()
                  and not line.strip().startswith("#")})
    hkinds = _harness_kinds(_read(root / harness))
    return {
        "header": header, "source": source, "harness": harness,
        "vectors_file": vectors,
        "declared": sorted(decl),
        "declared_count": len(decl),
        "defined_count": len(decl & defs),
        "declared_not_defined": sorted(decl - defs),
        "harness_exercised": sorted(decl & used),
        "harness_exercised_count": len(decl & used),
        "declared_not_exercised": sorted(decl - used),
        "vector_total": sum(kinds.values()),
        "vector_unique": unique,   # R8: honest coverage figure
        "vector_kinds": dict(sorted(kinds.items())),
        "harness_kinds": sorted(hkinds),
        "kinds_without_vectors": sorted(hkinds - set(kinds)),
        "vector_kinds_without_harness": sorted(set(kinds) - hkinds),
    }


# Makefile gates a porter relies on, as exact needles. Provenance is
# mixed and labelled per gate in docs/phase16-team3-native.md (Phase
# 17 deltas, Phase 18 re-verification): compile/link flags are
# upstream-cited, while the bounded-token qcc parse, build-time pair
# sha256 and stub/refusal modes are MDeck-added safety -- never
# present those as upstream behaviour. Phase 19 provenance:
# PIC libgcc link OwlDrive-only (tools/build.sh:32-33,85),
# undefined-__aeabi gating MDeck-added (OwlDrive :91 prints),
# licence-flake retry adapted/narrowed to qcc -V probe from
# CalgonDD mtools build_mtools.sh:23, runtime soname links
# CalgonDD/iDriveDeck build.sh:14-18. If a needle disappears the
# QNX build silently changes shape, so it is a gap. Textual audit
# only, not a compiler proof.
MAKEFILE_GATES = (
    ("qcc C variant 4.4.2 gcc_ntoarmv7le",
     "-V4.4.2,gcc_ntoarmv7le"),
    ("C99 strict warnings", "-Wc,-std=c99"),
    ("-Wall -Wextra -Werror", "-Wall -Wextra -Werror"),
    ("ARM unaligned-access guard (QNX mode)", "-mno-unaligned-access"),
    ("visibility-hidden plugin", "-fvisibility=hidden"),
    ("exclude-libs plugin link", "--exclude-libs,ALL"),
    ("allow-shlib-undefined plugin link", "--allow-shlib-undefined"),
    ("soname plugin link", "-soname,libMDeckCodes.so"),
    ("MSTROBE_GATES=1 in Makefile (consumed by "
     "mdeck_workers.c #error guard, Phase 17)",
     "MSTROBE_GATES = 1"),
    ("QNX_HOST/usr/bin qcc lookup (upstream PATH prepend)",
     "$(QNX_HOST)/usr/bin/qcc"),
    ("nm-absent refusal, not silent (Phase 17)",
     "REFUSED: arm-unknown-nto-qnx6.5.0eabi-nm not found"),
    ("qcc licence refusal", "REFUSED: qcc not found"),
    ("unlicensed qcc refusal", "REFUSED: qcc present but unlicensed"),
    ("framework-pair refusal", "REFUSED: missing private framework"),
    ("nm undefined-project-symbol gate (mdeck_/mw_)",
     "imports an unlinked mdeck_"),
    ("sole-export nm gate", "want exactly [pluginAppInfo]"),
    ("ASan+UBSan workers target", "-fsanitize=address,undefined"),
    # Phase 15 D-M6 surfaces (Phase 16 R-L3: audit alone must
    # catch an M6 regression, not only the Phase 15 test).
    ("qnx payload refusal target (M6)", "qnx: qnx-check"),
    ("qnx payload refusal text (M6)",
     "REFUSED: no real QNX payload build exists yet"),
    ("qnx-stub target gated on qnx-check (M6)",
     "qnx-stub: qnx-check"),
    ("qnx-stub banner (M6)", "QNX STUB link-shape only"),
    ("bounded qcc 4.4.2 token parse (R-L1)",
     r"(?<![0-9.])4\.4\.2(?![0-9]|\.[0-9])"),
    ("pinned pair hash libAppFramework (M6)",
     "085b7f2a9f96734be51621a70a04c24d01525eb"
     "5e9852f45c845a7d2f4ae4c67"),
    ("pinned pair hash libCoreFramework (M6)",
     "56705e56c349d9ae57a7782bd39b795cfc01391"
     "ba8ff155046f32fbe8ffad2cb"),
    # Phase 19 residuals: PIC libgcc/__aeabi, licence retry,
    # runtime soname absolutise.  Phase 20: nm gates also
    # refuse weak-undefined (w) mdeck_/mw_/__aeabi_ symbols;
    # needle above pins the [Uw] shape, count unchanged.
    ("PIC libgcc.a default path (OwlDrive-only, Phase 19)",
     "arm-unknown-nto-qnx6.5.0eabi/4.4.2/pic/libgcc.a"),
    ("undefined __aeabi_* nm gate incl. weak w (MDeck-added, "
     "Phase 19/20)",
     "[Uw][[:space:]]+__aeabi_"),
    ("qcc -V licence-flake retry x3 probe-only (Phase 19)",
     "while test $$attempt -le 3"),
    ("runtime soname dir absolutised before ln (Phase 19)",
     'runtime="$$(pwd)/$$runtime"'),
)

# CMake mirror gates (Phase 16 R-M1/R-L3): MDECK_QNX refuses
# like `make qnx`, MDECK_QNX_STUB is the banner-labelled stub,
# both behind the same qcc/pair gates.  Needles are checked
# against comment-stripped CMakeLists.txt.
CMAKE_GATES = (
    ("MDECK_QNX_STUB stub option", "option(MDECK_QNX_STUB"),
    ("qcc not-found refusal", "REFUSED: qcc not found"),
    ("unlicensed qcc refusal",
     "REFUSED: qcc present but unlicensed"),
    ("bounded qcc 4.4.2 token parse (R-L1)",
     r"(^|[^0-9.])4\\.4\\.2($|[^0-9.]|\\.[^0-9]|\\.$)"),
    ("bounded-token refusal text",
     "does not report 4.4.2 as a"),
    ("framework-pair missing refusal",
     "REFUSED: missing private framework"),
    ("framework-pair sha256 check", "file(SHA256"),
    ("pinned pair hash libAppFramework",
     "085b7f2a9f96734be51621a70a04c24d01525eb"
     "5e9852f45c845a7d2f4ae4c67"),
    ("pinned pair hash libCoreFramework",
     "56705e56c349d9ae57a7782bd39b795cfc01391"
     "ba8ff155046f32fbe8ffad2cb"),
    ("qnx payload refusal text (M6 mirror)",
     "REFUSED: no real QNX payload build exists yet"),
    ("qnx-stub banner (M6 mirror)",
     "QNX STUB link-shape only"),
    ("qcc C variant 4.4.2 gcc_ntoarmv7le",
     "-V4.4.2,gcc_ntoarmv7le"),
    ("post-link nm gate script", "cmake/nm_gate.cmake"),
    ("nm-absent refusal, not silent (Phase 18 D18-04)",
     "REFUSED: nm not found"),
    ("NBTEVO_FRAMEWORKS_DIR env fallback (Phase 17)",
     "ENV{NBTEVO_FRAMEWORKS_DIR}"),
    ("QNX_HOST/usr/bin qcc hint (Phase 17)",
     "${_mdeck_qnx_host}/usr/bin"),
    ("no porter-dir rpath in stub (Phase 17)",
     "SKIP_BUILD_RPATH TRUE"),
    ("MSTROBE_GATES=1 compile definition (Phase 17)",
     "add_compile_definitions(MSTROBE_GATES=1)"),
    # Phase 19 CMake divergences closed: libgcc, soname
    # symlinks, QNX env defaults/launcher, licence retry.
    ("PIC libgcc.a default path (OwlDrive-only, Phase 19)",
     "arm-unknown-nto-qnx6.5.0eabi/4.4.2/pic/libgcc.a"),
    ("runtime soname symlink module (Phase 19)",
     "cmake/runtime_links.cmake"),
    ("QNX_TARGET env default (Phase 19)", "ENV{QNX_TARGET}"),
    ("qcc -V licence-flake retry x3 probe-only (Phase 19)",
     "foreach(_attempt 1 2 3)"),
    ("QNX env compiler launcher (Phase 19)",
     "CMAKE_C_COMPILER_LAUNCHER"),
)


def audit_native(framework_root=None):
    """Mechanical readiness audit of framework/native/.

    Returns counts and a checklist. Checklist status is one of
    'pass' (mechanically verified here), 'gap' (host-fixable, not
    done), or 'blocked' (needs SDP / framework pair / car / the maintainer --
    effort on this box cannot close it). Missing files report as
    gaps, never as exceptions, so the audit is safe on a partial
    tree (e.g. a host bundle without repos/).
    """
    root = Path(framework_root) if framework_root else FRAMEWORK_ROOT
    native = root / "native"
    workers_unit = _audit_unit(
        native, "include/mdeck_workers.h", "src/mdeck_workers.c",
        "tests/test_workers.c", "tests/vectors_workers.txt")
    logic_unit = _audit_unit(
        native, "include/mdeck_logic.h", "src/mdeck_logic.c",
        "tests/test_native.c", "tests/vectors.txt")
    makefile = _strip_hash_comments(_read(native / "Makefile"))
    gates = [{"gate": name, "present": needle in makefile}
             for name, needle in MAKEFILE_GATES]
    cmakelists = _strip_hash_comments(
        _read(native / "CMakeLists.txt"))
    cmake_gates = [{"gate": name, "present": needle in cmakelists}
                   for name, needle in CMAKE_GATES]
    qcc = shutil.which("qcc")
    go = shutil.which("go")
    pair = [native / "frameworks" / "libAppFramework.A.so",
            native / "frameworks" / "libCoreFramework.A.so"]
    pair_present = all(p.is_file() for p in pair)

    def unit_status(unit, edge_only=()):
        unexplained = [f for f in unit["declared_not_exercised"]
                       if f not in edge_only]
        ok = (not unit["declared_not_defined"] and not unexplained
              and not unit["kinds_without_vectors"]
              and not unit["vector_kinds_without_harness"]
              and unit["declared_count"] > 0)
        return "pass" if ok else "gap"

    checklist = [
        {"item": "workers header: every declared mw_* defined in C",
         "status": "pass" if not workers_unit["declared_not_defined"]
         else "gap",
         "evidence": f"{workers_unit['defined_count']}/"
                     f"{workers_unit['declared_count']} defined"},
        {"item": "workers parity: every declared mw_* exercised by "
                 "the shared-vector harness",
         "status": unit_status(workers_unit),
         "evidence": f"{workers_unit['harness_exercised_count']}/"
                     f"{workers_unit['declared_count']} exercised, "
                     f"{workers_unit['vector_total']} vectors "
                     f"({workers_unit['vector_unique']} unique), "
                     f"{len(workers_unit['vector_kinds'])} kinds; "
                     f"unexercised="
                     f"{workers_unit['declared_not_exercised']}"},
        {"item": "logic parity: every declared mdeck_* exercised or "
                 "classified edge-only",
         "status": unit_status(logic_unit, LOGIC_EDGE_ONLY),
         "evidence": f"{logic_unit['harness_exercised_count']}/"
                     f"{logic_unit['declared_count']} exercised, "
                     f"{logic_unit['vector_total']} vectors "
                     f"({logic_unit['vector_unique']} unique), "
                     f"edge-only={list(LOGIC_EDGE_ONLY)}"},
        {"item": "Makefile/CMake QNX flag/refusal/nm gates "
                 "present",
         "status": "pass" if all(
             g["present"] for g in gates + cmake_gates)
         else "gap",
         "evidence": f"{sum(g['present'] for g in gates)}/"
                     f"{len(gates)} Makefile + "
                     f"{sum(g['present'] for g in cmake_gates)}/"
                     f"{len(cmake_gates)} CMake gates; missing="
                     f"{[g['gate'] for g in gates + cmake_gates if not g['present']]}"},
        {"item": "licensed QNX SDP 6.5 qcc on this box",
         "status": "blocked" if not qcc else "gap",
         "evidence": "qcc not found (correct refusal state; SDP "
                     "route evidence in sdp_routes())" if not qcc
         else f"qcc at {qcc}: licence/version still unverified, "
              f"run qcc -V and the Makefile qnx-check gate"},
        {"item": "porter-supplied HU framework pair (link input, "
                 "never bundled)",
         "status": "blocked" if not pair_present else "gap",
         "evidence": "native/frameworks pair absent (never "
                     "committed/bundled by design)"
         if not pair_present else
         "pair present: hash must match the pinned W20204I pair "
         "before any link (installer gate, other team)"},
        {"item": "Go toolchain for desktop-installer port",
         "status": "blocked" if not go else "gap",
         "evidence": "go not found on this box" if not go
         else f"go at {go}: version vs upstream go.mod unverified"},
        {"item": "RHMI C++ plugin (real, not plugin_stub.c)",
         "status": "blocked",
         "evidence": f"native/src C++ sources="
                     f"{len(list((native / 'src').glob('*.cpp')))}"
                     f", plugin_stub.c present="
                     f"{(native / 'src' / 'plugin_stub.c').is_file()}"
                     f"; real plugin needs SDP + framework pair + "
                     f"DescFile schema from upstream XML"},
        {"item": "parked-car proof (load, gateway, touch, captures)",
         "status": "blocked",
         "evidence": "car-proven 0/11, MDeck-native QNX 0/15; "
                     "needs the maintainer-approved parked session"},
    ]
    return {
        "audit_method": "textual (C comments/string literals "
                        "and Makefile/CMake comments stripped; "
                        "not a compiler proof)",
        "framework_root": str(root),
        "workers": workers_unit,
        "logic": logic_unit,
        "makefile_gates": gates,
        "cmake_gates": cmake_gates,
        "qcc_present": bool(qcc),
        "go_present": bool(go),
        "framework_pair_present": pair_present,
        "checklist": checklist,
        "checklist_counts": {
            s: sum(1 for c in checklist if c["status"] == s)
            for s in ("pass", "gap", "blocked")},
    }


# ----------------------------------------------------------------------
# 2. SDP acquisition route evidence (repos only)
# ----------------------------------------------------------------------

# (citation id, project-relative path, exact needle). Needles are
# copied from the pinned clones; verify_sdp_evidence re-finds each
# one and reports its line, so a clone update that removes the
# evidence fails loudly instead of leaving a stale claim.
SDP_CITATIONS = (
    ("cal-licensed-sdp", "repos/Custom-ID6-Apps/source/docs/BUILD.md",
     "licensed QNX SDP 6.5 toolchain targeting ARM GCC 4.4.2"),
    ("cal-qcc-refusal",
     "repos/Custom-ID6-Apps/source/tools/build_native.py",
     "QNX qcc not found; set QNX_HOST to the licensed SDP 6.5"),
    ("cal-licence-flake",
     "repos/Custom-ID6-Apps/source/native/mtools/build_mtools.sh",
     "the QNX licence check sometimes fails once"),
    ("cal-pair-no-redistribute",
     "repos/Custom-ID6-Apps/source/docs/BUILD.md",
     "Do not redistribute them"),
    ("idd-obtain", "repos/iDriveDeck/source/docs/BUILD.md",
     "through QNX or another source authorized to provide"),
    ("idd-myqnx", "repos/iDriveDeck/source/docs/BUILD.md",
     "Check your existing entitlement through myQNX"),
    ("idd-legacy-confirm", "repos/iDriveDeck/source/docs/BUILD.md",
     "Availability and permission for this legacy toolchain must "
     "be confirmed"),
    ("idd-eval-not-65", "repos/iDriveDeck/source/docs/BUILD.md",
     "does not establish entitlement to"),
    ("idd-keep-private", "repos/iDriveDeck/source/docs/BUILD.md",
     "Keep SDK files, license material, and private BMW link inputs "
     "outside public"),
    ("idd-pair-from-hu", "repos/iDriveDeck/source/docs/BUILD.md",
     "cat /opt/hmi/ID5/lib/libAppFramework.A.so"),
    ("idd-legitimately-licensed", "repos/iDriveDeck/AgentReadMe.md",
     "legitimately licensed QNX SDP 6.5"),
    ("owl-real-qcc", "repos/dds-owldrive-mg1/tools/build.sh",
     "REAL QNX SDP 6.5 toolchain (qcc)"),
    ("owl-no-shim", "repos/dds-owldrive-mg1/tools/build.sh",
     "not a clang approximation"),
    ("owl-licence-exit", "repos/dds-owldrive-mg1/tools/build.sh",
     "qcc not found/licensed"),
    ("owl-drvfs-trap", "repos/dds-owldrive-mg1/tools/build.sh",
     "CANNOT read files on the drvfs"),
)

SDP_ROUTES = (
    {"route": "A. Licensed SDP 6.5 via QNX / authorized source",
     "status": "documented, unconfirmed for the maintainer",
     "cost": "UNVERIFIED (no price in any clone)",
     "next": "the maintainer decision, then myQNX entitlement check and a "
             "written QNX licensing answer on SDP 6.5 + ARM GCC "
             "4.4.2 supply, terms, host support and price before "
             "any purchase",
     "forbidden": "buying/assuming SDP 8.0 evaluation compatibility",
     "citations": ("idd-obtain", "idd-myqnx", "idd-legacy-confirm",
                   "idd-eval-not-65", "cal-licensed-sdp")},
    {"route": "B. Existing entitlement (myQNX / Download Center)",
     "status": "documented first check, free",
     "cost": "$0 to check; entitlement itself UNVERIFIED",
     "next": "the maintainer checks myQNX / Download Center legacy listing; "
             "workplace licences stay out of this personal build; "
             "second-hand transferability is UNVERIFIED and "
             "undocumented in the clones",
     "forbidden": "mixing employer/work assets into the personal build",
     "citations": ("idd-myqnx", "idd-legacy-confirm")},
    {"route": "C. No SDP: host-side only (current state)",
     "status": "active holding state",
     "cost": "$0",
     "next": "keep every host feature built + parity-tested so an "
             "SDP host, if it arrives, still needs the missing "
             "native pieces built (HSFZ/lease, RHMI plugin, "
             "DescFiles, worker mains, witness acquisition, "
             "history/CBS C ports, accent file worker, "
             "UI/launcher, signing/update, staging) plus "
             "compile + parked proof -- not compile-only; "
             "installable route needs no SDP",
     "forbidden": "claiming any native .so exists (0/15)",
     "citations": ("cal-qcc-refusal", "owl-licence-exit")},
    {"route": "D. Prebuilt upstream binaries as-is (not MDeck)",
     "status": "not an MDeck route",
     "cost": "$0, but renumbering/F90 gaps remain",
     "next": "only as the maintainer's separate decision to install an "
             "upstream suite unchanged, parked gate still applies",
     "forbidden": "renaming/repackaging prebuilts as MDeck; "
                  "redistributing iDriveDeck packages or the "
                  "framework pair",
     "citations": ("cal-pair-no-redistribute", "idd-keep-private",
                   "idd-pair-from-hu")},
    {"route": "E. Cross-compile approximation (clang/gcc ARM shims)",
     "status": "closed: upstream-discouraged, UNVERIFIED",
     "cost": "$0 and not worth it (closed shim route)",
     "next": "none; listed so it is consciously closed, not "
             "rediscovered",
     "forbidden": "header shims / soname stubs / soft-FP workarounds "
                  "on a head unit that must not boot-loop",
     "citations": ("owl-real-qcc", "owl-no-shim", "owl-drvfs-trap")},
    {"route": "F. Someone else builds it (author/community/contractor)",
     "status": "not pursued (no contacting authors)",
     "cost": "UNVERIFIED",
     "next": "only with the maintainer's explicit go-ahead, licence hygiene, "
             "and the builder's own SDP/framework inputs",
     "forbidden": "contacting authors without the maintainer's go-ahead; "
                  "AirPlay GPL or NBT-AAD entanglement",
     "citations": ("idd-legitimately-licensed", "cal-licence-flake")},
)


def sdp_routes():
    """Route table (copies; mutating them changes nothing)."""
    return [dict(r, citations=list(r["citations"]))
            for r in SDP_ROUTES]


def verify_sdp_evidence(project_root=None):
    """Re-check every SDP citation against the clones on disk.

    Returns one row per citation with found/missing and the 1-based
    line of the first match. A missing repos/ tree reports every
    citation missing (evidence absent), never an exception and
    never a silent pass.
    """
    root = Path(project_root) if project_root else PROJECT_ROOT
    rows = []
    for cid, rel, needle in SDP_CITATIONS:
        text = _read(root / rel)
        line = None
        for n, raw in enumerate(text.splitlines(), 1):
            if needle in raw:
                line = n
                break
        rows.append({"id": cid, "path": rel, "needle": needle,
                     "found": line is not None, "line": line})
    return {
        "project_root": str(root),
        "citations": rows,
        "found": sum(1 for r in rows if r["found"]),
        "total": len(rows),
        "missing": [r["id"] for r in rows if not r["found"]],
        "routes": sdp_routes(),
    }


# ----------------------------------------------------------------------
# 2b. Phase 13 native blocked-items evidence (repos only)
# ----------------------------------------------------------------------
# docs/phase13-native-blockers.md is the narrative; every load-
# bearing upstream claim in it is tied to one of these needles
# (in addition to SDP_CITATIONS above) so a clone update that
# removes the evidence fails a test instead of leaving a stale
# blocker claim. No web, no author contact, no purchases.
BLOCKER_CITATIONS = (
    ("cal-mstrobe-gates-off",
     "repos/Custom-ID6-Apps/source/docs/MSTROBE_PATTERNS.md",
     "MStrobe has no Park or speed check"),
    ("cal-mstrobe-step-250",
     "repos/Custom-ID6-Apps/source/docs/MSTROBE_PATTERNS.md",
     "Steps much shorter than about 250 ms are untested"),
    ("cal-gates-define",
     "repos/Custom-ID6-Apps/source/native/src/mstrobe_worker.c",
     "#define MSTROBE_GATES 0"),
    ("cal-host-not-qnx-timing",
     "repos/Custom-ID6-Apps/source/docs/BUILD.md",
     "Host wall-clock results do not establish QNX "
     "head-unit timing"),
    ("cal-host-no-plugin",
     "repos/Custom-ID6-Apps/source/docs/BUILD.md",
     "They do not exercise BMW PluginApp"),
    ("cal-airplay-gpl",
     "repos/Custom-ID6-Apps/source/docs/BUILD.md",
     "separate GPL-3 program"),
    ("cal-go", "repos/Custom-ID6-Apps/source/go.mod",
     "go 1.27.3"),
    ("idd-w20204-alias",
     "repos/iDriveDeck/source/docs/COMPATIBILITY.md",
     "Both frameworks match V20153I"),
    ("idd-w20204-f90",
     "repos/iDriveDeck/source/docs/COMPATIBILITY.md",
     "reported BoostDeck, ShiftDeck and Engine Fault Codes "
     "working on an F90"),
    ("idd-early-beta-pair",
     "repos/iDriveDeck/source/docs/COMPATIBILITY.md",
     "Other pairs are offered as early beta"),
    ("idd-signed-updates-future",
     "repos/iDriveDeck/CHANGELOG.md",
     "future signed USB updates"),
    ("idd-two-hash-qualify",
     "repos/iDriveDeck/CHANGELOG.md",
     "qualifies firmware variants by two matching framework "
     "hashes"),
    ("idd-split-node",
     "repos/iDriveDeck/source/docs/PORTING.md", "hu-jacinto"),
    ("idd-pillow",
     "repos/iDriveDeck/source/docs/BUILD.md",
     "Generate the RHMI resources with Python and Pillow"),
    ("idd-static-not-runtime",
     "repos/iDriveDeck/source/docs/BUILD.md",
     "Static similarity alone does not establish runtime "
     "compatibility"),
    ("idd-go",
     "repos/iDriveDeck/source/tools/desktop-installer/go.mod",
     "go 1.27.3"),
    ("owl-v234-untested",
     "repos/dds-owldrive-mg1/CHANGELOG.md",
     "v2.34 — 2026-12-13 · not yet tested on the car"),
    ("owl-untested-meaning",
     "repos/dds-owldrive-mg1/CHANGELOG.md",
     "passed the host tests only"),
    ("owl-early-beta-unproven",
     "repos/dds-owldrive-mg1/installer/car_install.py",
     "They are expected to load, but that is unproven"),
    ("owl-libscreen-input",
     "repos/dds-owldrive-mg1/tools/build.sh",
     "libscreen.so.1 comes from the head-unit system dump"),
    ("owl-pic-libgcc",
     "repos/dds-owldrive-mg1/tools/build.sh",
     "PIC libgcc.a"),
    ("owl-diagbridge",
     "repos/dds-owldrive-mg1/tools/build.sh",
     "standalone QNX executable shipped beside every plugin"),
)

# Blocked native items at Phase 13: (item, class, unblocks).
# class: sdp | framework-pair | toolchain | build-work |
# car-capture | moe-decision. Nothing here is host-fixable on
# this box; audit_native() measures the pass/blocked split.
BLOCKED_ITEMS = (
    ("licensed QNX SDP 6.5 qcc 4.4.2", "sdp",
     "the maintainer decision + QNX licensing answer (routes A/B); "
     "cost UNVERIFIED in clones"),
    ("HU framework pair libApp/CoreFramework.A.so (link "
     "input, never bundled)", "framework-pair",
     "porter copy from the maintainer's HU, parked/read-only, hash "
     "must match the pinned W20204I pair"),
    ("runtime sonames libm/libsocket/libstdc++ + PIC "
     "libgcc (link inputs)", "framework-pair",
     "porter-supplied from authorized unit/SDP"),
    ("libscreen.so.1 (only if full-screen renderer built)",
     "framework-pair", "HU-dump link input, car provides "
     "runtime copy; never redistributed"),
    ("Go 1.27.3 desktop-installer toolchain", "toolchain",
     "install Go on the build PC (absent here)"),
    ("Python+Pillow RHMI resource generation", "toolchain",
     "porter host setup; image bytes can differ by host"),
    ("RHMI C++ plugin + DescFiles (real, not stub)",
     "build-work", "SDP + framework pair + DescFile schema "
     "from upstream XML"),
    ("HSFZ transport + diagnostic-lease client + worker "
     "mains", "build-work", "SDP build of the missing "
     "native pieces (not compile-only)"),
    ("witness acquisition (DA2E Park + engine state)",
     "car-capture", "parked capture on the maintainer's car; decode "
     "fails closed uncalibrated"),
    ("history/CBS sequence C ports + accent file worker",
     "build-work", "SDP build; host logic is the contract"),
    ("MStrobe Park/speed gates compiled in "
     "(MSTROBE_GATES=1) + FLM01 routine in payload",
     "build-work", "SDP rebuild; shipped payload gates OFF, "
     "FLM01 map itself car-proven 2026-12-14"),
    ("twin-DME bank-balance + 36-registry presentation in "
     "payload", "build-work", "native Codes/gauges; config "
     "routes already close the asked set"),
    ("273 Updates verify-only Ed25519 + signing ceremony",
     "moe-decision", "the maintainer's key ceremony (Phase 13 dry-run "
     "ready) + SDP build; bundles UNSIGNED until then"),
    ("HealthOwlFS load on W20204I (early beta)",
     "car-capture", "staged 264-alone first-open, parked"),
    ("gateway reachability / foreign inventory / touch / "
     "DID captures", "car-capture",
     "the maintainer-approved parked session (PASS-SCAN first)"),
    ("tune vendor / AirPlay GPL in-out / extras / hero",
     "moe-decision", "the maintainer decisions; bytes never invented, "
     "AirPlay GPL separate/personal-only"),
)


def verify_blocker_evidence(project_root=None):
    """Re-check BLOCKER_CITATIONS against the clones on disk.
    Same contract as verify_sdp_evidence: missing tree reports
    every citation missing, never a silent pass."""
    root = Path(project_root) if project_root else PROJECT_ROOT
    rows = []
    for cid, rel, needle in BLOCKER_CITATIONS:
        text = _read(root / rel)
        line = None
        for n, raw in enumerate(text.splitlines(), 1):
            if needle in raw:
                line = n
                break
        rows.append({"id": cid, "path": rel, "needle": needle,
                     "found": line is not None, "line": line})
    counts = {}
    for _item, cls, _unblocks in BLOCKED_ITEMS:
        counts[cls] = counts.get(cls, 0) + 1
    return {
        "project_root": str(root),
        "citations": rows,
        "found": sum(1 for r in rows if r["found"]),
        "total": len(rows),
        "missing": [r["id"] for r in rows if not r["found"]],
        "blocked_items": [
            {"item": i, "class": c, "unblocks": u}
            for i, c, u in BLOCKED_ITEMS],
        "blocked_counts": counts,
        "blocked_total": len(BLOCKED_ITEMS),
    }


# ----------------------------------------------------------------------
# 3. Twin-bank / 36-registry payload gap matrix (config routes)
# ----------------------------------------------------------------------

def payload_gap_matrix():
    """Computed gap matrix: route_class per gap.

    closed-by-config = shipped payload + config already does it;
    bounded-in-payload = upstream behaviour exists with a stated
    bound; label-only = presentation must not overclaim;
    sdp-only = needs the native build; car-capture = needs the maintainer's
    car evidence; moe-decision = parked on the maintainer, not on code.
    """
    pres = payload_config.exact36_presentation()
    twin = {r["channel"]: r for r in payload_config.twin_bank_routes()}
    strobe = payload_config.strobe_gate_limits()
    rows = [
        {"gap": "36-ECU asked set (both DMEs, KAFAS 0x5D)",
         "route_class": "closed-by-config",
         "evidence": f"units.prefs exact seed: tiles="
                     f"{pres['tile_count']}/cap {pres['tile_cap']}, "
                     f"registry={len(registry.ECUS)} ECUs, "
                     f"KAFAS 0x5D in registry, 0x50 absent"},
        {"gap": "primary scan set",
         "route_class": "bounded-in-payload",
         "evidence": f"upstream primary asks "
                     f"{len(pres['primary_asked'])} of the seed "
                     f"(compiled-in 12, 0x07 excluded); MDeck "
                     f"quick-17 differs by "
                     f"{len(pres['quick17_not_in_primary'])} ECUs "
                     f"full-only + primary-not-quick "
                     f"{[hex(a) for a in pres['primary_not_in_quick17']]}"},
        {"gap": "tile names/order, registry/SGBD labels",
         "route_class": "sdp-only",
         "evidence": "HU_SHORT/HU_LONG compiled in (0x13='DME 2', "
                     "0x08='LCW'); no config renames a tile"},
        {"gap": "group/single/faulty-only selective modes, scan-age UI",
         "route_class": "sdp-only",
         "evidence": "host scan_plan modes exist + parity vectors; "
                     "shipped payload has primary/full only"},
        {"gap": "fault description texts per ECU",
         "route_class": "bounded-in-payload",
         "evidence": "dtc_<AA>.txt from the maintainer's own ISTA export only "
                     "(validate/build helpers); none shipped, BMW "
                     "texts never bundled"},
        {"gap": "VIN/readiness info page",
         "route_class": "sdp-only",
         "evidence": "no config hide switch upstream; awareness "
                     "only until native Codes"},
        {"gap": "twin-bank boost headline/delta/alert",
         "route_class": "sdp-only",
         "evidence": f"claim={twin['bank-balance-headline']['claim']}: "
                     f"{twin['bank-balance-headline']['caveat']}; "
                     f"boost claim={twin['boost']['claim']} "
                     f"addresses={[hex(a) for a in twin['boost']['addresses']]}"},
        {"gap": "knock per-bank", "route_class": "bounded-in-payload",
         "evidence": f"claim={twin['knock']['claim']} via "
                     f"{twin['knock']['source']}; "
                     f"{twin['knock']['caveat']}"},
        {"gap": "misfire / fuel-trim bank labels",
         "route_class": "label-only",
         "evidence": f"misfire claim={twin['misfire']['claim']}, "
                     f"fuel-trim claim={twin['fuel-trim']['claim']}; "
                     f"single-bank labels must not overclaim"},
        {"gap": "exhaust flap both banks",
         "route_class": "bounded-in-payload",
         "evidence": f"claim={twin['exhaust-flap']['claim']}; "
                     f"{twin['exhaust-flap']['caveat']}; variant "
                     f"still resolved by force/NRC probe"},
        {"gap": "CBS oil twin (0x13 mirroring)",
         "route_class": "car-capture",
         "evidence": f"claim={twin['cbs-oil']['claim']}; "
                     f"{twin['cbs-oil']['caveat']}"},
        {"gap": "DA2E Park encoding + engine-state witness",
         "route_class": "car-capture",
         "evidence": "capture plan/validator host-ready; encoding "
                     "unresolved, decode fails closed uncalibrated"},
        {"gap": "MStrobe Park/speed gates compiled in",
         "route_class": "sdp-only",
         "evidence": "shipped gates OFF; alternatives that can "
                     "block actuation: "
                     + ", ".join(r["route"] for r in strobe
                                 if r["can_block_actuation"] is True)
                     + " only"},
        {"gap": "HealthOwlFS load on W20204I",
         "route_class": "car-capture",
         "evidence": "early-beta framework pair; staged 264-alone "
                     "first-open is the proof, load unproven"},
        {"gap": "273 Updates + signing ceremony",
         "route_class": "sdp-only",
         "evidence": "host Ed25519 verify exists; no release key, "
                     "bundles UNSIGNED, 273 absent 0/1"},
        {"gap": "tune vendor / AirPlay in-out / extras / hero",
         "route_class": "moe-decision",
         "evidence": "unchanged the maintainer decisions; tune bytes never "
                     "invented, AirPlay GPL separate/personal-only"},
    ]
    counts = {}
    for r in rows:
        counts[r["route_class"]] = counts.get(r["route_class"], 0) + 1
    return {"rows": rows, "counts": counts, "total": len(rows)}


# ----------------------------------------------------------------------
# 4. Performance / startup measurements (host only)
# ----------------------------------------------------------------------

def _bench(name, fn, ops):
    """Median/min microseconds per op over 7 batches, with checksum.

    fn() returns an int checksum contribution per call; the total is
    reported so tests can pin correctness, not just speed.
    """
    per_op = []
    checksum = 0
    for _ in range(7):
        t0 = time.perf_counter()
        for _ in range(ops):
            checksum += fn()
        per_op.append((time.perf_counter() - t0) / ops * 1e6)
    return {"name": name, "ops_per_batch": ops, "batches": 7,
            "median_us_per_op": round(statistics.median(per_op), 3),
            "min_us_per_op": round(min(per_op), 3),
            "checksum": checksum}


def _clear_cycle():
    flow = workers.ClearFlow()
    st, state, acts, _ = flow.start(
        0x12, 1, 1, 0, 0, 1, snapshot_count=1,
        confirm_named_count=1, ignition_on=1, engine_on=0)
    total = st + state + len(acts)
    for code in (0, 0, 0):  # erase ok -> info ok -> zero-DTC re-read
        st, state, acts, _ = flow.reply(code)
        total += st + state + len(acts)
    return total + (100 if flow.verified else 0)


def measure_logic(scale=1):
    """Host scan/logic timings. scale multiplies ops per batch.

    Checksums are exact functions of scale, so a caller can verify
    the measured work was the intended work. Timings are this-box
    host numbers only -- not QNX, not car, not a gate.
    """
    if type(scale) is not int or scale < 1:
        raise ValueError("scale must be a positive int")
    seed = payload_config.units_prefs_seed("exact")
    rows = [
        _bench("workers.scan_plan full-36",
               lambda: sum(workers.scan_plan(0)[1]), 2000 * scale),
        _bench("workers.scan_plan quick-17",
               lambda: sum(workers.scan_plan(1)[1]), 2000 * scale),
        _bench("registry.select full-36",
               lambda: sum(e.address
                           for e in registry.select("full")),
               2000 * scale),
        _bench("payload_config exact36_presentation",
               lambda: payload_config.exact36_presentation()
               ["tile_count"], 200 * scale),
        _bench("units.prefs seed parse",
               lambda: sum(1 for v in
                           payload_config.parse_units_prefs(seed)[0]
                           if v == 1), 2000 * scale),
        _bench("workers.twin_boost",
               lambda: workers.twin_boost(200000, 195000, 0, 0)[2],
               5000 * scale),
        _bench("workers gate+da2e fail-closed",
               lambda: (10 if workers.gate_ok(1, 0, 0) else 0)
               + workers.da2e_park(0, 6, 0, 0, 6, -1, 0) + 1,
               5000 * scale),
        _bench("workers ClearFlow verified cycle", _clear_cycle,
               1000 * scale),
        _bench("workers strobe_stop_all hand-back",
               lambda: len(workers.strobe_stop_all()[1]),
               2000 * scale),
    ]
    return {"rows": rows, "scale": scale,
            "note": "host timings only; QNX/car timing unproven"}


def measure_startup(repeats=5, framework_root=None):
    """Cold-ish interpreter startup + logic import, median ms.

    Each repeat is a fresh ``sys.executable -c`` importing the
    Team 1 logic modules from the framework tree. This bounds the
    host tooling startup a porter script pays; the HU worker
    startup is a parked-car measurement, not this.
    """
    if type(repeats) is not int or not 1 <= repeats <= 25:
        raise ValueError("repeats must be an int in 1..25")
    root = Path(framework_root) if framework_root else FRAMEWORK_ROOT
    code = ("import sys; sys.path.insert(0, %r); "
            "from mdeck import workers, registry, payload_config, "
            "capture, native_readiness; "
            "print(len(registry.ECUS))" % str(root))
    samples, outputs = [], []
    for _ in range(repeats):
        t0 = time.perf_counter()
        proc = subprocess.run([sys.executable, "-c", code],
                              capture_output=True, text=True,
                              timeout=30)
        samples.append((time.perf_counter() - t0) * 1000)
        outputs.append(proc.stdout.strip())
        if proc.returncode != 0:
            raise RuntimeError(
                f"startup probe failed: {proc.stderr.strip()}")
    return {"repeats": repeats,
            "median_ms": round(statistics.median(samples), 3),
            "min_ms": round(min(samples), 3),
            "max_ms": round(max(samples), 3),
            "outputs": outputs,
            "note": "host interpreter+import only; HU startup "
                    "unproven"}
