// Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
package io.github.elecloud9.deezai

import org.json.JSONArray
import org.json.JSONObject

/** One slat (category) of the venetian blinds, as DeezAI at home has it. */
data class Slat(val id: Long, val name: String, val parentId: Long?, val position: Int, val colour: String)

/** One saved item: an article, a PDF manual, or just a link. */
data class Item(
    val id: Long, val title: String, val site: String, val kind: String, val category: Long?, val status: String,
    val added: Double, val author: String, val publisher: String, val note: String, val hasCopy: Boolean, val pages: Int,
    val excerpt: String, val originalUrl: String, val published: String, val updated: Double,
)

/** Something done on the phone that DeezAI at home still has to hear about. */
data class Pending(val kind: String, val ids: List<Long>, val value: String)

/** A link shared into the app while DeezAI could not be reached. */
data class Share(val url: String, val title: String)

/** Everything the app keeps (besides the downloaded files). */
data class Library(
    val slats: List<Slat> = emptyList(),
    val items: Map<Long, Item> = emptyMap(),
    val since: Double = 0.0,
    val lastSync: Long = 0L,
    val pending: List<Pending> = emptyList(),
    val shares: List<Share> = emptyList(),
) {
    fun topSlats(): List<Slat> = slats.filter { it.parentId == null }.sortedWith(compareBy({ it.position }, { it.id }))
    fun live(): List<Item> = items.values.filter { it.status != "removed" }
    fun unread(): Int = live().count { it.status == "unread" }
}

/** The result of merging one sync answer: the new library, and the items whose files must be fetched or dropped. */
data class Merge(val library: Library, val download: List<Item>, val dropFiles: List<Long>)

object Sync {
    /** Merge DeezAI's answer to /api/sync/list into the library. `haveFile(id)` says whether the phone already has the
     *  item's saved copy or PDF. Removed and deleted items lose their files on the phone. */
    fun merge(lib: Library, slats: List<Slat>, changed: List<Item>, deleted: List<Long>, now: Double, haveFile: (Long) -> Boolean): Merge {
        val items = lib.items.toMutableMap()
        val drop = mutableListOf<Long>()
        for (it in changed) {
            items[it.id] = it
            if (it.status == "removed") drop.add(it.id)
        }
        for (id in deleted) {
            items.remove(id)
            drop.add(id)
        }
        val download = items.values.filter { it.status != "removed" && (it.hasCopy || it.kind == "pdf") && !haveFile(it.id) }
        return Merge(lib.copy(slats = if (slats.isEmpty()) lib.slats else slats, items = items, since = now, lastSync = System.currentTimeMillis()),
            download.sortedByDescending { it.added }, drop.distinct())
    }

    /** What the phone shows straight away when the reader marks something, before DeezAI hears about it. */
    fun applyLocally(lib: Library, p: Pending): Library {
        val items = lib.items.toMutableMap()
        for (id in p.ids) {
            val i = items[id] ?: continue
            items[id] = when (p.kind) {
                "status" -> i.copy(status = p.value)
                "move" -> i.copy(category = p.value.toLongOrNull() ?: i.category)
                else -> i
            }
        }
        return lib.copy(items = items, pending = lib.pending + p)
    }

    /** Search across titles, sites, authors, notes and the saved words. */
    fun search(lib: Library, q: String): List<Item> {
        val words = q.lowercase().split(" ").filter { it.isNotBlank() }
        if (words.isEmpty()) return lib.live()
        return lib.live().filter { i ->
            val hay = "${i.title} ${i.site} ${i.author} ${i.publisher} ${i.note} ${i.excerpt}".lowercase()
            words.all { hay.contains(it) }
        }
    }

    /** The first web link in shared text (many apps put the headline first). */
    fun firstLink(text: String): String? =
        Regex("""https?://[^\s<>"']+""", RegexOption.IGNORE_CASE).find(text)?.value?.trimEnd(')', '.', ',', ';')

