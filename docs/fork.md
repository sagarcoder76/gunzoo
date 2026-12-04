# What this fork changed

Gunzoo forked Metrolist at appVersion 14.1.0 (versionCode 156). This file records what was removed,
what was reconfigured, and what still depends on infrastructure the fork does not control. Read it
before merging upstream changes, because the parts that still point upstream are deliberate and a
blanket rename will break them.

[NOTICE](../NOTICE) covers copyright and attribution.

## Removed: the desktop and iOS products

Metrolist is a Kotlin Multiplatform app for Android, desktop and iOS. Gunzoo ships Android only.

Deleted modules: `desktopApp`, `iosApp`, `metro-wv2-helper`, `aur`, `flatpak`, `packaging`, and the
desktop-only CI workflows, scripts and GraalVM native-image experiment.

Deleted `shared` source sets: `desktopMain`, `desktopTest`, `skikoMain`, `iosMain`, `iosTest`.

This is safe by construction. Upstream wires the source set graph as:

```
commonMain
├── jvmSharedMain ──┬── androidMain     ← Android's closure
│                   └── desktopMain ──── also depends on skikoMain
└── skikoMain ──────── iosMain          ← also depends on skikoMain
```

`androidMain.dependsOn(jvmSharedMain)` and nothing in the Android closure references `skikoMain`,
which only `desktopMain` and `iosMain` use. So Android compiles from
`commonMain + jvmSharedMain + androidMain` exactly, and everything removed sits outside that
closure.

`shared/build.gradle.kts` went from 1,077 lines to 782. Gone with the targets: the Bytedeco FFmpeg
native packaging (including the Windows ARM64 preset-class rebuild), the ICU4J data-stripping jar,
the `jvm("desktop")` and `iosArm64`/`iosSimulatorArm64` targets, the iOS `playbackObservation`
cinterop, `KotlinNativeSimulatorTest` configuration, the reflection-free desktop server test suites,
`desktopJar` and `verifyDesktopJarIntegrity`. Seven imports became unused and were pruned; two of
them (`Property`, `Input`) were already dead upstream.

One relocation was needed rather than a deletion. `GenerateOpusTestFixture` read its input binary
from `src/desktopTest/resources/ffmpeg/opus-251.webm` but generates `OpusTestFixture.kt` into
`commonTest`, where `WebmOpusTest` is the only consumer. The fixture now lives at
`shared/src/commonTest/resources/ffmpeg/opus-251.webm`, next to the code that uses it.

`gradle.properties` lost the `kotlin.native.*` and `kotlin.mpp.enableCInteropCommonization`
settings, and the version catalog lost 20 library aliases and 9 version keys that only the removed
targets consumed.

## Reconfigured: credentials that belonged to upstream

Upstream compiled three identifiers belonging to the Metrolist project into the binary.

| Value | Where upstream put it | What a fork would do with it |
| --- | --- | --- |
| Sentry DSN `https://fe4474…@o4511744603193344.ingest.de.sentry.io/4511744608436304` | `androidApp/src/release/.../SentryManager.kt`, plus the desktop and iOS managers | Send your users' crash reports, device state and redacted playback logs to Metrolist's Sentry organisation |
| Sentry Gradle `org`/`projectName` | `androidApp/build.gradle.kts` | Upload your ProGuard mappings and source context to Metrolist's Sentry project |
| Discord application id `1447278780795064401` | `DiscordRpcManager.kt`, `DiscordAuth.kt`, and a `buildConfigField` | Present your app to Discord as Metrolist's client and run its OAuth flow against Metrolist's redirect registration |

Each now resolves through the chain the build already used for the Last.fm and Lyprio credentials:
Gradle property, then environment variable, then `local.properties`, then empty. They are emitted
into the generated `com.gunzoo.shared.BuildConfig` as `SENTRY_DSN` and `DISCORD_APP_ID`, and
`SENTRY_ORG`/`SENTRY_PROJECT` feed the Gradle Sentry block.

An empty value disables the feature rather than falling back:

- `isCrashReportingAvailable()` now also requires a non-blank DSN. That one predicate already gated
  the onboarding consent page, the privacy toggle in Settings, the three early returns in
  `PlaybackErrorReporter` and Sentry initialisation, so an unconfigured build hides the entire
  crash-reporting surface instead of offering a toggle that reports to someone else.
- `DiscordRpcManager.connectionAllowed()` now requires a non-blank application id. It is the
  predicate passed to `DiscordGateway` and consulted before every reconnect, so Rich Presence never
  dials out with a client id it does not own.
- The `DISCORD_APP_ID` `buildConfigField` in `androidApp/build.gradle.kts` was deleted outright. It
  had no consumers; the values that matter live in the shared `BuildConfig`.

`scripts/check_no_upstream_credentials.py` asserts all of this and runs in the `repository` CI job.
It checks for the known upstream values, for any hardcoded Sentry DSN or Discord snowflake in the
sources that use them, and for the structural guarantees above, so the credentials cannot return
when you merge upstream changes.

### The one hardcoded key that stays

