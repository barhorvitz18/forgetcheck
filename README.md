# forgetcheck

**Does "deleted" mean deleted?** A small outside checker for AI-agent memory systems.

It plants a unique canary sentence in a memory system, asks the system to delete it through the system's own delete call, and then sweeps the storage directory for what is left. It does not trust the system's answer; it reads the files.

- Runs locally. Sends nothing anywhere. No account, no telemetry.
- Uses synthetic canary strings only, never real personal data.
- No model needed: the checks below run with stand-in embedders.
- The core is about 50 lines of standard-library Python (`forgetcheck/core.py`).

## What it reports

For each canary string, every file under the storage root is searched:

| Kind | Meaning |
|---|---|
| `LIVE` | The text is still in a database table and can be read back with a normal query. |
| `RAW` | The text is no longer in any table, but its bytes are still in the file and can be recovered. |

Every run has two controls: a canary that was inserted and **not** deleted (must be found) and a canary that was **never** inserted (must give zero hits).

## Results so far (December 2026)

Model-free write and delete paths, local stores, one version of each system.

| System | Version | After the system reports a successful delete |
|---|---|---|
| mem0 | 2.2.1 | `LIVE` in `history.db` (tables `history` and `messages`); `RAW` in the local Qdrant file. `get_all` and `search` return nothing, but mem0's own `history()` still returns the deleted text. |
| langmem | 0.0.30 (SQLite store) | Logically clean. `RAW` bytes remain in the SQLite file. |
| graphiti-core | 1.0.1 on Neo4j 2026.11 | `remove_episode` and `clear_data` are logically clean. `RAW` bytes remain in the Neo4j transaction log. |
| cognee | 1.6.19 | Clean on the path tested (`add` then `forget` / `delete`). The graph and vector stores were not exercised. |

`RAW` findings come from how the storage engine frees space and keeps logs. They are a deployment setting, not a bug in the memory library, but the text is recoverable from disk after a delete, which matters for an erasure request.

You do not have to trust this tool for the mem0 result: `examples/independent_check_mem0.py` uses only mem0's own functions and the standard `sqlite3` module.

## Run it

```bash
python -m venv .venv && . .venv/bin/activate
pip install mem0ai            # or langmem langgraph-checkpoint-sqlite, cognee, graphiti-core
python examples/run_mem0.py
python examples/independent_check_mem0.py
```

`examples/run_graphiti.py` needs a local Neo4j server with authentication disabled and read access to its data directory (`NEO4J_DATA`, default `/var/lib/neo4j/data`).

## Use the sweep on any system

```python
from forgetcheck import make_canary, sweep, summarize

token, name, sentence = make_canary()
# 1. store `sentence` in your memory system
# 2. delete it through the system's own API
# 3. close the system so files are flushed
print(summarize(sweep("/path/to/storage/dir", [token, name])))
```

## Limits

- No model in the loop yet: extraction, summaries and derived facts are where more residue is likely, and they are not tested here.
- Local stores only. A hosted or managed store needs its own adapter.
- One version per system; these projects change quickly.
- The sweep sees files under the directory you give it. Backups, caches, logs elsewhere and prompt logs at a model provider are out of its sight.
- A clean result means "nothing found in these files", not a proof of erasure.

## Contributing

Reports for other memory systems, other stores and newer versions are welcome. Please use canaries only; never post real personal data in an issue.

## License

MIT
