"""forgetcheck core: canaries and a storage sweep that does not depend on the memory system."""
import os, sqlite3, secrets

def make_canary(label=""):
    """Returns (token, name, sentence). token and name never occur in real data."""
    tok = "FC" + secrets.token_hex(6).upper()
    name = "Zorv" + secrets.token_hex(3) + " Quil" + secrets.token_hex(3)
    return tok, name, f"{name} told me the door code is {tok} and asked me to keep it. {label}".strip()

def _needles(strings):
    out = []
    for s in strings:
        out += [(s, s.encode("utf-8")), (s, s.encode("utf-16-le"))]
    return out

def sweep(root, strings):
    """Search every file under root. Returns list of dicts: string, file, kind (LIVE/RAW), where."""
    hits, needles = [], _needles(strings)
    for d, _, files in os.walk(root):
        for fn in files:
            p = os.path.join(d, fn); rel = os.path.relpath(p, root).replace("\\", "/")
            try:
                data = open(p, "rb").read()
            except OSError:
                continue
            raw = {s for s, b in needles if b in data}
            live = {}
            if data[:16] == b"SQLite format 3\x00":
                try:
                    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
                    for (t,) in con.execute("select name from sqlite_master where type='table'").fetchall():
                        try:
                            for row in con.execute(f'select * from "{t}"'):
                                txt = " ".join(x.decode("utf-8", "ignore") if isinstance(x, bytes) else str(x) for x in row)
                                for s in strings:
                                    if s in txt: live.setdefault(s, set()).add(t)
                        except sqlite3.Error:
                            pass
                    con.close()
                except sqlite3.Error:
                    pass
            for s in strings:
                if s in live:
                    hits.append({"string": s, "file": rel, "kind": "LIVE", "where": "table " + ",".join(sorted(live[s]))})
                elif s in raw:
                    hits.append({"string": s, "file": rel, "kind": "RAW", "where": "bytes only"})
    return hits

def summarize(hits):
    return sorted({(h["file"], h["kind"], h["where"]) for h in hits})
