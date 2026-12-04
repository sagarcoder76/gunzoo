package com.gunzoo.shared.utils

import kotlin.time.Clock

object GunzooClock {
    fun nowMs(): Long = Clock.System.now().toEpochMilliseconds()
}