Not every `AIza…` string is a secret. `BotGuardPoTokenMinter` and `PageBoundPoTokenMinter` send
`GOOGLE_API_KEY = "AIzaSyDyT5W0Jh49F30Pqqtyfdf7pDLFKLJoAnw"` as the `x-goog-api-key` header when
they call YouTube's `GenerateIT` Web Anti-Abuse endpoint to mint PO tokens. That value is **Google's
public BotGuard key**: youtube.com embeds it in every page it serves, and the canonical
[`bgutils-js`](https://www.npmjs.com/package/bgutils-js) library hardcodes the same string for the
same call. It authorises no private account, cannot be rotated by us, and PO-token minting — and
therefore all playback — fails without it.

This is the exact opposite of the Sentry and Discord values above, so it is deliberately **not**
externalised. Moving it to build config and defaulting it to empty, which is the right call for a
private credential, would ship an app that cannot play audio. Secret scanners (GitHub's push
protection included) flag it as a false positive; several public projects have documented the same
key as non-secret. Both minters carry a comment saying so, and `check_no_upstream_credentials.py`
asserts the key is still present at both sites, so a well-meaning "externalise the leaked key"
change fails CI with an explanation instead of silently breaking playback.

Two related fixes: the in-app updater read `api.github.com/repos/MetrolistGroup/Metrolist/releases`,
which would have offered Gunzoo users a Metrolist APK to install, and it now reads this repository.
And CI required `LASTFM_API_KEY`, `LASTFM_SECRET`, `LYPRIO_BASE_URL` and `LYPRIO_HMAC_KEY` for any
release build, so a fork without those accounts could not ship at all; they now warn, which is safe
because `LastFM.initialize()` already ignores a blank key and reports `apiKeyConfigured()`, and the
IzzyOnDroid variant already ships with empty Lyprio credentials by design.

CI also moved off upstream's Blacksmith-hosted runners to `ubuntu-latest`.

## Deliberately still pointing upstream

These were preserved on purpose. Renaming them breaks a build or a feature rather than rebranding it.

**`com.metrolist.innertubex`** — the package of the InnerTubeX artifact resolved from JitPack as
`com.github.MetrolistGroup.innertubex`. It is not this repository's code; renaming the imports
leaves all 286 of them unresolved. The same applies to the Kotlin `internal` name-mangling suffixes
in `androidApp/src/main/baseline-prof.txt`, which embed the Maven coordinate
(`selectClients$com_github_MetrolistGroup_innertubex`). Renamed, those rules silently stop matching
and the baseline profile loses the optimisation without failing.

**`com.metrolist.music.listentogether.proto`** — generated by `listenTogetherProto` from the
`metroproto` submodule, whose `.proto` declares `option java_package = "com.metrolist.music.listentogether.proto"`.
Upstream's own guidance is not to modify that schema here, so the generated package, the import in
`MessageCodec.kt` and the ProGuard keep rule in `listenTogetherProto` all retain it.

**`MetrolistGroup/faraday`** — serves the player configuration registry that
`GunzooPlayerConfigRepository` reads. The library rejects every other source, so a renamed URL
returns a 404 and loses the cipher hints.

**`metrolist.cc`** — functional, not cosmetic. It backs the Listen Together invite links the app
generates (`ShareUrls`), the host checks in `YouTubeUrlParsing` and `MobileRoutes`, the `autoVerify`
App Links intent filter in `AndroidManifest.xml` and the privacy policy link in onboarding. The fork
does not own the domain; renamed, invite links resolve nowhere and the privacy link 404s.

**`metroserverx.meowery.eu`** — the default Listen Together relay. Already user-configurable in
Settings, so leave it as a working default.

**`translate.metrolist.cc` and `hosted.weblate.org`** — the Weblate projects that produced the
bundled translations in `composeResources/values-*`.

**`metroserverx` test hosts** — `*.metrolist.workers.dev` appears in `YouTubeUrlParsingTest` as
fixtures asserting how non-YouTube hosts are handled. They must keep matching what the
implementation checks for.

The `metrolist://` URI scheme *was* renamed, to `gunzoo://`. Unlike the domain it is internal to the
app: it labels SABR media items for Media3, Automotive and canvas playback, and the manifest scheme
and every parser were renamed together.

## Attribution

A blanket rename rewrites copyright headers and provenance notices, which GPL-3.0 section 5 does
not permit. Source headers keep `Metrolist Project (C) 2026` and add a line naming Gunzoo as the
modifier, across 252 files. The glyphmind `NOTICE.md` that ships inside the app, the translator
credits, and upstream's release history and provenance documents are reproduced verbatim, because
they record what another project shipped and who wrote it. No file in this repository claims Gunzoo
copyright over upstream code.

`scripts/check_fork_consistency.py` re-verifies this on every change: it fails if any relative link,
package declaration or attribution record stops resolving, so the notices cannot silently rot when
you merge upstream changes.

## How this fork was produced

The repository was derived from a single upstream clone at appVersion 14.1.0 by a sequence of
one-shot transforms, run in this order:

1. **Import** the Android-only subset — `shared`, `androidApp`, `opusDecoder`, `listenTogetherProto`,
   the Gradle wrapper and catalog, and the build-critical `.github` and `fastlane` metadata — and
   drop `desktopApp`, `iosApp` and the desktop-only packaging.
2. **Rebrand** `com.metrolist.*` to `com.gunzoo.*` and the product name, subject to the preserve list
   above. The rebrand counted its substitutions and its preserved matches, which is how the
   innertubex and faraday breakages were caught: preserving only the JitPack coordinate left 705
   references to a package the artifact does not actually export.
3. **Cut the desktop and iOS targets** from `shared/build.gradle.kts` and the settings, prune the
   version catalog and `gradle.properties` of what only those targets used, and relocate the Opus
   test fixture into `commonTest`.
4. **Externalise the third-party credentials** and repoint the updater, as described above.
5. **Repair attribution** — restore the verbatim provenance documents and rewrite the source headers
   to keep upstream copyright beside the Gunzoo modification line.

The transform scripts were scratch tooling pinned to the machine that ran them and to the throwaway
upstream clone, so they are not committed. The derivation lives in the git history of the initial
import commit instead, and the two properties that must never regress — no upstream credentials, and
an internally consistent, correctly attributed tree — are enforced continuously by
`scripts/check_no_upstream_credentials.py` and `scripts/check_fork_consistency.py`, both of which run
in the `repository` CI job.
