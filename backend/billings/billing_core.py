from __future__ import annotations
from datetime import date
from typing import Dict, Any, List
from elasticsearch import Elasticsearch
from billings.date_utils import parse_iso, month_range, overlap_days


def get_user_plans_for_period(
    es: Elasticsearch,
    user_id: str,
    period_start: date,
    period_end: date,
    index_name: str = "telecom-plan-history",
) -> List[Dict[str, Any]]:
    query = {
        "bool": {
            "must": [{"term": {"user_id": user_id}}],
            "filter": [
                {"range": {"valid_from": {"lte": period_end.isoformat()}}},
                {
                    "bool": {
                        "should": [
                            {"range": {"valid_to": {"gt": period_start.isoformat()}}},
                            {"bool": {"must_not": {"exists": {"field": "valid_to"}}}},
                        ],
                        "minimum_should_match": 1,
                    }
                },
            ],
        }
    }

    try:
        res = es.search(index=index_name, size=200, query=query, _source=True)
        hits = res.get("hits", {}).get("hits", []) or []

        plans = []
        for hit in hits:
            doc = hit.get("_source") or {}
            doc["plan_id"] = hit.get("_id")
            doc["valid_from"] = parse_iso(doc.get("valid_from")) or date.min
            doc["valid_to"] = parse_iso(doc.get("valid_to")) or date.max
            plans.append(doc)
        return plans
    except Exception as e:
        print(f"Error fetching plans from Elasticsearch: {e}")
        return []


def compute_charges_from_plans(
    plans: List[Dict[str, Any]],
    usage_by_service: Dict[str, float],
    period_start: date,
    period_end: date,
    days_in_month: int,
    debug: bool = False,
) -> Dict[str, Any]:
    out_services: Dict[str, Dict[str, Any]] = {}
    total_sum = 0.0
    total_extra_sum =0.0

    for doc in plans:
        valid_from = doc["valid_from"]
        valid_to = doc["valid_to"]
        
        odays = overlap_days(valid_from, valid_to, period_start, period_end)
        if odays <= 0:
            continue
        
        proration = odays / days_in_month

        bundle = doc.get("phone_bundle")
        if bundle:
            bundle_price_cents = bundle.get("price", 0.0)
            base_cost = (bundle_price_cents / 100.0) * proration
            total_sum += base_cost
            
            out_services.setdefault("phone_bundle", {"monthly_cost": 0.0, "extra_cost": 0.0})
            out_services["phone_bundle"]["monthly_cost"] += round(base_cost, 2)

            services: List[Dict[str, Any]] = bundle.get("services", []) or []
            for svc in services:
                stype = svc.get("service_type")
                if not stype:
                    continue
                
                usage = usage_by_service.get(stype, 0.0)
                limit = svc.get("limit", {}).get("available")
                overage_price_cents = svc.get("overage", {}).get("price_per_unit", 0.0)
                overage_price = overage_price_cents / 100.0
                extra_cost = 0.0

                if limit and limit > 0 and usage > limit:
                    extra_cost = (usage - limit) * overage_price
                
                if extra_cost > 0:
                    total_sum += extra_cost
                    total_extra_sum += extra_cost
                    out_services.setdefault(stype, {"monthly_cost": 0.0, "extra_cost": 0.0})
                    out_services[stype]["extra_cost"] += round(extra_cost, 2)

        net = doc.get("home_internet")
        if net:
            stype = "home_internet"
            base_cost_cents = net.get("price", 0.0)
            base_cost = (base_cost_cents / 100.0) * proration
            
            usage = usage_by_service.get(stype, 0.0)
            limit = net.get("limit", {}).get("available")
            overage_price_cents = net.get("overage", {}).get("price_per_unit", 0.0)
            overage_price = overage_price_cents / 100.0
            extra_cost = 0.0

            if limit and limit > 0 and usage > limit:
                extra_cost = (usage - limit) * overage_price
            
            total_cost = base_cost + extra_cost
            total_sum += total_cost
            total_extra_sum += extra_cost
            
            out_services.setdefault(stype, {"monthly_cost": 0.0, "extra_cost": 0.0})
            out_services[stype]["monthly_cost"] += round(base_cost, 2)
            out_services[stype]["extra_cost"] += round(extra_cost, 2)

        tv = doc.get("tv")
        if tv:
            stype = "tv"
            base_cost_cents = tv.get("price", 0.0)
            base_cost = (base_cost_cents / 100.0) * proration
            total_sum += base_cost
            
            out_services.setdefault(stype, {"monthly_cost": 0.0, "extra_cost": 0.0})
            out_services[stype]["monthly_cost"] += round(base_cost, 2)

        devices = doc.get("devices", []) or []
        if devices:
            stype = "devices"
            total_device_cost_cents = sum(d.get("additional_monthly", 0.0) for d in devices)
            base_cost = (total_device_cost_cents / 100.0) * proration
            total_sum += base_cost
            
            out_services.setdefault(stype, {"monthly_cost": 0.0, "extra_cost": 0.0})
            out_services[stype]["monthly_cost"] += round(base_cost, 2)

    return {"services": out_services, "total": round(total_sum, 2), "total_extra" : round(total_extra_sum,2)}


def calculate_monthly_charges(
    es: Elasticsearch,
    user_id: str,
    year: int,
    month: int,
    usage_by_service: Dict[str, float],
    index_name: str = "telecom-plan-history",
    debug: bool = True,
) -> Dict[str, Any]:
  
    period_start, period_end, days_in_month = month_range(year, month)

    plans = get_user_plans_for_period(
        es, user_id, period_start, period_end, index_name=index_name
    )


    if not plans:
        if debug:
            print(f"No plan docs for {user_id} in {year:04d}-{month:02d}.")
        return {
            "period": f"{year:04d}-{month:02d}",
            "user_id": user_id,
            "services": {},
            "total": 0.0,
            "total_extra": 0.0,
            "note": "No matching plan documents.",
        }

    result = compute_charges_from_plans(
        plans, usage_by_service, period_start, period_end, days_in_month, debug
    )

    return {
        "period": f"{year:04d}-{month:02d}",
        "user_id": user_id,
        "services": result["services"],
        "total_extra": result["total_extra"],
        "total": result["total"],
    }
    
