// Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
package io.github.elecloud9.deezai

import android.content.Intent
import android.graphics.Bitmap
import android.graphics.Color as AColor
import android.graphics.pdf.PdfRenderer
import android.os.Bundle
import android.os.ParcelFileDescriptor
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import kotlinx.coroutines.launch
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

private val Teal = Color(0xFF16606B)

class MainActivity : ComponentActivity() {
    private lateinit var repo: Repo
    private val shared = mutableStateOf<String?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        repo = Repo(applicationContext)
        handleShare(intent)
        setContent {
            val dark = isSystemInDarkTheme()
            MaterialTheme(colorScheme = if (dark) darkColorScheme(primary = Color(0xFF3FB4C2)) else lightColorScheme(primary = Teal)) {
                Surface(Modifier.fillMaxSize()) { App(repo, shared) }
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handleShare(intent)
    }

    /** Share › DeezAI from another app: keep the link, send it when DeezAI can be reached. */
    private fun handleShare(i: Intent?) {
        if (i?.action != Intent.ACTION_SEND) return
        val text = i.getStringExtra(Intent.EXTRA_TEXT) ?: return
        val link = Sync.firstLink(text) ?: run { Toast.makeText(this, "No web link came with that share.", Toast.LENGTH_LONG).show(); return }
        val title = (i.getStringExtra(Intent.EXTRA_SUBJECT) ?: text.replace(link, "")).trim().take(300)
        val lib = repo.load()
        repo.save(lib.copy(shares = lib.shares + Share(link, title)))
        repo.syncSoon()
        shared.value = "Saved. It goes to DeezAI at home the next time the phone can reach it."
    }
}

private sealed class Screen {
    object Blinds : Screen()
    object Settings : Screen()
    data class Read(val id: Long) : Screen()
}

@Composable
private fun App(repo: Repo, shared: MutableState<String?>) {
    var configured by remember { mutableStateOf(repo.configured()) }
    if (!configured) { Setup(repo) { configured = true; repo.schedule(); repo.syncSoon() }; return }
    var lib by remember { mutableStateOf(repo.load()) }
    var screen by remember { mutableStateOf<Screen>(Screen.Blinds) }
    var msg by remember { mutableStateOf(shared.value ?: "") }
    var busy by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()
    LaunchedEffect(shared.value) { shared.value?.let { msg = it; shared.value = null; lib = repo.load() } }
    fun sync() {
        if (busy) return
        if (repo.wifiOnly && !repo.onUnmeteredNetwork()) { msg = "Waiting for Wi-Fi (you chose Wi-Fi only in Settings)."; return }
        busy = true; msg = "Syncing with DeezAI at home…"
        scope.launch {
            msg = try { Syncer(repo).run() } catch (e: Exception) { e.message ?: "Could not reach DeezAI." }
            lib = repo.load(); busy = false
        }
    }
    LaunchedEffect(Unit) { sync() }
    fun act(p: Pending) { lib = Sync.applyLocally(lib, p); repo.save(lib); repo.syncSoon() }

    when (val s = screen) {
        is Screen.Blinds -> Blinds(lib, msg, busy, onSync = { sync() }, onSettings = { screen = Screen.Settings }, onOpen = { screen = Screen.Read(it) })
        is Screen.Settings -> { BackHandler { screen = Screen.Blinds }; Settings(repo, lib, onBack = { screen = Screen.Blinds }, onForget = { repo.forget(); configured = false }) }
        is Screen.Read -> {
            BackHandler { screen = Screen.Blinds }
            val item = lib.items[s.id]
            if (item == null) screen = Screen.Blinds
            else Reader(repo, item, onBack = { screen = Screen.Blinds }, onStatus = { st -> act(Pending("status", listOf(item.id), st)); screen = Screen.Blinds },
                onOpened = { if (item.status == "unread") act(Pending("status", listOf(item.id), "read")) })
        }
    }
}

@Composable
private fun Setup(repo: Repo, done: () -> Unit) {
    var address by remember { mutableStateOf(repo.address) }
    var token by remember { mutableStateOf("") }
    var http by remember { mutableStateOf(repo.allowHttp) }
    var msg by remember { mutableStateOf("") }
    val scope = rememberCoroutineScope()
    Column(Modifier.fillMaxSize().padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("DeezAI", fontSize = 28.sp, fontWeight = FontWeight.Bold)
        Text("Your Reading list on this phone. On your computer, open DeezAI › Reading list › Phone and tablet, choose “DeezAI app”, make a token and copy it here.")
        OutlinedTextField(address, { address = it }, label = { Text("DeezAI address, e.g. https://my-pi.local") }, singleLine = true,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri), modifier = Modifier.fillMaxWidth())
        OutlinedTextField(token, { token = it }, label = { Text("App token (starts dz_)") }, singleLine = true,
            visualTransformation = PasswordVisualTransformation(), modifier = Modifier.fillMaxWidth())
        Row(verticalAlignment = Alignment.CenterVertically) {
            Checkbox(http, { http = it }); Text("My DeezAI uses plain http on home Wi-Fi (a Windows computer)")
        }
        Button(onClick = {
            repo.address = address; repo.token = token; repo.allowHttp = http
            msg = "Checking…"
            scope.launch {
                try { Api(repo).json("/api/sync/list?since=9999999999"); msg = "Connected."; done() }
                catch (e: Exception) { msg = e.message ?: "Could not reach DeezAI."; repo.token = "" }
            }
        }, enabled = address.isNotBlank() && token.startsWith("dz_")) { Text("Connect") }
        if (msg.isNotBlank()) Text(msg)
        Text("Your phone needs to be on your home Wi-Fi, and to trust DeezAI's certificate (see docs/reading-list.md).", fontSize = 13.sp)
    }
}

