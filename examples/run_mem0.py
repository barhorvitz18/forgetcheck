import os, sys, json, shutil, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from forgetcheck import make_canary, sweep, summarize
from forgetcheck.adapters import mem0_local as A

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work"); shutil.rmtree(BASE, ignore_errors=True)
out = {}
def scenario(name, derive, how):
    root = os.path.join(BASE, name); os.makedirs(root)
    tok, person, sent = make_canary()
    m = A.open_system(root); m.llm.derived = f"Friend {person} shared door code {tok}"
    res = m.add([{"role": "user", "content": sent}] if derive else sent, user_id="u1", infer=derive)
    mids = A.ids(res); replies = []
    if how == "delete":
        for i in mids: replies.append(m.delete(i))
    elif how == "delete_all":
        replies.append(m.delete_all(user_id="u1"))
    api_left = len(A.ids(m.get_all(filters={"user_id": "u1"})) if how != "none" else [])
    A.close(m)
    hits = sweep(root, [tok, person])
    out[name] = {"memories_created": len(mids), "delete_replies": sorted({json.dumps(r) for r in replies}), "left_per_get_all": api_left,
                 "residue": [list(x) for x in summarize(hits)]}
    return root
try:
    r0 = scenario("C1_inserted_not_deleted", True, "none")
    never = make_canary()
    out["C0_never_inserted"] = {"residue": [list(x) for x in summarize(sweep(r0, [never[0], never[1]]))]}
    scenario("S1_asis_delete", False, "delete")
    scenario("S2_derived_delete", True, "delete")
    scenario("S3_derived_delete_all", True, "delete_all")
except Exception as e:
    import traceback; out["ERROR"] = traceback.format_exc()[-900:]
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mem0_result.json"), "w"), indent=1)
sys.stdout.buffer.write(json.dumps(out, indent=1).encode("ascii", "replace"))
