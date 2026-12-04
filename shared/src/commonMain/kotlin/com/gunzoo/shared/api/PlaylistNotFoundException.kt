package com.gunzoo.shared.api

class PlaylistNotFoundException(
    val playlistId: String,
) : Exception()
