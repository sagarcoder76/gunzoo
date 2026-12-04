#!/usr/bin/env python3
"""Catch the breakage a rebrand causes that a compiler would normally catch for you.

Gunzoo was produced from Metrolist by renaming a package namespace across roughly
1,400 files and deleting two of three product targets. Both operations fail in
ways that are invisible until build time, and this repository has no JDK, so
build time is not available here. These checks substitute for it:

* a `package` declaration that no longer matches its directory is an unresolved
  reference for every importer;
* an `android:name` in the manifest naming a class that does not exist is a
  runtime crash at process start, not a compile error;
* a Room schema directory that no longer matches the database class FQN silently
  drops migration verification;
* a build script or workflow naming a deleted module fails configuration;
* a baseline profile rule naming a package that does not exist never matches, so
  the optimisation is lost without any error at all;
* a documentation link to a deleted file is a broken reference for the next
  contributor.

Run it with `python3 scripts/check_fork_consistency.py`.
"""

from __future__ import annotations

import re
import sys
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {"_upstream", ".git", "build", ".gradle"}

MODULES_DELETED_FROM_FORK = (
    "desktopApp", "iosApp", "metro-wv2-helper", "aur", "flatpak", "packaging",
)
SOURCE_SETS_DELETED_FROM_FORK = (
    "desktopMain", "desktopTest", "skikoMain", "iosMain", "iosTest", "jvmMain",
)

# This checker names the removed modules on purpose: they are its own deny list.
SELF_REFERENCE = {"check_fork_consistency.py"}

# Upstream release history and provenance records, reproduced verbatim. Their
# links describe upstream's tree, so they are not expected to resolve here.
PROVENANCE_DOCS = {
    "docs/changelog.md", "docs/dependencies.md", "docs/romanization.md",
    "docs/test-fixtures.md", "docs/translation-attribution.md", "docs/wrapped-research.md",
}

# Compose resource accessors are generated at build time and exist in no source
# directory, so a baseline profile rule naming them is correct.
GENERATED_PACKAGES = ("com.gunzoo.shared.generated.resources",)

PACKAGE_RE = re.compile(r"^\s*package\s+([A-Za-z0-9_.]+)", re.M)
MANIFEST_NAME_RE = re.compile(r'android:name="([A-Za-z][A-Za-z0-9_.]*)"')
MARKDOWN_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def tracked(root: Path = ROOT):
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        parts = path.relative_to(ROOT).parts
        if parts and parts[0] in SKIP_DIRS:
            continue
        yield path


def kotlin_source_roots() -> list[Path]:
    """Every `src/<sourceSet>/kotlin` directory that holds package-structured code."""
    return sorted(
        path.parent
        for path in tracked()
        if path.suffix == ".kt" and "/kotlin/" in path.as_posix()
    )


def check_package_matches_directory() -> list[str]:
    problems = []
    roots = set()
    for path in tracked():
        if path.suffix != ".kt":
            continue
        posix = path.as_posix()
        if "/kotlin/" not in posix:
            continue
        roots.add(Path(posix.split("/kotlin/")[0] + "/kotlin"))

    for root in sorted(roots):
        for path in sorted(root.rglob("*.kt")):
            text = path.read_text(encoding="utf-8", errors="ignore")
            match = PACKAGE_RE.search(text)
            if not match:
                continue
            declared = match.group(1)
            expected_dir = declared.replace(".", "/")
            actual_dir = path.parent.relative_to(root).as_posix()
            if actual_dir != expected_dir:
                problems.append(
                    f"{path.relative_to(ROOT)}: package {declared} but directory {actual_dir or '<root>'}"
                )
    return problems