private fun colour(hex: String): Color = try { Color(AColor.parseColor(hex)) } catch (e: Exception) { Color.Gray }

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun Blinds(lib: Library, msg: String, busy: Boolean, onSync: () -> Unit, onSettings: () -> Unit, onOpen: (Long) -> Unit) {
    var q by remember { mutableStateOf("") }
    val open = remember { mutableStateMapOf<Long, Boolean>() }
    val shown = Sync.search(lib, q)
    Column(Modifier.fillMaxSize()) {
        TopAppBar(title = { Text("Reading list · ${lib.unread()} unread") }, actions = {
            TextButton(onClick = onSync, enabled = !busy) { Text(if (busy) "Syncing…" else "Sync") }
            TextButton(onClick = onSettings) { Text("Settings") }
        })
        if (msg.isNotBlank()) Text(msg, Modifier.padding(horizontal = 16.dp), fontSize = 13.sp)
        OutlinedTextField(q, { q = it }, label = { Text("Search titles, notes and saved words") }, singleLine = true,
            modifier = Modifier.fillMaxWidth().padding(12.dp))
        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 40.dp)) {
            for (s in lib.topSlats()) {
                val mine = shown.filter { it.category == s.id }.sortedByDescending { it.added }
                val isOpen = open[s.id] ?: (mine.isNotEmpty())               // filled slats drop open, empty ones stay a thin bar
                item(key = "s${s.id}") {
                    Row(Modifier.fillMaxWidth().padding(vertical = 2.dp).background(colour(s.colour).copy(alpha = 0.14f))
                        .clickable { open[s.id] = !isOpen }.padding(start = 0.dp, end = 12.dp, top = if (mine.isEmpty()) 6.dp else 12.dp, bottom = if (mine.isEmpty()) 6.dp else 12.dp)
                        .semantics { contentDescription = "${s.name}, ${mine.count { it.status == "unread" }} unread. Tap to ${if (isOpen) "close" else "open"}" },
                        verticalAlignment = Alignment.CenterVertically) {
                        Box(Modifier.width(8.dp).height(24.dp).background(colour(s.colour)))
                        Spacer(Modifier.width(12.dp))
                        Text(s.name, fontWeight = if (mine.isEmpty()) FontWeight.Normal else FontWeight.Bold, modifier = Modifier.weight(1f))
                        val unread = mine.count { it.status == "unread" }
                        if (unread > 0) Text("$unread", color = Color.White, fontSize = 12.sp, modifier = Modifier.background(colour(s.colour)).padding(horizontal = 8.dp, vertical = 2.dp))
                        if (mine.isEmpty()) Text("empty", fontSize = 12.sp)
                    }
                }
                if (isOpen) items(mine, key = { "i${it.id}" }) { i -> ItemRow(i, colour(s.colour)) { onOpen(i.id) } }
            }
        }
    }
}

