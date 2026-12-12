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
patch(c, "SIDEINSTALLER, SIDESTORE, LIVECONTAINER, MADEIRA, ALTSTORE, CUSTOM = (",
      "ZENITH, SIDEINSTALLER, SIDESTORE, LIVECONTAINER, MADEIRA, ALTSTORE, CUSTOM = (\n    \"zenith\", \"sideinstaller\",")
patch(c, "ALL = (SIDEINSTALLER, SIDESTORE, LIVECONTAINER, MADEIRA, ALTSTORE, CUSTOM)",
      "ALL = (ZENITH, SIDEINSTALLER, SIDESTORE, LIVECONTAINER, MADEIRA, ALTSTORE, CUSTOM)")
patch(c, "NAMES = {SIDEINSTALLER:", 'NAMES = {ZENITH: "Zenith Signer", SIDEINSTALLER:')
patch(c, "REPOS = {SIDEINSTALLER:", 'REPOS = {ZENITH: "%s", SIDEINSTALLER:' % ZENITH_REPO)
patch(c, "ASSETS = {SIDEINSTALLER:",
      'ASSETS = {ZENITH: "ZenithSigner-unsigned.ipa", SIDEINSTALLER:')
patch(c, "BUNDLE_IDS = {SIDEINSTALLER:", 'BUNDLE_IDS = {ZENITH: "com.redmod", SIDEINSTALLER:')
patch(c, "URL_SCHEMES = {SIDEINSTALLER:", "URL_SCHEMES = {ZENITH: None, SIDEINSTALLER:")
patch(c, "STEMS = {SIDEINSTALLER:", 'STEMS = {ZENITH: "ZenithSigner", SIDEINSTALLER:')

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
