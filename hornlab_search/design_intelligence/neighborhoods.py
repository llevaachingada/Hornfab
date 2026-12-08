"""DN2 conservative opt-in recipe cards. No approximate geometry suppression.

The bounded raw record check corroborates recorded recipe identity, not realized
geometry or acoustic equivalence. Different physical contexts remain inspectable.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re

from . import contracts as C
from ..explorer import query as Q

POLICY = "recorded-recipe-card-v1"
MAX_ARTIFACTS = 60
MAX_RECORD_BYTES = 128 * 1024
PAGE_SIZE = 20


def _digest(value):
    return hashlib.sha256(C.canon(value)).hexdigest()


def _record(root, row):
    """Read only the exact snapshot occurrence's small persisted recipe."""
    if row.get("physical_id_conflict") or row.get("exclusion") is not None:
        return None, "conflicting or unmeasured observation"
    try:
        runs=(root/"runs").resolve()
        key=Path(row["key"])
        parts=key.parts
        # Resolve the archive root once (it may live on a separate volume).
        # A redirected occurrence inside that root is not the selected recipe,
        # even when the other occurrence has the same design hash.
        if (key.is_absolute() or len(parts)<4 or parts[0]!="runs"
                or parts[-2]!="designs" or parts[-1]!=row["design_hash"]
                or any(part in (".","..") for part in parts)
                or Path(row["run"])!=key.parent.parent):
            return None,"invalid archived record path"
        expected=runs.joinpath(*parts[1:],"design.json")
        path=expected.resolve()
        if path!=expected or runs not in path.parents:
            return None,"invalid archived record path"
        with path.open("rb") as f:
            raw=f.read(MAX_RECORD_BYTES+1)
        if len(raw)>MAX_RECORD_BYTES:
            return None,"record exceeds byte cap"
        record=json.loads(raw)
        if (not isinstance(record,dict) or record.get("design_hash")!=row["design_hash"]
                or record.get("family")!=row.get("family") or not isinstance(record.get("params"),dict)):
            return None,"record identity differs or is incomplete"
        return hashlib.sha256(raw).hexdigest(), None
    except (OSError,ValueError,KeyError,TypeError):
        return None,"missing or invalid archived record"


def _context(row):
    features=row.get("features") or {}
    return {"tier":row.get("tier"),"physical_id":row.get("physical_id"),
            "response_digest":row.get("response_digest"),"metrics_sha256":row.get("metrics_sha256"),
            "convention":features.get("conv_key"),"distance_m":features.get("distance_m"),
            "source_motion":features.get("source_motion"),"grid":row.get("grid"),
            "solver_sha":row.get("solver_sha"),"conflict":bool(row.get("physical_id_conflict"))}


