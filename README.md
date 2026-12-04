# Gunzoo

A Material Design YouTube Music client for Android.

Gunzoo is a fork of [Metrolist](https://github.com/MetrolistGroup/Metrolist), rebuilt as an
Android-only product and hardened so that a build of this repository does not hand your users'
data, or your release pipeline, to a project you do not control.

Licensed under GPL-3.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

> [!WARNING]
> Using Gunzoo to access YouTube Music may violate YouTube's Terms of Service. You use it at your
> own risk, and you are responsible for any consequences to your account.
>
> YouTube Music is region-restricted. If the service is unavailable where you are, you need a VPN
> or proxy in a supported region.

## What changed from Metrolist

Upstream is a Kotlin Multiplatform app for Android, desktop and iOS. Gunzoo keeps the Android
product and drops the rest, then removes the third-party credentials upstream compiled into the
binary.

**Android only.** `desktopApp`, `iosApp` and the `desktopMain`, `desktopTest`, `skikoMain`,
`iosMain` and `iosTest` source sets are gone, along with the FFmpeg, ICU4J, GraalVM and
Kotlin/Native machinery that only they needed. `shared/build.gradle.kts` went from 1,077 lines to
782. This is safe by construction rather than by testing: upstream wires
`androidMain.dependsOn(jvmSharedMain)` and never references `skikoMain`, so Android's compile
closure is exactly `commonMain + jvmSharedMain + androidMain` and nothing outside it was removed.

**No credentials belonging to someone else.** Upstream shipped Metrolist's Sentry crash-reporting
DSN in three places, its Sentry organisation and project slugs in the Gradle build, and its Discord
application id in two source files and a `buildConfigField`. A fork that kept them would send your
users' crash reports, device state and redacted playback logs to Metrolist's Sentry account, and
would present itself to Discord as Metrolist's client. Each value now resolves at build time
through the same chain the build already used for the Last.fm and Lyprio credentials — Gradle
property, then environment variable, then `local.properties`, then empty — and an empty value turns
the feature off rather than falling back to upstream.

`isCrashReportingAvailable()` is the single predicate that gates the onboarding consent page, the
privacy toggle, the playback error reporter and Sentry initialisation, so requiring a configured
DSN there removes the whole crash-reporting surface from an unconfigured build instead of leaving a
toggle that reports to a stranger. Discord's `connectionAllowed()` gained the same guard.

`scripts/check_no_upstream_credentials.py` enforces all of this and runs in CI, so the values cannot
creep back in when you merge upstream changes.

**A release pipeline you can actually run.** Upstream CI ran on Blacksmith-hosted runners and
failed any release build missing Last.fm and Lyprio credentials. Gunzoo runs on `ubuntu-latest`,
and those credentials now warn instead of failing, because `LastFM.initialize()` already ignores a
blank key and the IzzyOnDroid variant already ships with empty Lyprio values. Twenty dependency
aliases and nine version keys that only the desktop and iOS targets consumed are gone from the
version catalog.

**Attribution kept intact.** A blanket rename silently rewrites copyright headers and provenance
notices, which GPL-3.0 section 5 does not allow. Source files keep
`Metrolist Project (C) 2026` and add a line naming Gunzoo as the modifier. Third-party licence
texts, the glyphmind `NOTICE.md`, the translator credits and upstream's release history are
restored verbatim. See [NOTICE](NOTICE).

## Configuration

Nothing here is required to build or run. Each value is optional and defaults to off.

| Property | Environment | Effect when empty |
| --- | --- | --- |
| `SENTRY_DSN` | `SENTRY_DSN` | Crash reporting is hidden entirely |
| `DISCORD_APP_ID` | `DISCORD_APP_ID` | Discord Rich Presence never connects |
| `SENTRY_ORG`, `SENTRY_PROJECT` | same | No symbol upload |
| `SENTRY_AUTH_TOKEN` | `SENTRY_AUTH_TOKEN` | No source context or ProGuard mapping upload |
| `LASTFM_API_KEY`, `LASTFM_SECRET` | same | Last.fm artwork and scrobbling disabled |
| `LYPRIO_BASE_URL`, `LYPRIO_HMAC_KEY` | same | Lyprio lyrics service disabled |

Set them with `-PSENTRY_DSN=...`, as environment variables, or in `local.properties`.
`SENTRY_DSN` must be HTTPS and `DISCORD_APP_ID` must be numeric; the build fails otherwise rather
than emitting a binary with a malformed credential.

## Building

Requirements: JDK 25 (25.0.5.1 or newer, enforced by the root build script) and the Android SDK
with NDK `30.0.16248370`.

```sh
git submodule update --init --recursive   # metroproto schema and libopus sources
./gradlew :androidApp:assembleDebug
```

`metroproto` supplies the Listen Together protocol definitions and
`opusDecoder/src/main/jni/libopus` supplies the Opus decoder sources. Both are upstream
repositories and neither is vendored here. The Android build also resolves
`com.github.MetrolistGroup.innertubex` from JitPack, so first builds need network access and may
take a while; `gradle.properties` raises the HTTP timeouts for exactly that reason.

Start with [docs/development.md](docs/development.md) for the code map, and read
[docs/fork.md](docs/fork.md) for what this fork changed and what still depends on upstream.

## Still pointing at upstream

Renaming everything would have broken working features, so these deliberately keep their upstream
values. Each is documented in [docs/fork.md](docs/fork.md).

- **`metrolist.cc`** backs the Listen Together invite links the app generates, the `autoVerify`
  App Links intent filter and the privacy policy link. The fork does not own the domain, and
  renaming it would produce invite links that resolve nowhere.
- **`metroserverx.meowery.eu`** is the default Listen Together relay, already user-configurable in
  Settings.
- **`com.metrolist.innertubex`** is the package of the InnerTubeX artifact, not of this repository.
  Renaming it leaves every import unresolved.
- **`com.metrolist.music.listentogether.proto`** is generated from the `metroproto` submodule, whose
  `java_package` option this repository must not change.
- **`MetrolistGroup/faraday`** serves the player configuration registry the cipher service reads.
- **Weblate** at `translate.metrolist.cc` produced the bundled translations.

## Known follow-ups

- The app icon, splash art and `drawable-nodpi` icon sets are still upstream's. Shipping
  Metrolist's logo on an app called Gunzoo is worth replacing before you distribute a build.
- The `autoVerify` App Links filter claims `metrolist.cc`, whose `assetlinks.json` lists upstream's
  package. Verification fails for `com.gunzoo.music`, so those links will not open Gunzoo
  automatically. Either drop that intent filter or serve your own domain.
- The in-app updater reads releases from `sagarcoder76/gunzoo`. Until you publish a `nightly`
  release and version tags there, update checks return nothing.
- `AboutCommunityLinkKind.DISCORD` and `TELEGRAM` are retained but unused: the fork has no
  communities to link to, and pointing users at another project's chat rooms sends support requests
  to people who cannot act on them.

## Thanks

Gunzoo exists because of [Metrolist](https://github.com/MetrolistGroup/Metrolist) and its
contributors, and before that [InnerTune](https://github.com/zionhuang/InnerTune). The in-app
credits list the people who wrote the code; this repository would not exist without them.
