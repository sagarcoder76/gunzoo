package com.gunzoo.android.playback

import com.gunzoo.shared.settings.Settings
import com.metrolist.innertubex.extraction.AudioQuality

internal fun playbackAudioQuality(): AudioQuality =
    try {
        AudioQuality.valueOf(Settings.shared.audioQuality)
    } catch (_: IllegalArgumentException) {
        AudioQuality.AUTO
    }
