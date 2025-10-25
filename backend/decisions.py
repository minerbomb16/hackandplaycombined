from elasticsearch import Elasticsearch
from elastic_utils import get_elastic_client

SERVICE_TYPE_BUNDLE_INDEX = {
    "phone": "telecom-offers-phone",
    "tv":    "telecom-offers-tv",
    "home":  "telecom-offers-home",
}

PRICE_FIELD = {
    "phone": "bundle_price",
    "tv":    "price",
    "home":  "price",
}

ALLOWED_OPS = {"gt", "lt", "gte", "lte", "eq"}


def _range_or_term(field: str, op: str, value):
    if op not in ALLOWED_OPS:
        raise ValueError(f"Unsupported op {op!r}")
    if op == "eq":
        return {"term": {field: value}}
    return {"range": {field: {op: value}}}


def _nested_block_for_service(metric_name: str, metric_conditions: dict):
    inner_filters = [{"term": {"services.service_type": metric_name}}]
    for op, val in metric_conditions.items():
        inner_filters.append(_range_or_term("services.limit.available", op, val))
    return {
        "nested": {
            "path": "services",
            "query": {"bool": {"filter": inner_filters}}
        }
    }


def find_offers_with_conditions(es: Elasticsearch, conditions: dict):
    bundles = {}
    for service_type, sc in conditions.items():
        index = SERVICE_TYPE_BUNDLE_INDEX[service_type]
        sort_field = PRICE_FIELD[service_type]

        filter_clauses = []

        if service_type == "phone":
            # per-service nested blocks
            for metric, comp in sc.items():
                # skip if somehow nested top-level-only fields sneak in
                if metric in ("price", "bundle_price"):
                    continue
                filter_clauses.append(_nested_block_for_service(metric, comp))

        body = {
            "size": 10,
            "query": {
                "bool": {"filter": filter_clauses}} if filter_clauses else {"match_all": {}},
            "sort": [{sort_field: {"order": "asc"}}],
        }

        res = es.search(index=index, body=body)
        hits = res.get("hits", {}).get("hits", [])
        bundles[service_type] = hits[0]["_source"] if hits else None

    return bundles


if __name__ == "__main__":
    es = get_elastic_client()

    conds = {
        "phone": {
            "voice": {"gte": 100},
            "data":  {"gte": 5},
        },
        "home": {
            "speed_mbps": {"gte": 600},
            "price": {"lte": 7999}
        },
        "tv": {
            "channels": {"gte": 150},
            "price": {"lte": 6999},
            "netflix": {"eq": True}
        }
    }
    print(find_offers_with_conditions(es, conds))
