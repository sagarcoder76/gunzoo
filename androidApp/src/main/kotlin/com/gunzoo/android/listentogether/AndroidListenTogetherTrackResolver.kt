package com.gunzoo.android.listentogether

import com.gunzoo.shared.listentogether.ListenTogetherTrackResolver
import com.gunzoo.shared.listentogether.toSongItem
import com.gunzoo.shared.model.SongItem

internal fun androidListenTogetherTrackResolver(
    metadata: suspend (String) -> SongItem?,
    fallbackArtist: suspend () -> String,
): ListenTogetherTrackResolver =
    ListenTogetherTrackResolver { track ->
        metadata(track.id) ?: track.toSongItem(
            fallbackArtist = fallbackArtist(),
            omitNonPositiveDuration = true,
        )
    }
