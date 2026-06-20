# Testing Strategy

Use Pytest with fakes/mocks for LLM, embeddings, ChromaDB, and web search.

## Demo Pipeline

`scripts/run_pipeline.py` is an end-to-end demo helper intended to be run against a local server. It is not used as a hermetic unit test because it exercises live HTTP routes and local runtime storage.

Sample input:

```text
tests/samples/sample_brd.md
```

Run:

```powershell
python scripts/run_pipeline.py --bundle-out demo_bundle.zip
```
