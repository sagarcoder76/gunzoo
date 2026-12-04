package com.gunzoo.android.playback

import com.gunzoo.shared.model.SongItem
import com.gunzoo.shared.playback.PlaybackErrorContext
import com.gunzoo.shared.youtube.playback.PlaybackResource

internal object PlaybackErrorReporter {
    fun setActivePlayback(
        song: SongItem,
        resource: PlaybackResource?,
    ) = Unit

    fun clearActivePlayback() = Unit

    fun report(
        error: Throwable,
        context: PlaybackErrorContext,
    ) = Unit
}
