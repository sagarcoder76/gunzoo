# Contributing to Gunzoo

Gunzoo is an Android-only fork of [Metrolist](https://github.com/MetrolistGroup/Metrolist). Read
[fork.md](fork.md) first: it records what was removed, what was reconfigured, and which upstream
identifiers must stay untouched because they name artifacts, services or domains this repository does
not own.

Start with [development.md](development.md) to build the app and find the code for your change, then
run the relevant [checks](checks.md). Read [strings.md](strings.md) when adding UI text. Contributor
rules are in [AGENTS.md](../AGENTS.md), and attribution is in [NOTICE](../NOTICE).

## References for specific changes

Read these when working on the corresponding feature. They are not prerequisites for a first
contribution.

| Area | Reference |
| --- | --- |
| What this fork changed and what still points upstream | [Fork](fork.md) |
| Artwork, animated covers and system colors | [Rendering](rendering.md) |
| Media menus, action ownership and platform differences | [Media menus](media-menus.md) |
| YouTube integration, pagination and live tests | [InnerTube](innertube.md) |
| Cache, downloads and storage safety | [Audio caching](audio-cache.md) |
| Crash recovery, saved reports and downgrade safety | [Crash recovery](crash-recovery.md) |
| Android service binding and startup | [Android startup](android-startup.md) |
| Device pairing and remote playback | [Device Connect](device-connect.md) |
| Shared rooms, codecs and invitation links | [Listen Together](listen-together.md) |
| Playback failures and automatic error skipping | [Playback errors](playback.md) |
| Audio processing and equalizer profiles | [Audio processing](audio-processing.md) |

## Release and CI

- [Releasing](releasing.md) covers version changes and stable releases. Nightly and stable Android
  builds run through [reusable-android-build.yml](../.github/workflows/reusable-android-build.yml).
- [Build performance](build-performance.md) covers release build bottlenecks, caching and compiler
  settings.
- [Dependency updates](dependencies.md) records compatibility holds and upstream build warnings.
- [Running without kotlin-reflect](kotlin-reflect.md) lists restrictions on the embedded server.
- [Test fixtures](test-fixtures.md) records provenance and regeneration commands.
- [Romanization and language detection](romanization.md) covers glyphmind, dictionary downloads and
  local translation decisions.
- [Translation attribution](translation-attribution.md) records imported translation credits.

## Inherited documents

Several references were written for a three-platform product and still mention the desktop and iOS
targets this fork removed, including parts of [development.md](development.md) and
[checks.md](checks.md). The provenance and
history documents — [changelog.md](changelog.md), [translation-attribution.md](translation-attribution.md),
[romanization.md](romanization.md), [test-fixtures.md](test-fixtures.md),
[wrapped-research.md](wrapped-research.md) and [dependencies.md](dependencies.md) — reproduce
upstream text verbatim on purpose, because they record what another project shipped and who wrote it.

Do not "fix" either category by renaming. Correcting a desktop instruction that no longer applies is
welcome; rewriting attribution or release history is not.

## Verifying before review

```sh
python3 scripts/check_no_upstream_credentials.py
python3 -m unittest discover -s .github/tests
./gradlew :androidApp:ktlintCheck
```

Stable release history is in [changelog.md](changelog.md).
