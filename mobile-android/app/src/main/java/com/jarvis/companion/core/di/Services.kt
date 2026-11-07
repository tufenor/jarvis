package com.jarvis.companion.core.di

import android.content.Context
import com.jarvis.companion.data.auth.AuthRepository
import com.jarvis.companion.data.network.HttpClientFactory
import com.jarvis.companion.data.network.JarvisApi
import com.jarvis.companion.data.network.PersistentCookieJar
import com.jarvis.companion.data.network.ServerDiscovery
import com.jarvis.companion.data.network.StateChannel
import com.jarvis.companion.data.presence.PresenceReporter
import com.jarvis.companion.data.settings.SettingsStore

/**
 * Service locator leve. Hilt seria exagero para um app de poucas telas e
 * dificulta o build sem internet. Tudo que precisa viver pelo processo
 * mora aqui, construído uma única vez.
 */
class Services internal constructor(
    val settings: SettingsStore,
    val cookies: PersistentCookieJar,
    val api: JarvisApi,
    val auth: AuthRepository,
    val channel: StateChannel,
    val presence: PresenceReporter,
    val discovery: ServerDiscovery,
) {
    companion object {
        fun build(context: Context): Services {
            val app = context.applicationContext
            val settings = SettingsStore.create(app)
            val cookies = PersistentCookieJar(settings)
            val client = HttpClientFactory.create(cookies)
            val api = JarvisApi(client, settings)
            val auth = AuthRepository(api, settings, cookies)
            val channel = StateChannel(client, settings)
            val presence = PresenceReporter(app, api, settings)
            val discovery = ServerDiscovery(client)
            return Services(settings, cookies, api, auth, channel, presence, discovery)
        }
    }
}
