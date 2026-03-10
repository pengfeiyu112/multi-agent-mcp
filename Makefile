PYTHON ?= python3

.PHONY: server demo test

server:
	$(PYTHON) mcp_server.py

demo:
	$(PYTHON) -m agent_app.multi_agent_system "请解析并总结 test_documents/sample_text.txt" --print-trace

test:
	$(PYTHON) -m unittest tests.test_memory_store tests.test_workflow_utils
