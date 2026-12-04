package com.gunzoo.shared.utils

import com.gunzoo.shared.BuildConfig

/**
 * Crash reporting is offered only when the build was given its own Sentry
 * endpoint. This one predicate gates the consent page in onboarding, the privacy
 * toggle, the playback error reporter and Sentry initialisation, so a build
 * without a DSN hides the whole feature instead of reporting to a project it
 * does not own.
 */
fun isCrashReportingAvailable(appVersion: String = BuildConfig.APP_VERSION): Boolean =
    '+' !in appVersion && BuildConfig.SENTRY_DSN.isNotBlank()
