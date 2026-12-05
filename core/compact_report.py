"""Lossless, scope-local Wizard observation report persistence codec."""
import copy
import json
import reset_plan as rp

MARKER="__dgx_compact_evidence__"
SCOPES=("ordinary","privileged","target_observations","privileged_target_observations")
FIELDS={"namespaces":dict,"containers":dict,"mapping.errors":list,
        "mapping.pid_observations":list,"mapping.pid_set_before":list,
        "mapping.pid_set_after":list,"mapping.pids_added":list,"mapping.pids_removed":list}

def serialized_size(doc):
    return len((json.dumps(doc,indent=2,sort_keys=True)+"\n").encode("utf-8"))

def is_compact(doc):
    return isinstance(doc,dict) and MARKER in doc

def strict_json(raw):
    def pairs(items):
        out={}
        for key,value in items:
            if key in out: raise ValueError("duplicate report JSON key")
            out[key]=value
        return out
    return json.loads(raw,object_pairs_hook=pairs)

def batch(doc):
    return (isinstance(doc,dict) and doc.get("authorization")=="BLOCKED"
            and doc.get("complete") is False and doc.get("scope")=="visible PID namespace"
            and isinstance(doc.get("targets"),list))

def scopes(doc):
    if batch(doc): yield "root",doc
    elif isinstance(doc,dict) and doc.get("authorization")=="BLOCKED" and doc.get("execution_plan") is False:
        if doc.get("kind")=="FIELD_EVIDENCE_REVIEW": keys=SCOPES[:2]
        elif doc.get("review_mode") in ("ple-only","keep-models","full"): keys=SCOPES[2:]
        else: keys=()
        for key in keys:
            if batch(doc.get(key)): yield key,doc[key]

def slots(doc):
    for i,row in enumerate(doc["targets"]):
        if not isinstance(row,dict) or not isinstance(row.get("evidence"),dict): continue
        e=row["evidence"]
        for field,typ in FIELDS.items():
            parent,key=(e.get("mapping"),field.split(".")[1]) if field.startswith("mapping.") else (e,field)
            if isinstance(parent,dict) and key in parent:
                yield i,field,parent,key,typ

def compact(doc):
    if is_compact(doc): raise ValueError("already compact report")
    body=json.loads(json.dumps(doc))
    tables={}
    for scope,group in scopes(body):
        groups={}
        for i,field,parent,key,typ in slots(group):
            value=parent[key]
            if type(value) is not typ: continue
            token=json.dumps(value,sort_keys=True,separators=(",",":"))
            groups.setdefault((field,token),[]).append((i,parent,key))
        table={}
        for (field,_),rows in groups.items():
            if len(rows)<2: continue
            ref=f"{scope}:{field}:{len(table)}"
            value=rows[0][1][rows[0][2]]
            table[ref]={"field":field,"value":value}
            for i,parent,key in rows:
                parent[key]={"$ref":ref}
        if table: tables[scope]=table
    if not tables: return doc
    out={MARKER:1,"document":body,"shared":tables,"logical_digest":rp.digest(doc)}
    if serialized_size(out)>=serialized_size(doc): return doc
    # Never persist a compact representation that this version cannot restore.
    if rp.digest(resolve(out))!=rp.digest(doc):
        raise ValueError("compact encoder round-trip mismatch")
    return out

def resolve(doc):
    if not is_compact(doc): return doc
    if set(doc)!={MARKER,"document","shared","logical_digest"} or type(doc[MARKER]) is not int or doc[MARKER]!=1:
        raise ValueError("unsupported compact report schema")
    body=copy.deepcopy(doc["document"])
    tables=doc["shared"]
    if not isinstance(tables,dict) or not tables or is_compact(body):
        raise ValueError("invalid compact report tables")
    groups=dict(scopes(body))
    if not set(tables)<=set(groups): raise ValueError("unknown compact scope")
    for scope,group in groups.items():
        table=tables.get(scope,{})
        if not isinstance(table,dict) or (scope in tables and not table):
            raise ValueError("invalid compact scope table")
        uses={}
        for i,field,parent,key,typ in slots(group):
            value=parent[key]
            if not isinstance(value,dict) or "$ref" not in value: continue
            ref=value["$ref"]
            prefix=f"{scope}:{field}:"
            if (set(value)!={"$ref"} or not isinstance(ref,str) or not ref.startswith(prefix)
                    or not ref[len(prefix):].isascii() or not ref[len(prefix):].isdecimal()):
                raise ValueError("invalid compact reference scope or field")
            item=table.get(ref)
            if not isinstance(item,dict) or set(item)!={"field","value"} or item["field"]!=field or type(item["value"]) is not typ:
                raise ValueError("missing or invalid compact reference")
            parent[key]=copy.deepcopy(item["value"])
            uses[ref]=uses.get(ref,0)+1
        if set(uses)!=set(table) or any(n<2 for n in uses.values()):
            raise ValueError("orphan or nonshared compact reference")
    if rp.digest(body)!=doc["logical_digest"]:
        raise ValueError("compact logical digest mismatch")
    return body
