package com.gunzoo.shared.listentogether.network

import com.gunzoo.listentogether.codec.MessageCodec

internal actual fun createListenTogetherMessageCodec(): ListenTogetherMessageCodec = MessageCodec()
