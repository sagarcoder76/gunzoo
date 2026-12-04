package com.gunzoo.shared.backup

import com.gunzoo.shared.constants.ArtistNameAliasesJsonKey
import com.gunzoo.shared.settings.ArtistNameAliases
import com.gunzoo.shared.settings.PortableSetting
import com.gunzoo.shared.settings.PortableSettings
import com.gunzoo.shared.settings.SettingType
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json

fun PortableSettings?.withLegacyArtistNameAliases(serialized: String): PortableSettings {
    val aliases = ArtistNameAliases.deserialize(serialized)
    val settings = this ?: PortableSettings(entries = emptyList())
    return settings.copy(
        entries =
            settings.entries.filterNot { it.key == ArtistNameAliasesJsonKey } +
                PortableSetting(ArtistNameAliasesJsonKey, SettingType.STRING, Json.encodeToString(aliases)),
    )
}
