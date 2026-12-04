package com.gunzoo.android.ui.menu

import androidx.compose.runtime.Composable
import com.gunzoo.shared.db.MusicDatabase
import com.gunzoo.shared.model.YTItem
import com.gunzoo.shared.ui.menu.SpeedDialToggle
import org.koin.compose.koinInject
import com.gunzoo.shared.ui.menu.rememberSpeedDialToggle as rememberSharedSpeedDialToggle

@Composable
internal fun rememberSpeedDialToggle(item: YTItem): SpeedDialToggle = rememberSharedSpeedDialToggle(item, koinInject<MusicDatabase>())
