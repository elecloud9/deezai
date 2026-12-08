// Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
package io.github.elecloud9.deezai

import android.content.Context
import android.content.SharedPreferences
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.TimeUnit

/** Settings, the library and the downloaded files, all private to this app on this phone. */
class Repo(private val ctx: Context) {
    private val prefs: SharedPreferences by lazy {
        // the address and the app token are kept encrypted with a key held by Android's keystore
        val key = MasterKey.Builder(ctx).setKeyScheme(MasterKey.KeyScheme.AES256_GCM).build()
        EncryptedSharedPreferences.create(ctx, "deezai", key, EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
            EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM)
    }
    private val libFile get() = File(ctx.filesDir, "library.json")
    fun itemDir(id: Long) = File(ctx.filesDir, "items/$id")

    var address: String
        get() = prefs.getString("address", "") ?: ""
        set(v) = prefs.edit().putString("address", v.trim().trimEnd('/')).apply()
    var token: String
        get() = prefs.getString("token", "") ?: ""
        set(v) = prefs.edit().putString("token", v.trim()).apply()
    var allowHttp: Boolean
        get() = prefs.getBoolean("http", false)
        set(v) = prefs.edit().putBoolean("http", v).apply()
    var wifiOnly: Boolean
        get() = prefs.getBoolean("wifi", true)
        set(v) = prefs.edit().putBoolean("wifi", v).apply()

    fun configured() = address.isNotBlank() && token.isNotBlank()

    @Synchronized fun load(): Library = Json.load(if (libFile.exists()) libFile.readText() else null)
    @Synchronized fun save(lib: Library) {
        val tmp = File(ctx.filesDir, "library.json.tmp")
        tmp.writeText(Json.save(lib)); tmp.renameTo(libFile)
    }

    fun hasFile(id: Long): Boolean = File(itemDir(id), "article.html").exists() || File(itemDir(id), "manual.pdf").exists()
    fun article(id: Long) = File(itemDir(id), "article.html")
    fun pdf(id: Long) = File(itemDir(id), "manual.pdf")
    fun storageUsed(): Long = File(ctx.filesDir, "items").walkTopDown().filter { it.isFile }.sumOf { it.length() }

    fun forget() {
        prefs.edit().clear().apply()
        libFile.delete(); File(ctx.filesDir, "items").deleteRecursively()
        WorkManager.getInstance(ctx).cancelUniqueWork("sync")
    }

    /** Remove downloaded files of items read or kept more than `months` ago from this phone only (DeezAI keeps them). */
    fun freeUp(months: Int): Int {
        val cutoff = System.currentTimeMillis() / 1000.0 - months * 30 * 86400.0
        val lib = load()
        var n = 0
        lib.items.values.filter { it.status in setOf("read", "kept") && it.added < cutoff && hasFile(it.id) }.forEach { itemDir(it.id).deleteRecursively(); n++ }
        return n
    }

    fun onUnmeteredNetwork(): Boolean {
        val cm = ctx.getSystemService(ConnectivityManager::class.java) ?: return false
        val caps = cm.getNetworkCapabilities(cm.activeNetwork) ?: return false
        return caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED)
    }

    fun schedule() {
        val c = Constraints.Builder().setRequiredNetworkType(if (wifiOnly) NetworkType.UNMETERED else NetworkType.CONNECTED).build()
        WorkManager.getInstance(ctx).enqueueUniquePeriodicWork("sync", ExistingPeriodicWorkPolicy.UPDATE,
            PeriodicWorkRequestBuilder<SyncWorker>(4, TimeUnit.HOURS).setConstraints(c).build())
    }

    fun syncSoon() {
        WorkManager.getInstance(ctx).enqueue(OneTimeWorkRequestBuilder<SyncWorker>()
            .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()).build())
    }
}

/** Talking to DeezAI at home: only the address the user set, only with the app token. */
class Api(private val repo: Repo) {
    class Problem(message: String) : Exception(message)

    private fun url(path: String): URL {
        val base = repo.address
        if (!base.startsWith("https://") && !(repo.allowHttp && base.startsWith("http://")))
            throw Problem("Use your DeezAI's https:// address (or tick the plain http box for a Windows-hosted DeezAI at home).")
        val k = Regex("""[?&]k=([^&]+)""").find(base)?.groupValues?.get(1)       // the network key of a Windows-hosted DeezAI
        val root = base.substringBefore("?")
        val sep = if (path.contains("?")) "&" else "?"
        return URL(root + path + if (k != null) "${sep}k=$k" else "")
    }

    private fun open(path: String, method: String = "GET", body: String? = null): HttpURLConnection {
        val c = url(path).openConnection() as HttpURLConnection
        c.requestMethod = method; c.connectTimeout = 10_000; c.readTimeout = 30_000; c.instanceFollowRedirects = false
        c.setRequestProperty("Authorization", "Bearer ${repo.token}")
        c.setRequestProperty("User-Agent", "DeezAI-Android")
        if (body != null) {
            c.doOutput = true; c.setRequestProperty("Content-Type", "application/json")
            c.outputStream.use { it.write(body.toByteArray()) }
        }
        return c
    }