def check_manifest_classes_exist() -> list[str]:
    """Every component class the manifest names must exist, or the app crashes on startup.

    Only component elements are checked. `<action android:name>` holds an intent
    action string such as `com.gunzoo.music.action.SEARCH`, which looks like a
    class name but is not one.
    """
    manifest = ROOT / "androidApp/src/main/AndroidManifest.xml"
    if not manifest.is_file():
        return ["androidApp/src/main/AndroidManifest.xml is missing"]

    declared = set()
    for path in tracked():
        if path.suffix not in {".kt", ".java"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        match = PACKAGE_RE.search(text)
        if not match:
            continue
        package = match.group(1)
        for class_match in re.finditer(
            r"^\s*(?:public\s+|internal\s+|abstract\s+|open\s+|final\s+)*(?:class|object|interface)\s+([A-Za-z0-9_]+)",
            text,
            re.M,
        ):
            declared.add(f"{package}.{class_match.group(1)}")
        # Top-level facades are addressed as FooKt.
        declared.add(f"{package}.{path.stem}Kt")

    android = "{http://schemas.android.com/apk/res/android}"
    components = {"application", "activity", "activity-alias", "service", "receiver", "provider"}
    problems = []
    try:
        root = ET.parse(manifest).getroot()
    except ET.ParseError as error:
        return [f"AndroidManifest.xml does not parse: {error}"]
    for element in root.iter():
        if element.tag not in components:
            continue
        name = element.get(f"{android}name")
        if not name or not name.startswith("com.gunzoo."):
            continue  # framework and library components, or a relative name
        if name not in declared:
            problems.append(
                f"AndroidManifest.xml <{element.tag}> names {name}, which no source file declares"
            )
    return problems


def check_room_schema_directory() -> list[str]:
    schemas = ROOT / "shared/schemas"
    if not schemas.is_dir():
        return []
    problems = []
    for entry in sorted(schemas.iterdir()):
        if not entry.is_dir():
            continue
        fqn = entry.name
        expected = fqn.replace(".", "/")
        class_name = fqn.rsplit(".", 1)[-1]
        hits = [
            path for path in tracked()
            if path.suffix == ".kt"
            and path.as_posix().endswith(f"{expected}.kt")
            and re.search(rf"\b(class|object)\s+{class_name}\b", path.read_text(errors="ignore"))
        ]
        if not hits:
            problems.append(f"shared/schemas/{fqn}: no database class at {expected}.kt")
    return problems


def check_deleted_modules_unreferenced() -> list[str]:
    """Only real references count, not prose that happens to contain the word.

    A removed module or source set shows up as a Gradle project path
    (`:desktopApp`), a filesystem path (`desktopApp/src`, `src/desktopMain`) or a
    quoted identifier. Matching the bare word instead flags AGP's own `packaging
    {}` block and this checker's own deny list.
    """
    problems = []
    names = MODULES_DELETED_FROM_FORK + SOURCE_SETS_DELETED_FROM_FORK
    patterns = []
    for name in names:
        patterns.append((name, re.compile(rf"(?<![\w-]):{re.escape(name)}\b")))
        patterns.append((name, re.compile(rf"(?<![\w./-]){re.escape(name)}/")))
        patterns.append((name, re.compile(rf"src/{re.escape(name)}\b")))
        patterns.append((name, re.compile(rf'"{re.escape(name)}"')))

    for path in tracked():
        if path.suffix not in {".kts", ".yml", ".yaml", ".toml", ".properties", ".py"}:
            continue
        if path.name in SELF_REFERENCE:
            continue  # this checker names the removed modules as its own deny list
        text = path.read_text(encoding="utf-8", errors="ignore")
        for line_number, line in enumerate(text.splitlines(), start=1):
            if line.lstrip().startswith(("#", "//")):
                continue
            for name, pattern in patterns:
                if pattern.search(line):
                    problems.append(
                        f"{path.relative_to(ROOT)}:{line_number}: references removed {name}"
                    )
                    break
    return problems


def check_gradle_modules_exist() -> list[str]:
    settings = (ROOT / "settings.gradle.kts").read_text(encoding="utf-8")
    problems = []
    for module in re.findall(r'include\("([^"]+)"\)', settings):
        if not (ROOT / module.removeprefix(":")).is_dir():
            problems.append(f"settings.gradle.kts includes {module}, which has no directory")
    return problems


def check_baseline_profile_packages() -> list[str]:
    """A rule naming a package that does not exist silently never matches."""
    profile = ROOT / "androidApp/src/main/baseline-prof.txt"
    if not profile.is_file():
        return []

    known = set()
    for path in tracked():
        if path.suffix != ".kt":
            continue
        match = PACKAGE_RE.search(path.read_text(encoding="utf-8", errors="ignore"))
        if match:
            known.add(match.group(1))
    # External artifacts contribute packages this repository does not declare.
    known.add("com.metrolist.innertubex")
    known.add("com.metrolist.music.listentogether.proto")

    problems = []
    seen = set()
    for line in profile.read_text(encoding="utf-8", errors="ignore").splitlines():
        match = re.search(r"[A-Z]*L(com/gunzoo/[A-Za-z0-9_/]+?)(?:\$|;|->|\*\*)", line)
        if not match:
            continue
        package = match.group(1).replace("/", ".")
        if package in seen:
            continue
        if any(package.startswith(generated) for generated in GENERATED_PACKAGES):
            continue
        # Match the package or any parent; inner classes and file facades vary.
        if not any(known_package == package or known_package.startswith(package + ".")
                   or package.startswith(known_package + ".") for known_package in known):
            seen.add(package)
            problems.append(f"baseline-prof.txt names package {package}, declared nowhere")
    return problems


def check_markdown_links() -> list[str]:
    """Every relative link must resolve. `NOTICE` has no suffix but is Markdown."""
    problems = []
    for path in tracked():
        relative = path.relative_to(ROOT).as_posix()
        if path.suffix != ".md" and path.name != "NOTICE":
            continue
        if relative in PROVENANCE_DOCS:
            continue
        for target in MARKDOWN_LINK_RE.findall(path.read_text(encoding="utf-8", errors="ignore")):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            resolved = (path.parent / target.split("#")[0]).resolve()
            if not resolved.exists():
                problems.append(f"{relative}: link to missing {target}")
    return problems


def check_version_catalog() -> list[str]:
    catalog_path = ROOT / "gradle/libs.versions.toml"
    catalog = tomllib.loads(catalog_path.read_text(encoding="utf-8"))
    scripts = "\n".join(
        path.read_text(encoding="utf-8", errors="ignore")
        for path in tracked() if path.suffix == ".kts"
    )
    problems = []
    referenced = set()
    for section in ("libraries", "plugins"):
        for alias, value in catalog.get(section, {}).items():
            if isinstance(value, dict) and isinstance(value.get("version"), dict):
                ref = value["version"].get("ref")
                if ref:
                    referenced.add(ref)
                    if ref not in catalog.get("versions", {}):
                        problems.append(f"libs.versions.toml: {section}.{alias} refers to missing version {ref}")
            dotted = alias.replace("-", ".")
            if f"libs.{dotted}" not in scripts and f"libs.plugins.{dotted}" not in scripts:
                problems.append(f"libs.versions.toml: {section}.{alias} is not used by any build script")
    for key in catalog.get("versions", {}):
        if key not in referenced and f"libs.versions.{key}" not in scripts:
            problems.append(f"libs.versions.toml: version {key} is referenced by nothing")
    return problems


def check_actions_are_sha_pinned() -> list[str]:
    """Third-party actions must pin a full commit SHA, not a mutable tag.

    A `@v4` tag can be repointed at different code without the workflow changing,
    so pinning the SHA is the supply-chain guarantee. Local `./.github/...`
    composite actions are exempt: they are this repository's own code.
    """
    uses = re.compile(r"uses:\s*([^\s#]+)")
    problems = []
    for path in tracked():
        if path.suffix not in {".yml", ".yaml"}:
            continue
        for line_number, line in enumerate(
            path.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1
        ):
            match = uses.search(line)
            if not match:
                continue
            ref = match.group(1)
            if ref.startswith(("./", "../", "/")):
                continue  # local composite action or workflow
            owner_action, _, version = ref.partition("@")
            if not version:
                problems.append(f"{path.relative_to(ROOT)}:{line_number}: {ref} has no version pin")
            elif not re.fullmatch(r"[0-9a-f]{40}", version):
                problems.append(
                    f"{path.relative_to(ROOT)}:{line_number}: {owner_action} pinned to mutable "
                    f"'{version}', not a full commit SHA"
                )
    return problems


def check_no_metrolist_package_left() -> list[str]:
    """Our own namespace must be fully renamed; the external one must be fully kept."""
    problems = []
    external_roots = ("com.metrolist.innertubex", "com.metrolist.music.listentogether.proto")
    for path in tracked():
        if path.suffix not in {".kt", ".java", ".kts"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for match in re.finditer(r"com[./]metrolist[./]([A-Za-z0-9_]+)", text):
            root = match.group(1)
            dotted = f"com.metrolist.{root}"
            if not any(dotted == e or dotted.startswith(e + ".") or e.startswith(dotted + ".")
                       for e in external_roots):
                line_number = text[: match.start()].count("\n") + 1
                problems.append(
                    f"{path.relative_to(ROOT)}:{line_number}: unrenamed namespace com.metrolist.{root}"
                )
    return problems


CHECKS = [
    ("package declarations match directories", check_package_matches_directory),
    ("manifest classes exist", check_manifest_classes_exist),
    ("Room schema directories match database classes", check_room_schema_directory),
    ("removed modules and source sets are unreferenced", check_deleted_modules_unreferenced),
    ("Gradle module includes exist", check_gradle_modules_exist),
    ("baseline profile packages exist", check_baseline_profile_packages),
    ("Markdown links resolve", check_markdown_links),
    ("version catalog is consistent", check_version_catalog),
    ("GitHub Actions are SHA-pinned", check_actions_are_sha_pinned),
    ("namespace rename is complete", check_no_metrolist_package_left),
]


def main() -> int:
    failures = 0
    for name, check in CHECKS:
        problems = check()
        if problems:
            failures += 1
            print(f"FAIL  {name} ({len(problems)})")
            for problem in problems[:12]:
                print(f"        {problem}")
            if len(problems) > 12:
                print(f"        ... and {len(problems) - 12} more")
        else:
            print(f"ok    {name}")
    print()
    if failures:
        print(f"{failures} of {len(CHECKS)} checks failed")
        return 1
    print(f"all {len(CHECKS)} consistency checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
