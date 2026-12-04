# Install Gunzoo

Gunzoo is an Android app. Upstream Metrolist also ships desktop and iOS builds; this fork does not,
so there are no Windows, macOS, Linux, iOS or iPadOS packages to install. See
[../fork.md](../fork.md).

## Get the package

Use [Gunzoo releases](https://github.com/sagarcoder76/gunzoo/releases) for downloads. The
[release workflow](../../.github/workflows/release.yml) publishes these assets:

| Release asset | What it is |
| --- | --- |
| `Gunzoo.apk` | The signed release APK. This is what the in-app updater installs. |
| `Gunzoo-izzy.apk` | The IzzyOnDroid variant, built without Sentry or Lyprio credentials. |
| `Gunzoo-KMP-mapping.txt` | The R8 mapping for the release, for deobfuscating stack traces. |
| `SHA256SUMS` | Digests for every asset in the release. |

A `nightly` prerelease carries the same `Gunzoo.apk` name, rebuilt from `main`.

Android 7.0 (API 24) or newer is required. The APK is universal, so there is no per-architecture
download.

## Verify a download

Download `SHA256SUMS` from the same release, then calculate the APK's SHA-256 digest before
installing it.

On Linux or macOS:

```sh
printf 'Downloaded file path: '
read -r package
sha256sum -- "$package" 2>/dev/null || shasum -a 256 -- "$package"
```

On Windows, use PowerShell:

```powershell
$package = Read-Host 'Downloaded file path'
Get-FileHash -Algorithm SHA256 -LiteralPath $package
```

Compare all 64 hexadecimal characters with the `Gunzoo.apk` entry in the checksum file. Letter case
does not matter.

A mismatch means you should download the file again. Do not install a mismatched file. If the
publisher supplies no checksum, you cannot perform this comparison. A checksum confirms that the
file matches the publisher's copy; it is not a code-signing certificate.

You can also verify the APK's signature on a computer before transferring it to the device:

```sh
apksigner verify --verbose --print-certs Gunzoo.apk
```

After installation, check the version in Gunzoo's settings, open a song and confirm audible
playback. [android.md](android.md) covers login and the platform-specific checks.

## Before updating or uninstalling

Export a backup from Gunzoo's settings and keep it outside app storage. Keep downloaded music
separately if you need it; do not assume a backup includes every downloaded audio file.

Avoid downgrading a database created by a newer version; see
[downgrade safety](../crash-recovery.md). Uninstalling deletes the app's local data, including the
database, cache and downloads.

Gunzoo's application id is `com.gunzoo.music`, which is different from Metrolist's
`com.metrolist.music`. The two install side by side and do not share a database, so installing
Gunzoo will not update or migrate an existing Metrolist installation. Import your playlists and
settings from a Metrolist backup instead.

If installation or startup still fails, include the APK filename, app version, Android version,
device model and the exact error in a report to the
[issue tracker](https://github.com/sagarcoder76/gunzoo/issues). Remove account details and tokens
before sharing logs.
