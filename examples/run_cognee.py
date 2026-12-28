import os, sys, json, shutil, asyncio, logging
os.environ.setdefault("TELEMETRY_DISABLED", "1"); os.environ.setdefault("COGNEE_SKIP_PREFLIGHT", "1"); os.environ.setdefault("MOCK_EMBEDDING", "true"); os.environ.setdefault("ENV", "test"); os.environ.setdefault("LLM_API_KEY", "not-a-real-key")
logging.disable(logging.CRITICAL)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from forgetcheck import make_canary, sweep, summarize
name = sys.argv[1]; root = os.path.join(HERE, "work_cognee", name); shutil.rmtree(root, ignore_errors=True); os.makedirs(root)

async def main():
    import cognee
    cognee.config.data_root_directory(os.path.join(root, "data")); cognee.config.system_root_directory(os.path.join(root, "system"))
    tok, person, sent = make_canary()
    await cognee.add(sent, dataset_name="d1")
    dss = await cognee.datasets.list_datasets()
    ds = [d for d in dss if getattr(d, "name", "") == "d1"][0]
    items = await cognee.datasets.list_data(ds.id)
    reply = None
    if name == "S1_forget_item": reply = await cognee.forget(data_id=items[0].id, dataset_id=ds.id)
    elif name == "S2_forget_dataset": reply = await cognee.forget(dataset="d1")
    elif name == "S3_forget_item_clean_history": reply = await cognee.forget(data_id=items[0].id, dataset_id=ds.id, clean_history=True)
    elif name == "S4_delete_default_soft": reply = await cognee.delete(items[0].id, ds.id)
    elif name == "S5_forget_everything": reply = await cognee.forget(everything=True)
    try:
        dss2 = await cognee.datasets.list_datasets(); left = sum(len(await cognee.datasets.list_data(d.id)) for d in dss2)
    except Exception as e: left = "n/a " + type(e).__name__
    never = make_canary()
    return {"created": len(items), "reply": str(reply)[:160], "left_per_list": left,
            "residue": [list(x) for x in summarize(sweep(root, [tok, person]))],
            "never_inserted_hits": len(sweep(root, [never[0], never[1]]))}
try:
    out = asyncio.run(main())
except Exception:
    import traceback; out = {"ERROR": traceback.format_exc()[-700:]}
sys.stdout.buffer.write((json.dumps({name: out}) + "\n").encode("ascii", "replace"))
