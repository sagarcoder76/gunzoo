# Agent guide

Gunzoo is a YouTube Music client for Android, forked from
[Metrolist](https://github.com/MetrolistGroup/Metrolist). Read [docs/fork.md](docs/fork.md) before
changing anything that touches branding, credentials or the module graph.

## One task per PR

- Keep each PR to one task or issue, including every caller needed to complete it. Leave unrelated
  features, refactors, formatting and dependency updates out.
- Check `git status` first. Preserve existing work; never stage, revert or reformat unrelated files.
- Do not commit, push, open a PR, merge or rewrite history without explicit human approval. Never
  force push to `main`; use `--force-with-lease` elsewhere when a rewrite is authorised.
- Do not change `appVersion` or `versionCode` unless release work is explicitly authorised.
- Match existing code style and comment only non-obvious reasoning.
- Do not use hardcoded English (`"en"`) or country (`"US"`) defaults. Derive locale from the system
  locale, user settings or resource directories, and never silently fall back to English.

## Fork invariants

These are the reasons Gunzoo differs from upstream. Breaking one is a regression even when the code
compiles.

- **No third-party credentials in the tree.** Sentry, Discord, Last.fm and Lyprio values resolve at
  build time and default to empty, which disables the feature. Never commit a DSN, application id,
  organisation slug or API key, and never reintroduce a hardcoded default. Run
  `python3 scripts/check_no_upstream_credentials.py` before requesting review; CI runs it too.
- **Preserve upstream identifiers that are not ours.** `com.metrolist.innertubex`,
  `com.metrolist.music.listentogether.proto`, `com.github.MetrolistGroup.*` JitPack coordinates,
  `MetrolistGroup/faraday`, `metrolist.cc`, `metroserverx.meowery.eu` and the Weblate project URLs
  belong to artifacts, services or domains this repository does not own. Renaming them breaks
  resolution, not branding. `docs/fork.md` explains each.
- **Preserve attribution.** Keep the `Metrolist Project (C) 2026` copyright line in source headers,
  the modification notice beside it, and the licence and provenance texts under
  `shared/src/commonMain/composeResources/files/licenses/` and in the provenance documents listed in
  [NOTICE](NOTICE). Those files ship inside the app.
- **Android only.** Do not add desktop, iOS, Kotlin/Native or Skiko targets, source sets or
  dependencies. If a change needs `skikoMain`, it belongs upstream instead.

## Code quality constraints

- **No hardcoded strings.** Never hardcode user-facing text in Kotlin. Add English to
  `shared/src/commonMain/composeResources/values/strings.xml` and read it with
  `stringResource(Res.string.<key>)` or `pluralStringResource(Res.plurals.<key>, ...)`.
- **No hardcoded fallback values or placeholders.** Resolve configuration from settings or
  resources. If a value depends on configuration, wire it properly instead of defaulting it.
- **No hardcoded lists of supported languages.** Derive bundled languages from the
  `composeResources/values*/` directory structure, never from a literal list of tags.
- **No inline fully qualified class names.** Import them.
- **No foreign strings in resource files.** Each `values-XX/strings.xml` holds only language XX, and
  the base `values/strings.xml` holds only English.
- **Preference keys** are defined in `PreferenceKeys.kt` and read through `Settings.shared.<name>`.
- **Content language must respect user settings.** When `contentLanguage` or `contentCountry` is
  `SYSTEM`, use the system locale; otherwise use the selected code.
- **The standard player seek bar** uses the stock Material 3 `Slider`. Passing the player palette
  through `colors` is the only allowed customisation; do not restyle its thumb or track.
- On Android use `stringResource()`, `colorResource()` and `painterResource()` rather than
  `LocalContext.current` for lookups, and `LocalResources.current` for direct access. Add
  `ExperimentalMaterial3Api` or `ExperimentalMaterial3ExpressiveApi` opt-ins where required.

## Modules

| Module | Work here for |
| --- | --- |
| `androidApp` | Android UI, lifecycle and playback integration. |
| `shared` | Reusable logic and UI in `commonMain`, JVM HTTP and SABR in `jvmSharedMain`, Android specifics in `androidMain`. |
| `opusDecoder` | Vendored Media3/libopus JNI decoder. Needs its `libopus` submodule for native builds. |
| `listenTogetherProto` | JVM protobuf generation from the `metroproto` submodule. Models and codecs live in `shared`. |
| `metroproto` | Upstream protobuf schema submodule. Do not modify it here. |

InnerTubeX is an external dependency maintained in
[its own repository](https://github.com/MetrolistGroup/innertubex).

Use [docs/development.md](docs/development.md) for setup and the code map, and
[docs/strings.md](docs/strings.md) before touching UI text. Before build, packaging, CI or protocol
changes, read the relevant reference in [docs/README.md](docs/README.md) and update it when
behaviour changes.

Note that several inherited references still describe the desktop and iOS products, and the
provenance documents reproduce upstream text verbatim on purpose. Do not "fix" those by renaming;
see [docs/fork.md](docs/fork.md).

## Strings and locale

- Add English only to `values/strings.xml`, including keys used solely from Kotlin Multiplatform
  code. The shared XML catalogues are the single source of truth, and missing UI translations fall
  back to base English at runtime.
- Translators maintain `values-*/strings.xml` through Weblate. Never add, remove or rename keys in a
  locale catalogue, even to delete a key you removed from the base catalogue; manual edits break
  Weblate's merges.
- Do not create platform-local string catalogues or copy English into locale catalogues.

## Tests

The suite is kept small on purpose. A test belongs here only when a silent regression would lose
user data or break an external contract that types and review cannot catch:

- Parsers and decoders checked against recorded or reduced fixtures: InnerTube responses, lyrics
  formats, XML, WebM/Opus containers.
- Database migrations, backup, restore and import.
- Credential and secret storage, crypto, and the Listen Together and Device Connect codecs.
- The URL parsing rules that decide which hosts the app treats as its own.

Do not add a test by default. Never write tests that cover view models, UI state, navigation,
layout, timing or haptics; that mirror the implementation; that pin constants, defaults, enum
mappings or string resources; or that exist to raise coverage. Extend an existing test beside the
code rather than adding a file for one fix. If a change breaks an existing test that falls outside
the list above, delete that test rather than repairing it.

Live YouTube tests are opt-in and never run in CI.

## Verify and report

- Build the affected code and run the relevant [checks](docs/checks.md) before review. Fix failures
  you introduce; report unrelated blockers without expanding scope.
- Always run `python3 scripts/check_no_upstream_credentials.py` and
  `./gradlew :androidApp:ktlintCheck` on what you touched.
- Format changed Kotlin with `ktlint --format`. Documentation-only edits need link checks and
  `git diff --check`, not a rebuild.
- A failing CI job is a real result. Fix it, or report the job, the failing step and a log excerpt.
  Never describe a failing or unfinished job as passing.
- Review the final diff for unrelated changes, debug code and secrets. Report actual changes,
  commands, results and unverified behaviour. Never invent verification.

## PRs and commits

- Use Conventional Commits for commit and PR titles, such as `fix(player): preserve queue position`.
  Name branches `<type>/<short-kebab-case-description>`.
- Keep PR bodies to a few factual sentences without lists. Describe the actual change; omit filler.
- Reference a fixed issue with `fixes: #<issue>` or `resolves: #<issue>`, and a related one with
  `related to: #<issue>`, in the PR body. Only when pushing without a PR, put the reference in the
  commit message.
- Every PR body must contain a visible `AI usage:` line naming the models used to author or modify
  its code or documentation. If no AI was used, write `AI usage: No AI was used.`
