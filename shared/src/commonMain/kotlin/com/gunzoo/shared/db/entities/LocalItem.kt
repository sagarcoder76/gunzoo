/**
 * Metrolist Project (C) 2026
 * Licensed under GPL-3.0 | See git history for contributors
 * Modified for Gunzoo (C) 2026: rebranded, Android-only, third-party credentials externalised.
 */

package com.gunzoo.shared.db.entities

sealed class LocalItem {
    abstract val id: String
    abstract val title: String
    abstract val thumbnailUrl: String?
}
