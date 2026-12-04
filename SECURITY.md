# Security policy

## Scope

This policy covers Gunzoo, the Android application in this repository.

Gunzoo forks [Metrolist](https://github.com/MetrolistGroup/Metrolist). A vulnerability you find in
code this fork inherited unchanged also affects upstream, and reporting it there helps every fork.
Upstream's contact is `security@metrolist.cc`; this repository is not affiliated with that address,
so do not send Gunzoo-specific reports to it.

## Supported versions

Only the latest release receives security fixes.

## Reporting a vulnerability

Do not report security vulnerabilities in public issues.

Use [GitHub's private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability)
on this repository if it is enabled. Otherwise open a contact channel with the maintainers directly.

Include the affected version, the commit the build came from, and steps to reproduce. We will
acknowledge the report and keep you updated while we work on a fix.

## Things worth knowing about this fork

- **Credentials are build-time configuration.** Sentry, Discord, Last.fm and Lyprio values are not
  compiled in and default to empty, which disables the feature that uses them. A Gunzoo build you did
  not configure yourself reports to nobody. If you are reviewing a build someone else produced, ask
  which values they supplied; `scripts/check_no_upstream_credentials.py` verifies a source tree
  carries none of upstream's.
- **Crash reporting is opt-in twice over.** It needs a configured DSN at build time and an explicit
  user consent at runtime, and reports pass through `redactDiagnosticText` and `redactDiagnosticUrl`
  before leaving the device. See [docs/crash-recovery.md](docs/crash-recovery.md).
- **The Listen Together relay is a third party.** The default server is
  `wss://metroserverx.meowery.eu/ws`, which this fork does not operate, and it is user-configurable
  in Settings. Room publication sends queue and playback state to whoever runs the server you point
  it at.
- **Playback uses YouTube's private InnerTube API.** That may violate YouTube's Terms of Service,
  and your account is your responsibility. See the warning in [README.md](README.md).
