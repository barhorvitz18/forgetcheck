import os, sys, json, asyncio, logging, traceback
from datetime import datetime, timezone
os.environ.setdefault("OPENAI_API_KEY", "not-a-real-key"); os.environ.setdefault("GRAPHITI_TELEMETRY_ENABLED", "false")
logging.disable(logging.CRITICAL)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from forgetcheck import make_canary, sweep, summarize
name = sys.argv[1]; STORE = os.environ.get("NEO4J_DATA", "/var/lib/neo4j/data"); DIM = 1024

async def live(drv, strings):
    q = ("MATCH (n) WHERE any(k IN keys(n) WHERE toString(n[k]) CONTAINS $s) RETURN labels(n) AS l, 'node' AS t "
         "UNION ALL MATCH ()-[r]->() WHERE any(k IN keys(r) WHERE toString(r[k]) CONTAINS $s) RETURN [type(r)] AS l, 'edge' AS t")
    out = []
    for s in strings:
        recs, _, _ = await drv.client.execute_query(q, s=s, database_="neo4j")
        out += [f"{r['t']}:{'/'.join(r['l'])}" for r in recs]
    return sorted(set(out))

async def main():
    from graphiti_core import Graphiti
    from graphiti_core.driver.neo4j_driver import Neo4jDriver
    from graphiti_core.nodes import EpisodicNode, EntityNode, EpisodeType
    from graphiti_core.edges import EntityEdge, EpisodicEdge
    from graphiti_core.utils.maintenance.graph_data_operations import clear_data
    drv = Neo4jDriver("bolt://localhost:7687", None, None)
    g = Graphiti(drv)
    await g.build_indices_and_constraints()
    tok, person, sent = make_canary(); gid = "g_" + tok.lower(); now = datetime.now(timezone.utc); emb = [0.01] * DIM
    a = EntityNode(name=person, group_id=gid, labels=["Entity"], summary=f"{person} shared a door code {tok}", name_embedding=emb)
    b = EntityNode(name="door code", group_id=gid, labels=["Entity"], summary="a door code", name_embedding=emb)
    ep = EpisodicNode(name="ep1", group_id=gid, source=EpisodeType.text, source_description="chat", content=sent, valid_at=now)
    e = EntityEdge(group_id=gid, source_node_uuid=a.uuid, target_node_uuid=b.uuid, created_at=now, name="TOLD", fact=sent, fact_embedding=emb, episodes=[ep.uuid], valid_at=now)
    ep.entity_edges = [e.uuid]
    for x in (a, b): await drv.entity_node_ops.save(drv, x)
    await drv.episode_node_ops.save(drv, ep)
    await drv.entity_edge_ops.save(drv, e)
    for n in (a, b): await drv.episodic_edge_ops.save(drv, EpisodicEdge(group_id=gid, source_node_uuid=ep.uuid, target_node_uuid=n.uuid, created_at=now))
    before = await live(drv, [tok, person])
    reply = "no delete"
    if name == "S1_remove_episode": reply = repr(await g.remove_episode(ep.uuid, gid))
    elif name == "S2_clear_group": reply = repr(await clear_data(drv, [gid]))
    elif name == "S3_episode_delete": reply = repr(await drv.episode_node_ops.delete(drv, ep))
    after = await live(drv, [tok, person])
    await drv.close()
    never = make_canary()
    return {"live_before": before, "reply": reply[:120], "live_after": after,
            "raw_files": [list(x) for x in summarize(sweep(STORE, [tok, person]))],
            "never_inserted_hits": len(sweep(STORE, [never[0], never[1]]))}
try: out = asyncio.run(main())
except Exception: out = {"ERROR": traceback.format_exc()[-1500:]}
sys.stdout.buffer.write((json.dumps({name: out}) + "\n").encode("ascii", "replace"))
