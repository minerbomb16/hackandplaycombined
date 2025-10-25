from __future__ import annotations
from typing import Dict, Any, Optional
from elasticsearch import Elasticsearch

def _aggregate_usage_from_hits(
    user_id: str,
    hits: list[dict],
    debug: bool = False,
) -> Dict[str, float]:
    usage: Dict[str, float] = {}
    
    for hit in hits:
        src = hit.get("_source") or {}
        
        if src.get("user_id") != user_id:
            continue
        
        
        for item in (src.get("services_used") or []):
            s_type = item.get("service_type")
            if not s_type:
                continue

            try:
                val = float(item.get("usage", 0.0) or 0.0)
            except (ValueError, TypeError):
                val = 0.0

            is_roaming = bool(item.get("roaming", False))
            
            key = None 
            
            if s_type == "voice":
                key = "roaming_voice" if is_roaming else "voice"
            elif s_type == "sms":
                key = "roaming_sms" if is_roaming else "sms"
            elif s_type == "mms":
                key = "roaming_mms" if is_roaming else "mms"
            elif s_type == "mobile_internet":
                key = "roaming_data" if is_roaming else "data"
            elif s_type in ("home_internet", "tv"): 
                key = s_type
            else:
                if debug:
                    print(f"[usage] Skipping unknown service_type: {s_type}")
                continue 

            if s_type == "tv":
                usage[key] = 1.0 if val > 0 else usage.get(key, 0.0)
            else:
                usage[key] = usage.get(key, 0.0) + val

    return usage

def load_usage_from_monthly_reports_range_per_month(
    es: Elasticsearch,
    user_id: str,
    from_year: int,
    from_month: int,
    to_year: int,
    to_month: int,
    index_name: str = "telecom-monthly-usage",
    debug: bool = True,
) -> Dict[str, Dict[str, float]]:
    start_ym = f"{from_year:04d}-{from_month:02d}"
    end_ym = f"{to_year:04d}-{to_month:02d}"

    if start_ym > end_ym:
        if debug:
            print(f"[usage] Error: Start date ({start_ym}) is after end date ({end_ym}).")
        return {}

    log_message = (
        f"user_id={user_id} range={start_ym} to {end_ym} in index '{index_name}'"
    )

    
    query_filter = {
        "bool": {
            "must": [
                {"term": {"user_id": user_id}},
                {
                    "range": {
                        "month": { 
                            "gte": start_ym, 
                            "lte": end_ym
                        }
                    }
                }
            ]
        }
    }
    
    aggs_body = {
        "months": {
            "date_histogram": {
                "field": "month",             
                "calendar_interval": "month", 
                "format": "yyyy-MM",         
                "min_doc_count": 1,
                "order": {"_key": "asc"}
            },
            "aggs": {
                "monthly_hits": {
                    "top_hits": {
                        "_source": True,
                        "size": 100 
                    }
                }
            }
        }
    }
    
    search_body = {
        "size": 0, 
        "query": query_filter,
        "aggs": aggs_body,
    }

    monthly_usage_data: Dict[str, Dict[str, float]] = {}
    
    try:
        resp = es.search(index=index_name, body=search_body)
        
        month_buckets = (
            resp.get("aggregations", {})
            .get("months", {})
            .get("buckets", [])
        )

        if not month_buckets:
            if debug:
                print(f"[usage] No monthly aggregation buckets found for {log_message}.")
            return {"ERROR:": f"No monthly aggregation buckets found for {log_message}."}

        for bucket in month_buckets:
            ym = str(bucket.get("key_as_string")) 
            
            hits_data = (
                bucket.get("monthly_hits", {})
                .get("hits", {})
                .get("hits", [])
            )
            
            if hits_data:
                aggregated_usage = _aggregate_usage_from_hits(user_id, hits_data, debug)
                
                if aggregated_usage:
                    monthly_usage_data[ym] = aggregated_usage
        if "tv" in monthly_usage_data:
            del monthly_usage_data["tv"]
        return monthly_usage_data

    except Exception as e:
        print(f"Error loading usage data from Elasticsearch: {e}")
        return {}
    

def load_usage_from_monthly_reports_range(
    es: Elasticsearch,
    user_id: str,
    from_year: int,
    from_month: int,
    to_year: int,
    to_month: int,
    index_name: str = "telecom-monthly-usage",
    debug: bool = True,
) -> Dict[str, float]:

    start_ym = f"{from_year:04d}-{from_month:02d}"
    end_ym = f"{to_year:04d}-{to_month:02d}"

    if start_ym > end_ym:
        if debug:
            print(f"[usage] Error: Start date ({start_ym}) is after end date ({end_ym}).")
        return {}

    log_message = (
        f"user_id={user_id} range={start_ym} to {end_ym} in index '{index_name}'"
    )

    def _hits(resp: Any) -> list[dict]:
        return (resp or {}).get("hits", {}).get("hits", []) or []

    q = {
        "bool": {
            "must": [
                {"term": {"user_id": user_id}},
                {
                    "range": {
                        "month": {
                            "gte": start_ym,
                            "lte": end_ym
                        }
                    }
                }
            ]
        }
    }
    
    try:
        search_size = 1000 

        resp = es.search(index=index_name, size=search_size, query=q, _source=True)
        hits = _hits(resp)

        if not hits:
            if debug:
                print(f"[usage] No hits for {log_message}.")
            return {}

        return _aggregate_usage_from_hits(user_id, hits, debug)

    except Exception as e:
        print(f"Error loading usage data from Elasticsearch: {e}")
        return {}
    

    