    /** A reference for citing it, OSCOLA style (as DeezAI's reader shows it). */
    fun reference(i: Item, savedOn: String): String {
        val who = if (i.author.isNotBlank()) "${i.author}, " else ""
        val pub = i.publisher.ifBlank { i.site }
        val date = i.published.take(10)
        return "$who‘${i.title}’ ($pub${if (date.isNotBlank()) ", $date" else ""}) <${i.originalUrl}> accessed $savedOn"
    }
}

/** Reading and writing DeezAI's JSON (org.json is part of Android). */
object Json {
    fun slats(a: JSONArray?): List<Slat> = (0 until (a?.length() ?: 0)).map { n ->
        val o = a!!.getJSONObject(n)
        Slat(o.getLong("id"), o.optString("name"), if (o.isNull("parent_id")) null else o.optLong("parent_id"), o.optInt("position"), o.optString("colour", "#9AA6A5"))
    }

    fun item(o: JSONObject) = Item(
        id = o.getLong("id"), title = o.optString("title"), site = o.optString("site"), kind = o.optString("kind", "link-only"),
        category = if (o.isNull("category")) null else o.optLong("category"), status = o.optString("status", "unread"),
        added = o.optDouble("added", 0.0), author = o.optString("author"), publisher = o.optString("publisher"),
        note = o.optString("note"), hasCopy = o.optBoolean("has_copy"), pages = o.optInt("pages"), excerpt = o.optString("excerpt"),
        originalUrl = o.optString("original_url"), published = o.optString("published"), updated = o.optDouble("updated", 0.0),
    )

    fun items(a: JSONArray?): List<Item> = (0 until (a?.length() ?: 0)).map { item(a!!.getJSONObject(it)) }
    fun ids(a: JSONArray?): List<Long> = (0 until (a?.length() ?: 0)).map { a!!.getLong(it) }

    fun save(lib: Library): String = JSONObject().apply {
        put("since", lib.since); put("lastSync", lib.lastSync)
        put("slats", JSONArray(lib.slats.map { JSONObject().put("id", it.id).put("name", it.name).put("parent_id", it.parentId ?: JSONObject.NULL).put("position", it.position).put("colour", it.colour) }))
        put("items", JSONArray(lib.items.values.map { i ->
            JSONObject().put("id", i.id).put("title", i.title).put("site", i.site).put("kind", i.kind).put("category", i.category ?: JSONObject.NULL)
                .put("status", i.status).put("added", i.added).put("author", i.author).put("publisher", i.publisher).put("note", i.note)
                .put("has_copy", i.hasCopy).put("pages", i.pages).put("excerpt", i.excerpt).put("original_url", i.originalUrl)
                .put("published", i.published).put("updated", i.updated)
        }))
        put("pending", JSONArray(lib.pending.map { JSONObject().put("kind", it.kind).put("ids", JSONArray(it.ids)).put("value", it.value) }))
        put("shares", JSONArray(lib.shares.map { JSONObject().put("url", it.url).put("title", it.title) }))
    }.toString()

    fun load(s: String?): Library {
        if (s.isNullOrBlank()) return Library()
        return try {
            val o = JSONObject(s)
            val pend = o.optJSONArray("pending")
            val sh = o.optJSONArray("shares")
            Library(
                slats = slats(o.optJSONArray("slats")),
                items = items(o.optJSONArray("items")).associateBy { it.id },
                since = o.optDouble("since", 0.0), lastSync = o.optLong("lastSync"),
                pending = (0 until (pend?.length() ?: 0)).map { val p = pend!!.getJSONObject(it); Pending(p.optString("kind"), ids(p.optJSONArray("ids")), p.optString("value")) },
                shares = (0 until (sh?.length() ?: 0)).map { val p = sh!!.getJSONObject(it); Share(p.optString("url"), p.optString("title")) },
            )
        } catch (e: Exception) {
            Library()
        }
    }
}