def neighborhoods(root,snap,params,*,members=False):
    root=Path(root).resolve()
    p=dict(params or {})
    def one(key,default=None):
        v=p.pop(key,default)
        if isinstance(v,(list,tuple)):
            if len(v)!=1:
                raise C.DIError("bad_value",key+" must occur once")
            v=v[0]
        return v
    def page_number(key):
        raw=one(key,"0")
        if not re.fullmatch("[0-9]{1,5}",str(raw)):
            raise C.DIError("bad_value","invalid "+key)
        return int(raw)
    if one("grouping","recorded_recipe")!="recorded_recipe":
        raise C.DIError("unsupported_route","approximate geometry neighborhoods are not calibrated")
    if one("show","ranked")!="ranked":
        raise C.DIError("bad_value","recipe cards require ranked observations")
    gen=one("gen")
    if gen!=snap.generation:
        raise C.DIError("bad_value","exact pinned generation required")
    group_filter=one("group_filter","all")
    if group_filter not in ("all","repeated"):
        raise C.DIError("bad_value","group_filter must be all or repeated")
    page=page_number("group_page") if not members else page_number("member_page")
    if members:
        group_id=one("group")
        grouping_hash=one("grouping_hash")
        for v in (group_id,grouping_hash):
            if not isinstance(v,str) or not re.fullmatch("[0-9a-f]{64}",v):
                raise C.DIError("bad_value","group and grouping_hash required")
    p["gen"]=gen
    p["page"],p["page_size"]="0","1"
    groups=[]
    checks=Counter()
    query_id=None
    def collect(q, ranked, sv):
        nonlocal query_id
        query_id=_digest({"policy":POLICY,"generation":gen,
                          "snapshot":snap.meta.get("content_identity"),"query":q})
        candidates=defaultdict(list)
        for i in ranked:
            row=snap.obs[int(i)]
            candidates[(row.get("family"),row.get("design_hash"))].append(int(i))
        verified={}
        remaining=MAX_ARTIFACTS
        for ids in candidates.values():
            if len(ids)<2:
                continue
            # Never select a subset of a repeated hash group due to the read cap.
            if len(ids)>remaining:
                checks["candidate rows beyond read cap"]+=len(ids)
                continue
            remaining-=len(ids)
            for i in ids:
                digest,reason=_record(root,snap.obs[i])
                if digest:
                    verified[i]=digest
                    checks["verified records"]+=1
                else:
                    checks[reason]+=1
        by={}
        for rank,i in enumerate(ranked):
            i=int(i); row=snap.obs[i]
            signature=(row.get("family"),row.get("design_hash"),verified[i]) if i in verified else ("singleton",row["key"])
            card=by.get(signature)
            if card is None:
                card={"items":[],"record_digest":verified.get(i)}
                by[signature]=card
                groups.append(card)
            card["items"].append((rank,i,float(sv[i])))
        for card in groups:
            card["group_id"]=_digest({"query":query_id,"record":card["record_digest"],
                         "members":[snap.obs[i]["key"] for _,i,_ in card["items"]]})
    response=Q.run_query(snap,p,_rank_consumer=collect)
    identity=_digest({"query":query_id,"groups":[g["group_id"] for g in groups],
                      "checks":dict(checks)})
    def public(item):
        rank,i,value=item
        row=snap.obs[i]
        return Q._row_public(row,{"rank":rank,"sort_value":value,"context":_context(row)})
    if members:
        if grouping_hash!=identity:
            raise C.DIError("bad_value","recipe-card selection changed; reload before browsing members")
        g=next((x for x in groups if x["group_id"]==group_id),None)
        if g is None:
            raise C.DIError("bad_value","unknown recipe card")
        n=len(g["items"])
        return {"schema":"horn-explorer-recipe-members-v1","grouping_hash":identity,
                "group_id":group_id,"generation":gen,"page":page,"page_size":PAGE_SIZE,
                "count":n,"has_more":(page+1)*PAGE_SIZE<n,
                "rows":[public(x) for x in g["items"][page*PAGE_SIZE:(page+1)*PAGE_SIZE]]}
    def card(g):
        items=g["items"]
        variants=Counter(_digest(_context(snap.obs[i])) for _,i,_ in items)
        return {"group_id":g["group_id"],"representative":public(items[0]),"count":len(items),
                "basis":"identical_recorded_recipe" if len(items)>1 else "singleton",
                "record_sha256":g["record_digest"],"n_recorded_contexts":len(variants),
                "tiers":dict(Counter(str(snap.obs[i].get("tier")) for _,i,_ in items))}
    ranked=response["counts"]["ranked"]
    assert sum(len(g["items"]) for g in groups)==ranked
    multi=sum(len(g["items"])>1 for g in groups)
    visible=groups if group_filter=="all" else [g for g in groups if len(g["items"])>1]
    return {"schema":"horn-explorer-recipe-cards-v1","generation":gen,
            "snapshot_content_identity":response["content_identity"],"query_hash":response["query_hash"],
            "grouping_hash":identity,"policy":POLICY,"status":"experimental",
            "counts":{"ranked":ranked,"cards":len(groups),"multi_recipe_cards":multi,
                      "additional_member_rows":ranked-len(groups),"singleton_cards":len(groups)-multi,
                      "unranked":response["counts"]["unranked_missing_sort_value"]},
            "record_checks":dict(checks),"artifact_cap":MAX_ARTIFACTS,
            "ranking":response["ranking"],"page":page,"page_size":PAGE_SIZE,
            "group_filter":group_filter,"visible_cards":len(visible),
            "has_more":(page+1)*PAGE_SIZE<len(visible),
            "rows":[card(g) for g in visible[page*PAGE_SIZE:(page+1)*PAGE_SIZE]],
            "note":"Opt-in recorded recipe navigation only. Matching archived design.json bytes are not proof of identical realized shape or acoustics. Every ranked observation is retained; open members to inspect physical contexts. Unchecked or differing records remain separate. No approximate collapse."}
