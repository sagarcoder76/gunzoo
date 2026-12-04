"""Path selection must never skip the Android build for a change that reaches the APK."""

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

spec = importlib.util.spec_from_file_location("ci_paths", ROOT / ".github/scripts/ci_paths.py")
ci_paths = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci_paths)


def select(*paths):
    return ci_paths.classify(paths)


class ClassifyTest(unittest.TestCase):
    def test_android_sources_select_android(self):
        for path in (
            "androidApp/src/main/kotlin/com/gunzoo/android/App.kt",
            "shared/src/androidMain/kotlin/com/gunzoo/shared/playback/ExoPlaybackPlayer.kt",
            "shared/src/jvmSharedMain/kotlin/com/gunzoo/shared/api/YouTubeRepository.kt",
            "opusDecoder/build.gradle.kts",
            "listenTogetherProto/build.gradle.kts",
        ):
            with self.subTest(path=path):
                self.assertTrue(select(path)["android"])

    def test_common_code_reaches_the_apk(self):
        for path in (
            "shared/src/commonMain/kotlin/com/gunzoo/shared/model/SongItem.kt",
            "shared/src/commonTest/kotlin/com/gunzoo/shared/utils/YouTubeUrlParsingTest.kt",
            "shared/src/commonMain/composeResources/values/strings.xml",
        ):
            with self.subTest(path=path):
                result = select(path)
                self.assertTrue(result["android"])
                self.assertTrue(result["repository"])

    def test_build_configuration_selects_everything(self):
        for path in ("gradle/libs.versions.toml", "gradle.properties", "gradlew", "settings.gradle.kts"):
            with self.subTest(path=path):
                result = select(path)
                self.assertTrue(result["android"])
                self.assertTrue(result["repository"])

    def test_documentation_only_needs_no_build(self):
        for path in ("docs/playback.md", "README.md", "docs/install/android.md"):
            with self.subTest(path=path):
                result = select(path)
                self.assertFalse(result["android"])
                self.assertTrue(result["repository"])

    def test_repository_tooling_needs_no_build(self):
        for path in ("scripts/find_unused_strings.py", ".githooks/pre-commit", "fastlane/metadata/android/en-US/title.txt"):
            with self.subTest(path=path):
                result = select(path)
                self.assertFalse(result["android"])
                self.assertTrue(result["repository"])

    def test_unknown_path_runs_every_check(self):
        result = select("something/unexpected.bin")
        self.assertTrue(result["android"])
        self.assertTrue(result["repository"])

    def test_shared_only_flags_a_common_only_change(self):
        self.assertTrue(select("shared/src/commonMain/kotlin/com/gunzoo/shared/model/SongItem.kt")["shared-only"])
        self.assertFalse(select("androidApp/build.gradle.kts")["shared-only"])

    def test_android_workflow_change_selects_android(self):
        for path in (".github/workflows/build-android.yml", ".github/workflows/ci.yml"):
            with self.subTest(path=path):
                self.assertTrue(select(path)["android"])

    def test_platform_set_is_android_and_repository(self):
        self.assertEqual(("android", "repository"), ci_paths.PLATFORMS)
        self.assertEqual({"android", "repository", "shared-only"}, set(select("README.md")))


class PropertiesWithoutVersionTest(unittest.TestCase):
    def test_version_bumps_are_ignored(self):
        before = "appVersion=14.1.0\nandroid.useAndroidX=true\n"
        after = "appVersion=14.2.0\nandroid.useAndroidX=true\n"
        self.assertEqual(
            ci_paths.properties_without_version(before),
            ci_paths.properties_without_version(after),
        )

    def test_other_changes_are_kept(self):
        before = "appVersion=14.1.0\norg.gradle.parallel=true\n"
        after = "appVersion=14.1.0\norg.gradle.parallel=false\n"
        self.assertNotEqual(
            ci_paths.properties_without_version(before),
            ci_paths.properties_without_version(after),
        )


if __name__ == "__main__":
    unittest.main()
