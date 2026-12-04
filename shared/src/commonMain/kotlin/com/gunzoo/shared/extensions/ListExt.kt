/**
 * Metrolist Project (C) 2026
 * Licensed under GPL-3.0 | See git history for contributors
 * Modified for Gunzoo (C) 2026: rebranded, Android-only, third-party credentials externalised.
 */

package com.gunzoo.shared.extensions

fun <T> List<T>.reversed(reversed: Boolean) = if (reversed) asReversed() else this
