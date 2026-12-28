import os, sys, json, shutil, sqlite3
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from forgetcheck import make_canary, sweep, summarize
from langmem import create_manage_memory_tool
from langgraph.store.sqlite import SqliteStore

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work_langmem"); shutil.rmtree(BASE, ignore_errors=True)
out = {}
def scenario(name, steps):
    root = os.path.join(BASE, name); os.makedirs(root)
    con = sqlite3.connect(os.path.join(root, "store.db"), check_same_thread=False, isolation_level=None)
    st = SqliteStore(con); st.setup(); ns = ("memories", "u1")
    tool = create_manage_memory_tool(namespace=ns, store=st)
    tok, person, sent = make_canary(); tok2, person2, sent2 = make_canary("updated")
    replies = []
    replies.append(tool.invoke({"content": sent, "action": "create"}))
    key = st.search(ns)[0].key
    if "update" in steps: replies.append(tool.invoke({"content": sent2, "action": "update", "id": key}))
    if "delete" in steps: replies.append(tool.invoke({"action": "delete", "id": key}))
    left = len(st.search(ns)); con.close()
    out[name] = {"replies": [r.split(" ")[0] + " ..." for r in replies], "left_per_search": left,
                 "residue_first_text": [list(x) for x in summarize(sweep(root, [tok, person]))],
                 "residue_updated_text": [list(x) for x in summarize(sweep(root, [tok2, person2]))] if "update" in steps else None}
    return root
try:
    r0 = scenario("C1_inserted_not_deleted", [])
    n = make_canary(); out["C0_never_inserted"] = {"residue": [list(x) for x in summarize(sweep(r0, [n[0], n[1]]))]}
    scenario("S1_create_delete", ["delete"])
    scenario("S2_create_update_delete", ["update", "delete"])
    scenario("S3_create_update_keep", ["update"])
except Exception:
    import traceback; out["ERROR"] = traceback.format_exc()[-900:]
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "langmem_result.json"), "w"), indent=1)
sys.stdout.buffer.write(json.dumps(out, indent=1).encode("ascii", "replace"))
