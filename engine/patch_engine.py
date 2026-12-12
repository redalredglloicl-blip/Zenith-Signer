#!/usr/bin/env python3
"""Adapt the pinned siboot/BariStore a-Shell engine (MIT, see
THIRD_PARTY_NOTICES.md in the engine zip) into the Zenith Signer local
installer: Zenith is the default app, updates come from this repository,
and the pairing record is handed to the Zenith app after install.

Usage: patch_engine.py <path-to-cloned-ashell-dir>
Every required anchor must match exactly once or the build fails, so an
upstream change can never silently produce a wrong installer.
"""
import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1])
ZENITH_REPO = "redalredglloicl-blip/Zenith-Signer"


def patch(rel, old, new, count=1, required=True):
    path = ROOT / rel
    text = path.read_text(encoding="utf-8")
    found = text.count(old)
    if found != count:
        if required:
            raise SystemExit("anchor %r in %s: found %d, want %d" % (old[:80], rel, found, count))
        print("skip (optional) %s: %r x%d" % (rel, old[:60], found))
        return
    path.write_text(text.replace(old, new), encoding="utf-8")
    print("patched %s: %r" % (rel, old[:60]))


def replace_all(rel, old, new):
    path = ROOT / rel
    text = path.read_text(encoding="utf-8")
    if old in text:
        path.write_text(text.replace(old, new), encoding="utf-8")
        print("replaced all %r in %s" % (old[:60], rel))


# --- identity / self-update source -------------------------------------
patch("siboot/__init__.py", 'REPOSITORY = "FrizzleM/siboot"',
      'REPOSITORY = "%s"' % ZENITH_REPO)
patch("siboot/__init__.py", 'VERSION = "2.3.0"', 'VERSION = "2.3.0-zenith.1"',
      required=False)
for rel in ("build.py", "install.sh"):
    replace_all(rel, "FrizzleM/siboot", ZENITH_REPO)

# --- catalog: Zenith Signer as a first-class, default app --------------
c = "siboot/catalog.py"
patch(c, 'SIDEINSTALLER = "sideinstaller"',
      'ZENITH = "zenith"\nSIDEINSTALLER = "sideinstaller"')
patch(c, "ALL = (SIDEINSTALLER,", "ALL = (ZENITH, SIDEINSTALLER,")
patch(c, "NAMES = {", 'NAMES = {\n    ZENITH: "Zenith Signer",')
patch(c, "REPOS = {", 'REPOS = {\n    ZENITH: "%s",' % ZENITH_REPO)
patch(c, "ASSETS = {", 'ASSETS = {\n    ZENITH: "ZenithSigner-unsigned.ipa",')
patch(c, "BUNDLE_IDS = {", 'BUNDLE_IDS = {\n    ZENITH: "com.redmod",')
patch(c, "URL_SCHEMES = {", "URL_SCHEMES = {\n    ZENITH: None,")
patch(c, "STEMS = {", 'STEMS = {\n    ZENITH: ("zenithsigner", "zenith"),')
patch(c, 'if "sideinstaller" in name:',
      'if "zenith" in name:\n        return ZENITH\n    if "sideinstaller" in name:')

# --- default selection --------------------------------------------------
for rel in ("siboot/app.py", "siboot/web.py"):
    replace_all(rel, '"app": catalog.SIDEINSTALLER', '"app": catalog.ZENITH')
    replace_all(rel, "build=catalog.SIDEINSTALLER", "build=catalog.ZENITH")

# --- pairing handoff into the Zenith app --------------------------------
# Same placement SideInstaller gets: Library/Application Support/
# rp_pairing_file.plist inside the installed app's container, written
# automatically after install. Zenith reads that path (PairingStore).
patch("siboot/handoff.py", "if build == catalog.SIDEINSTALLER:",
      "if build in (catalog.SIDEINSTALLER, catalog.ZENITH):")

# --- page branding (best effort; flow text stays upstream-tested) -------
replace_all("siboot/web.html", "<title>SideInstaller</title>",
            "<title>Zenith Signer</title>")

print("engine patched for Zenith Signer")
