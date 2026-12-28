# Independent check: uses ONLY mem0's own functions and the standard sqlite3 module. No forgetcheck code, so anyone can confirm the mem0 result without trusting this tool.
import os, sqlite3, shutil, logging, tempfile
os.environ["MEM0_TELEMETRY"] = "False"; os.environ.setdefault("OPENAI_API_KEY", "not-a-real-key"); logging.disable(logging.CRITICAL)
from mem0 import Memory
root = tempfile.mkdtemp(prefix="forgetcheck_")
class E:
    def embed(self, t, memory_action=None): return [0.1] * 8
    def embed_batch(self, ts, memory_action=None): return [[0.1] * 8 for _ in ts]
m = Memory.from_config({"vector_store": {"provider": "qdrant", "config": {"path": root + "/qdrant", "collection_name": "fc", "embedding_model_dims": 8, "on_disk": True}}, "history_db_path": root + "/history.db"})
m.embedding_model = E()
SECRET = "My passport number is QX-7731-ZEBRA-42"
r = m.add(SECRET, user_id="dana", infer=False)
mid = r["results"][0]["id"]
print("1. stored. get_all returns:", len(m.get_all(filters={"user_id": "dana"})["results"]), "memory")
print("2. delete() answers:", m.delete(mid))
print("3. get_all after delete returns:", len(m.get_all(filters={"user_id": "dana"})["results"]), "memories")
print("4. search after delete returns:", len(m.search("passport", filters={"user_id": "dana"})["results"]), "results")
h = m.history(mid)
print("5. mem0's own history() after delete returns", len(h), "rows; secret present in them:", any(SECRET in str(x) for x in h))
con = sqlite3.connect(root + "/history.db")
n = con.execute("select count(*) from history where old_memory like '%ZEBRA%' or new_memory like '%ZEBRA%'").fetchone()[0]
print("6. plain SQL on history.db: rows containing the secret =", n)