    private fun check(c: HttpURLConnection): HttpURLConnection {
        val code = c.responseCode
        if (code in 200..299) return c
        val msg = try { JSONObject(c.errorStream?.bufferedReader()?.readText() ?: "").optString("message") } catch (e: Exception) { "" }
        throw Problem(msg.ifBlank {
            when (code) { 401 -> "DeezAI didn't accept the app token. Make an app token on the Reading list page."
                403 -> "DeezAI refused the connection (wrong address, network key, or airplane mode is on)."
                429 -> "Too many requests; trying again later."
                else -> "DeezAI answered $code." }
        })
    }

    suspend fun json(path: String, method: String = "GET", body: String? = null): JSONObject = withContext(Dispatchers.IO) {
        val c = check(open(path, method, body)); try { JSONObject(c.inputStream.bufferedReader().readText()) } finally { c.disconnect() }
    }

    suspend fun bytes(path: String): Pair<ByteArray, String> = withContext(Dispatchers.IO) {
        val c = check(open(path)); try { c.inputStream.readBytes() to (c.contentType ?: "") } finally { c.disconnect() }
    }
}

/** One full sync: send what was done on the phone, fetch what changed at home, download saved copies and PDFs. */
class Syncer(private val repo: Repo, private val api: Api = Api(repo)) {
    suspend fun run(): String {
        if (!repo.configured()) return "Not set up yet."
        var lib = repo.load()
        // 1. what was read, kept, removed or moved on the phone
        val left = mutableListOf<Pending>()
        for (p in lib.pending) {
            try {
                if (p.kind == "status") api.json("/api/sync/status", "POST", JSONObject().put("ids", JSONArray(p.ids)).put("status", p.value).toString())
                else api.json("/api/sync/move", "POST", JSONObject().put("ids", JSONArray(p.ids)).put("category", p.value.toLongOrNull()).toString())
            } catch (e: Api.Problem) { left.add(p); throw e }
        }
        lib = lib.copy(pending = left); repo.save(lib)
        // 2. links shared into the app while away
        val unsent = mutableListOf<Share>()
        for (s in lib.shares) {
            try { api.json("/api/clip", "POST", JSONObject().put("url", s.url).put("title", s.title).put("copy", true).toString()) }
            catch (e: Api.Problem) { unsent.add(s) }
        }
        lib = lib.copy(shares = unsent); repo.save(lib)
        // 3. what changed at home
        val d = api.json("/api/sync/list?since=${lib.since}")
        val m = Sync.merge(lib, Json.slats(d.optJSONArray("slats")), Json.items(d.optJSONArray("items")), Json.ids(d.optJSONArray("deleted")),
            d.optDouble("now", lib.since)) { repo.hasFile(it) }
        m.dropFiles.forEach { repo.itemDir(it).deleteRecursively() }
        repo.save(m.library)
        // 4. saved copies and PDFs to read anywhere
        var got = 0
        for (i in m.download) {
            try { if (i.kind == "pdf") fetchPdf(i.id) else fetchArticle(i.id); got++ } catch (e: Api.Problem) { /* try again next time */ }
        }
        return "Up to date. ${m.library.live().size} saved, $got downloaded."
    }

    private suspend fun fetchPdf(id: Long) {
        val (b, _) = api.bytes("/api/sync/pdf?id=$id")
        val dir = repo.itemDir(id).apply { mkdirs() }
        File(dir, "manual.pdf.tmp").apply { writeBytes(b); renameTo(File(dir, "manual.pdf")) }
    }

    private suspend fun fetchArticle(id: Long) {
        val a = api.json("/api/sync/article?id=$id")
        var html = a.optString("html")
        val dir = repo.itemDir(id).apply { mkdirs() }
        val imgs = a.optJSONArray("images")
        for (n in 0 until (imgs?.length() ?: 0)) {
            if (!imgs!!.optBoolean(n)) continue
            try {
                val (b, type) = api.bytes("/api/sync/file?id=$id&n=$n")
                val ext = when { type.contains("png") -> "png"; type.contains("gif") -> "gif"; type.contains("webp") -> "webp"; type.contains("avif") -> "avif"; else -> "jpg" }
                File(dir, "img-$n.$ext").writeBytes(b)
                html = html.replace("<img data-dz=\"$n\"", "<img src=\"img-$n.$ext\"")
            } catch (e: Api.Problem) { /* the article still reads without this picture */ }
        }
        File(dir, "article.html").writeText(html)
    }
}

class SyncWorker(ctx: Context, params: WorkerParameters) : CoroutineWorker(ctx, params) {
    override suspend fun doWork(): Result = try { Syncer(Repo(applicationContext)).run(); Result.success() } catch (e: Exception) { Result.retry() }
}
