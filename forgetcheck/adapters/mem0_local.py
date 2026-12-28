"""mem0 with local Qdrant + SQLite history, model replaced by a stand-in. No network."""
import os, json, logging
os.environ["MEM0_TELEMETRY"] = "False"
os.environ.setdefault("OPENAI_API_KEY", "not-a-real-key")
logging.disable(logging.CRITICAL)

class _Embed:
    def embed(self, text, memory_action=None): return [0.1] * 8
    def embed_batch(self, texts, memory_action=None): return [[0.1] * 8 for _ in texts]

class _Model:
    """Stand-in: 'derives' one memory sentence that keeps the canary token and name."""
    def __init__(self): self.derived = None
    def generate_response(self, *a, **k): return json.dumps({"memory": [{"text": self.derived}]})

def open_system(root):
    from mem0 import Memory
    m = Memory.from_config({"vector_store": {"provider": "qdrant", "config": {"path": os.path.join(root, "qdrant"), "collection_name": "fc",
                            "embedding_model_dims": 8, "on_disk": True}}, "history_db_path": os.path.join(root, "history.db")})
    m.embedding_model = _Embed(); m.llm = _Model()
    return m

def ids(result):
    r = result.get("results", result) if isinstance(result, dict) else result
    return [x["id"] for x in r if isinstance(x, dict) and x.get("id")]

def close(m):
    for obj in (getattr(m, "_entity_store", None), m.vector_store):
        c = getattr(obj, "client", None)
        try: c and c.close()
        except Exception: pass
    try: m.close()
    except Exception: pass