@Composable
private fun ItemRow(i: Item, c: Color, onOpen: () -> Unit) {
    Column(Modifier.fillMaxWidth().clickable(onClick = onOpen).padding(start = 28.dp, end = 16.dp, top = 8.dp, bottom = 8.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            if (i.status == "unread") Box(Modifier.size(8.dp).background(c))
            if (i.status == "unread") Spacer(Modifier.width(8.dp))
            Text(i.title, fontWeight = if (i.status == "unread") FontWeight.Bold else FontWeight.Normal, maxLines = 2, overflow = TextOverflow.Ellipsis)
        }
        val kind = when { i.kind == "pdf" -> "PDF${if (i.pages > 0) " · ${i.pages} pages" else ""}"; i.hasCopy -> "offline"; else -> "link only" }
        val st = mapOf("read" to " · read", "kept" to " · kept").getOrDefault(i.status, "")
        Text("${i.publisher.ifBlank { i.site }} · $kind$st", fontSize = 12.sp)
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun Reader(repo: Repo, item: Item, onBack: () -> Unit, onStatus: (String) -> Unit, onOpened: () -> Unit) {
    LaunchedEffect(item.id) { onOpened() }
    var size by remember { mutableStateOf(100) }
    Column(Modifier.fillMaxSize()) {
        TopAppBar(title = { Text(item.title, maxLines = 1, overflow = TextOverflow.Ellipsis) }, navigationIcon = { TextButton(onClick = onBack) { Text("‹ Blinds") } },
            actions = { if (item.kind != "pdf") { TextButton(onClick = { size = (size - 10).coerceAtLeast(70) }) { Text("A−") }; TextButton(onClick = { size = (size + 10).coerceAtMost(200) }) { Text("A+") } } })
        Box(Modifier.weight(1f)) {
            when {
                item.kind == "pdf" && repo.pdf(item.id).exists() -> PdfPages(repo, item.id)
                repo.article(item.id).exists() -> Article(repo, item, size)
                else -> Text("This one isn't on the phone yet. Sync at home to download it (link: ${item.originalUrl}).", Modifier.padding(16.dp))
            }
        }
        Row(Modifier.fillMaxWidth().padding(8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { onStatus("kept") }) { Text("Keep") }
            OutlinedButton(onClick = { onStatus("removed") }) { Text("Remove") }
            OutlinedButton(onClick = { onStatus("unread") }) { Text("Mark unread") }
        }
    }
}

@Composable
private fun Article(repo: Repo, item: Item, size: Int) {
    val saved = SimpleDateFormat("d MMMM yyyy", Locale.UK).format(Date((item.added * 1000).toLong()))
    val dark = isSystemInDarkTheme()
    val page = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src file:; style-src 'unsafe-inline'">
<style>body{font:${size}% Georgia,serif;line-height:1.65;margin:16px;color:${if (dark) "#E6EEEE" else "#1B2524"};background:${if (dark) "#0F1719" else "#FBFAF7"}}
img{max-width:100%;height:auto;border-radius:8px}h1{font-family:sans-serif;font-size:1.5em}.ref{font:13px sans-serif;border-left:3px solid #16606B;padding:4px 10px;margin:12px 0;opacity:.85}
a{color:#3FB4C2}</style></head><body><h1>${esc(item.title)}</h1><div class="ref">Reference: ${esc(Sync.reference(item, saved))}</div>
${repo.article(item.id).readText()}</body></html>"""
    AndroidView(factory = { ctx ->
        WebView(ctx).apply {
            // the saved copy was cleaned at home; here nothing in it may run or load anything from the internet
            settings.javaScriptEnabled = false
            settings.blockNetworkLoads = true
            settings.allowFileAccess = true
            settings.allowContentAccess = false
            settings.cacheMode = WebSettings.LOAD_NO_CACHE
            webViewClient = object : WebViewClient() {
                override fun shouldOverrideUrlLoading(view: WebView, request: android.webkit.WebResourceRequest): Boolean {
                    if (request.url.scheme in setOf("http", "https")) ctx.startActivity(Intent(Intent.ACTION_VIEW, request.url))
                    return true                                       // links open in the browser, never inside the reader
                }
            }
        }
    }, update = { it.loadDataWithBaseURL("file://" + repo.itemDir(item.id).absolutePath + "/", page, "text/html", "utf-8", null) },
        modifier = Modifier.fillMaxSize())
}

private fun esc(s: String) = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\"", "&quot;")

@Composable
private fun PdfPages(repo: Repo, id: Long) {
    val renderer = remember(id) { PdfRenderer(ParcelFileDescriptor.open(repo.pdf(id), ParcelFileDescriptor.MODE_READ_ONLY)) }
    DisposableEffect(id) { onDispose { renderer.close() } }
    var zoom by remember { mutableStateOf(1f) }
    Column {
        Row(Modifier.padding(horizontal = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            Text("${renderer.pageCount} pages", Modifier.weight(1f), fontSize = 13.sp)
            TextButton(onClick = { zoom = (zoom - 0.25f).coerceAtLeast(1f) }) { Text("−") }
            TextButton(onClick = { zoom = (zoom + 0.25f).coerceAtMost(3f) }) { Text("+") }
        }
        LazyColumn(Modifier.fillMaxSize()) {
            items((0 until renderer.pageCount).toList()) { n ->
                val bmp = remember(n, zoom) {
                    synchronized(renderer) {
                        renderer.openPage(n).use { p ->
                            val w = (1080 * zoom).toInt(); val h = (w.toFloat() * p.height / p.width).toInt()
                            Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888).also { it.eraseColor(AColor.WHITE); p.render(it, null, null, PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY) }
                        }
                    }
                }
                Image(bmp.asImageBitmap(), contentDescription = "Page ${n + 1}", modifier = Modifier.fillMaxWidth().padding(4.dp))
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun Settings(repo: Repo, lib: Library, onBack: () -> Unit, onForget: () -> Unit) {
    var wifi by remember { mutableStateOf(repo.wifiOnly) }
    var note by remember { mutableStateOf("") }
    val last = if (lib.lastSync > 0) SimpleDateFormat("d MMM HH:mm", Locale.UK).format(Date(lib.lastSync)) else "never"
    Column(Modifier.fillMaxSize()) {
        TopAppBar(title = { Text("Settings") }, navigationIcon = { TextButton(onClick = onBack) { Text("‹ Blinds") } })
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("DeezAI at home: ${repo.address.substringBefore("?")}")
            Text("Last synced: $last · ${lib.live().size} saved · ${repo.storageUsed() / 1024} KB on this phone")
            Row(verticalAlignment = Alignment.CenterVertically) {
                Switch(wifi, { wifi = it; repo.wifiOnly = it; repo.schedule() }); Spacer(Modifier.width(8.dp)); Text("Sync on Wi-Fi only")
            }
            OutlinedButton(onClick = { note = "Removed the files of ${repo.freeUp(6)} item(s) read or kept over 6 months ago. DeezAI at home still has them." }) {
                Text("Free up space on this phone")
            }
            OutlinedButton(onClick = onForget) { Text("Forget this DeezAI (removes the token and everything on the phone)") }
            if (note.isNotBlank()) Text(note)
            Text("Nothing here is sent anywhere except your own DeezAI. The app has no adverts, trackers or analytics.", fontSize = 13.sp)
        }
    }
}
