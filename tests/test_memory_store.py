import tempfile
import unittest
from pathlib import Path

from agent_app.memory_store import SqliteMemoryStore


class MemoryStoreTest(unittest.TestCase):
    def test_upsert_recent_search_and_clear(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "memory.sqlite3"
            store = SqliteMemoryStore(str(db_path))

            store.upsert("u1", "last_question", "hello", value_type="user_query", source="user_state")
            store.upsert("u1", "active_document", "test_documents/sample_text.txt", value_type="document_ref", source="user_state")
            store.upsert("u1", "last_answer_summary", "world", value_type="answer", source="agent_output")

            item = store.get("u1", "last_question")
            self.assertIsNotNone(item)
            assert item is not None
            self.assertEqual(item.value, "hello")
            self.assertEqual(item.value_type, "user_query")

            recent = store.recent("u1", limit=2)
            self.assertEqual(len(recent), 2)

            only_user_state = store.recent("u1", limit=10, source="user_state")
            self.assertEqual(len(only_user_state), 2)

            hits = store.search("u1", "sample_text")
            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0].key, "active_document")

            removed = store.clear_namespace("u1")
            self.assertEqual(removed, 3)
            self.assertEqual(store.recent("u1"), [])


if __name__ == "__main__":
    unittest.main()
