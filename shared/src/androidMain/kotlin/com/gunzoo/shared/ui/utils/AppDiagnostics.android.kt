package com.gunzoo.shared.ui.utils

import android.os.Build
import com.gunzoo.shared.crash.FileCrashStore
import com.gunzoo.shared.generated.resources.Res
import com.gunzoo.shared.generated.resources.diagnostics_android
import com.gunzoo.shared.youtube.playback.AndroidContextProvider
import org.jetbrains.compose.resources.getString
import java.io.File

internal actual suspend fun diagnosticDeviceInfo(): DiagnosticDeviceInfo =
    DiagnosticDeviceInfo(
        platform = getString(Res.string.diagnostics_android),
        version = "${Build.VERSION.RELEASE} (${Build.ID})",
        device = Build.MODEL,
        crashes =
            runCatching {
                FileCrashStore(File(AndroidContextProvider.applicationContext.filesDir, "crashes")).count()
            }.getOrNull(),
    )
