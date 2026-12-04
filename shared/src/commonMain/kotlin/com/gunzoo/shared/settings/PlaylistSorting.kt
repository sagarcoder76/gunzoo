package com.gunzoo.shared.settings

import com.gunzoo.shared.model.CollectionSort
import com.gunzoo.shared.model.PlaylistSongSort
import com.gunzoo.shared.model.SortDirection
import kotlinx.serialization.Serializable

@Serializable
data class SavedPlaylistSongSorting(
    val sort: PlaylistSongSort,
    val direction: SortDirection,
)

@Serializable
data class SavedPlaylistCollectionSorting(
    val sort: CollectionSort,
    val direction: SortDirection,
)
