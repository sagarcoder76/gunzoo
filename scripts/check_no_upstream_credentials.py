#!/usr/bin/env python3
"""Fail the build if a credential belonging to another project is baked in.

Gunzoo forks Metrolist, which shipped three identifiers of its own inside the
binary: a Sentry DSN, a Sentry Gradle org/project pair and a Discord
application id. A fork that keeps them sends its users' crash reports to someone
else's Sentry organisation and presents itself as someone else's Discord client.

Those values now resolve at build time and default to empty, which turns the
feature off. This check keeps them out: it looks for the known upstream values,
for any hardcoded Sentry DSN or Discord snowflake in the sources that use them,
and for the structural guarantees that make the defaults safe.

Run it locally with `python3 scripts/check_no_upstream_credentials.py`.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SKIP_DIRS = {".git", "_upstream", "build", ".gradle", "node_modules"}
SOURCE_SUFFIXES = {".kt", ".kts", ".java", ".xml", ".yml", ".yaml", ".swift", ".properties", ".pro"}

# Values that belonged to the upstream project. None of them may appear again,
# including in a comment or a test fixture.
UPSTREAM_VALUES = {
    "fe4474514a54a507252b26c60e229016": "upstream Sentry DSN public key",
    "o4511744603193344": "upstream Sentry organisation id",
    "4511744608436304": "upstream Sentry project id",
    "1447278780795064401": "upstream Discord application id",
}

# The upstream Sentry slugs are not listed above: `metrolistgroup` and
# `metrolist-kmp` also occur in the JitPack coordinate and the Weblate project
# this fork legitimately still points at. Their absence is asserted
# structurally instead, by requiring the Gradle block to read from properties.

# Google's public Web Anti-Abuse (BotGuard) API key. youtube.com embeds this same
# value in every page it serves and the canonical bgutils-js library hardcodes it
# to call GenerateIT. It authorises no private account, cannot be rotated by us,
# and PO-token minting -- therefore all playback -- fails without it. This is the
# opposite of the credentials above: it MUST stay hardcoded, and a secret scanner
# that flags it is a false positive. The check below keeps a well-meaning
# "externalise it" change from silently shipping a build that cannot play audio.
PUBLIC_YOUTUBE_WAA_KEY = "AIzaSyDyT5W0Jh49F30Pqqtyfdf7pDLFKLJoAnw"
PO_TOKEN_MINTERS = (
    "shared/src/androidMain/kotlin/com/gunzoo/shared/youtube/playback/BotGuardPoTokenMinter.kt",
    "shared/src/commonMain/kotlin/com/gunzoo/shared/youtube/playback/PageBoundPoTokenMinter.kt",
)

# A Sentry DSN is `https://<key>@<host>/<project>`; none may be hardcoded.
SENTRY_DSN = re.compile(r"https://[0-9a-f]{32}@[A-Za-z0-9.-]+/\d+")

# Discord application ids are 64-bit snowflakes, currently 17 to 20 digits.
DISCORD_SNOWFLAKE = re.compile(r"\b\d{17,20}L?\b")

DISCORD_SOURCES = (
    "shared/src/commonMain/kotlin/com/gunzoo/shared/discord",
)

# Files that must keep reading their credential from the generated BuildConfig.
REQUIRED_PATTERNS = {
    "shared/src/commonMain/kotlin/com/gunzoo/shared/utils/CrashReporting.kt": [
        "BuildConfig.SENTRY_DSN.isNotBlank()",
    ],
    "androidApp/src/release/kotlin/com/gunzoo/android/utils/SentryManager.kt": [
        "options.dsn = BuildConfig.SENTRY_DSN",
    ],
    "shared/src/commonMain/kotlin/com/gunzoo/shared/discord/DiscordRpcManager.kt": [
        "DISCORD_APP_ID = BuildConfig.DISCORD_APP_ID",
        "DISCORD_APP_ID.isNotBlank()",
    ],
    "shared/src/commonMain/kotlin/com/gunzoo/shared/discord/DiscordAuth.kt": [
        "BuildConfig.DISCORD_APP_ID.toLongOrNull()",
    ],
    "shared/build.gradle.kts": [
        'const val SENTRY_DSN = ',
        'const val DISCORD_APP_ID = ',
    ],
    # Symbol upload must name an organisation and project supplied by whoever is
    # building. A literal slug here would upload to that project's Sentry.
    "androidApp/build.gradle.kts": [
        "org.set(sentryOrg)",
        "projectName.set(sentryProject)",
    ],
}


def source_files() -> list[Path]:
    return sorted(
        path
        for path in ROOT.rglob("*")
        if path.is_file()
        and path.suffix in SOURCE_SUFFIXES
        and not (set(path.relative_to(ROOT).parts) & SKIP_DIRS)
        and path.name != Path(__file__).name
    )


def check_upstream_values(files: list[Path]) -> list[str]:
    problems = []
    for path in files:
        text = path.read_text(encoding="utf-8", errors="ignore")
        lowered = text.lower()
        for value, description in UPSTREAM_VALUES.items():
            if value in lowered:
                problems.append(f"{path.relative_to(ROOT)}: {description} ({value})")
    return problems


def check_hardcoded_dsn(files: list[Path]) -> list[str]:
    problems = []
    for path in files:
        for match in SENTRY_DSN.finditer(path.read_text(encoding="utf-8", errors="ignore")):
            problems.append(f"{path.relative_to(ROOT)}: hardcoded Sentry DSN ({match.group(0)[:40]}...)")
    return problems


def check_public_youtube_key_retained() -> list[str]:
    """The public BotGuard key must stay hardcoded where PO tokens are minted.

    This asserts the inverse of every other group here: a value that must NOT be
    removed. If a minter no longer carries it, playback is broken and whoever
    changed it almost certainly did so to satisfy a secret scanner.
    """
    problems = []
    for relative in PO_TOKEN_MINTERS:
        path = ROOT / relative
        if not path.is_file():
            problems.append(f"{relative}: missing; PO-token minting moved or was removed")
            continue
        if PUBLIC_YOUTUBE_WAA_KEY not in path.read_text(encoding="utf-8", errors="ignore"):
            problems.append(
                f"{relative}: public BotGuard API key was removed or externalised. "
                "It is not a secret (youtube.com ships it to every browser) and "
                "PO-token minting fails without it, breaking playback. Keep it "
                "hardcoded; see docs/fork.md."
            )
    return problems


def check_discord_snowflakes() -> list[str]:
    """A literal application id in the Discord sources means the fork is
    impersonating whichever project registered it."""
    problems = []
    for relative in DISCORD_SOURCES:
        directory = ROOT / relative
        for path in sorted(directory.rglob("*.kt")):
            for line_number, line in enumerate(
                path.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1
            ):
                if DISCORD_SNOWFLAKE.search(line):
                    problems.append(
                        f"{path.relative_to(ROOT)}:{line_number}: literal Discord application id"
                    )
    return problems


def check_required_patterns() -> list[str]:
    problems = []
    for relative, needles in REQUIRED_PATTERNS.items():
        path = ROOT / relative
        if not path.is_file():
            problems.append(f"{relative}: missing; credential wiring changed shape")
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for needle in needles:
            if needle not in text:
                problems.append(f"{relative}: expected {needle!r}")
    return problems


def check_build_defaults_off() -> list[str]:
    """The generated BuildConfig must default both credentials to empty, so an
    unconfigured build reports to nobody."""
    build = (ROOT / "shared/build.gradle.kts").read_text(encoding="utf-8", errors="ignore")
    problems = []
    for name in ("SENTRY_DSN", "DISCORD_APP_ID"):
        block = re.search(
            rf'val \w+ =\s*\n\s*providers\s*\n\s*\.gradleProperty\("{name}"\)(.*?)\.trim\(\)',
            build,
            re.S,
        )
        if not block:
            problems.append(f"shared/build.gradle.kts: no provider chain for {name}")
        elif '.orElse(providers.provider { "" })' not in block.group(1):
            problems.append(f"shared/build.gradle.kts: {name} does not default to empty")
    return problems


def main() -> int:
    files = source_files()
    groups = [
        ("upstream credentials", check_upstream_values(files)),
        ("hardcoded Sentry DSN", check_hardcoded_dsn(files)),
        ("hardcoded Discord application id", check_discord_snowflakes()),
        ("public BotGuard key retained", check_public_youtube_key_retained()),
        ("credential wiring", check_required_patterns()),
        ("safe defaults", check_build_defaults_off()),
    ]

    failures = [(name, problems) for name, problems in groups if problems]
    scanned = len(files)
    if not failures:
        print(f"ok: scanned {scanned} source files, no third-party credentials baked in")
        return 0

    print(f"FAILED: scanned {scanned} source files\n")
    for name, problems in failures:
        print(f"{name}:")
        for problem in problems:
            print(f"  {problem}")
        print()
    print(
        "Supply these at build time instead of committing them:\n"
        "  -PSENTRY_DSN=... -PDISCORD_APP_ID=... -PSENTRY_ORG=... -PSENTRY_PROJECT=...\n"
        "or set them as environment variables or in local.properties.\n"
        "An empty value disables the feature, which is the intended default."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
