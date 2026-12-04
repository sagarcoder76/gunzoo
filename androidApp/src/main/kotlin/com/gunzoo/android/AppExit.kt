package com.gunzoo.android

import android.app.Activity
import com.gunzoo.android.utils.isAndroidTv
import com.gunzoo.shared.settings.Settings

internal fun Activity.exitApp() {
    if (isAndroidTv() && Settings.shared.stopMusicOnTaskClear) {
        // TV has no recents gesture; a confirmed root Back exit removes the task instead.
        finishAndRemoveTask()
    } else {
        finish()
    }
}
