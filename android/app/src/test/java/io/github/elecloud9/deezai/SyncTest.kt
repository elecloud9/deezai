// Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
package io.github.elecloud9.deezai

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class SyncTest {
    private fun item(id: Long, status: String = "unread", kind: String = "article", copy: Boolean = true, cat: Long = 1) =
        Item(id, "Story $id", "example.org", kind, cat, status, id.toDouble(), "Jo", "Example News", "", copy, 0, "words $id", "https://example.org/$id", "", 1.0)

    @Test fun mergeAddsChangesDropsDeletedAndListsDownloads() {
        val lib = Library(items = mapOf(1L to item(1), 2L to item(2)))
        val m = Sync.merge(lib, emptyList(), listOf(item(2, "read"), item(3, kind = "pdf", copy = false)), listOf(1L), 50.0) { it == 2L }
        assertEquals(setOf(2L, 3L), m.library.items.keys)
        assertEquals("read", m.library.items[2]!!.status)
        assertEquals(listOf(3L), m.download.map { it.id })        // 2 is already on the phone; 3 is a PDF to fetch
        assertEquals(listOf(1L), m.dropFiles)
        assertEquals(50.0, m.library.since, 0.0)
    }

    @Test fun removedItemsLoseTheirFiles() {
        val m = Sync.merge(Library(items = mapOf(4L to item(4))), emptyList(), listOf(item(4, "removed")), emptyList(), 1.0) { true }
        assertEquals(listOf(4L), m.dropFiles)
        assertTrue(m.download.isEmpty())
    }

    @Test fun readingOnThePhoneQueuesItForHome() {
        val lib = Sync.applyLocally(Library(items = mapOf(5L to item(5))), Pending("status", listOf(5L), "kept"))
        assertEquals("kept", lib.items[5]!!.status)
        assertEquals(1, lib.pending.size)
    }

    @Test fun searchAndSharedLinks() {
        val lib = Library(items = mapOf(6L to item(6), 7L to item(7, "removed")))
        assertEquals(listOf(6L), Sync.search(lib, "story").map { it.id })
        assertEquals("https://example.org/a?b=1", Sync.firstLink("Big news https://example.org/a?b=1)."))
        assertEquals(null, Sync.firstLink("no link here"))
    }

    @Test fun libraryRoundTripsThroughJson() {
        val lib = Library(items = mapOf(8L to item(8)), since = 12.5, pending = listOf(Pending("move", listOf(8L), "3")), shares = listOf(Share("https://example.org/x", "X")))
        val back = Json.load(Json.save(lib))
        assertEquals(lib.items, back.items)
        assertEquals(lib.pending, back.pending)
        assertEquals(lib.shares, back.shares)
        assertEquals(12.5, back.since, 0.0)
    }
}
