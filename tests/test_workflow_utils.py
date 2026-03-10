import unittest

from agent_app.workflow_utils import (
    citations_have_grounding,
    derive_citations_from_tool_trace,
    extract_file_path,
    merge_citations,
)


class WorkflowUtilsTest(unittest.TestCase):
    def test_extract_file_path(self):
        self.assertEqual(
            extract_file_path("请分析 test_documents/sample_text.txt 这个文件"),
            "test_documents/sample_text.txt",
        )
        self.assertIsNone(extract_file_path("请解释一下这个文档"))

    def test_derive_citations_and_merge(self):
        trace = [
            {
                "tool": "parse_document",
                "args": {"file_path": "/tmp/a.txt"},
                "output": "[路径] 完整路径: /tmp/a.txt\n[成功]",
            },
            {
                "tool": "ask_document",
                "args": {"file_path": "/tmp/a.txt", "chunk_id": "chunk-1"},
                "output": "ok",
            },
        ]
        derived = derive_citations_from_tool_trace("总结 /tmp/a.txt", trace)
        self.assertTrue(citations_have_grounding(derived))
        merged = merge_citations(
            [{"file_path": "/tmp/a.txt", "chunk_index": None, "chunk_id": None, "note": "manual"}],
            derived,
        )
        self.assertGreaterEqual(len(merged), 2)


if __name__ == "__main__":
    unittest.main()
