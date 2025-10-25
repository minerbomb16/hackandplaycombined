from typing import Any, Dict, List
from billings.billing_core import calculate_monthly_charges
from elastic_utils import get_elastic_client
from billings.usage_elastic import load_usage_from_monthly_reports_range_per_month


def calc_costs(customer_id: str, from_year: int, from_month: int, to_year: int, to_month : int) -> List[Dict[str, Any]]:
    es = get_elastic_client()
    
    monthly_usage_data = load_usage_from_monthly_reports_range_per_month(
        es=es,
        user_id=customer_id,
        from_year=from_year,
        from_month=from_month,
        to_year=to_year,
        to_month=to_month,
        index_name="telecom-monthly-usage",
        debug=False 
    )

    if not monthly_usage_data:
        print(f"No usage data found for {customer_id} from {from_year}-{from_month:02d} to {to_year}-{to_month:02d}")
        return []

    all_monthly_charges: List[Dict[str, Any]] = []

    sorted_months = sorted(monthly_usage_data.keys()) 

    for ym_str in sorted_months:
        usage = monthly_usage_data[ym_str]
        
        try:
            y, m = map(int, ym_str.split('-'))
            
            result = calculate_monthly_charges(
                es=es,
                user_id=customer_id,
                year=y,
                month=m,
                usage_by_service=usage, 
                index_name="telecom-plan-history",
                debug=False
            )
            
            all_monthly_charges.append(result)
            
        except Exception as e:
            print(f"Error calculating charges for {customer_id} in {ym_str}: {e}")
            all_monthly_charges.append({
                "period": ym_str,
                "user_id": customer_id,
                "error": str(e),
                "total": 0.0
            })

    return all_monthly_charges

def calculate_total_charges_summary(
    all_monthly_charges: List[Dict[str, Any]]
) -> Dict[str, float]:
    grand_total_cost = 0.0
    grand_total_extra_cost = 0.0
    
    for month_charge in all_monthly_charges:
        
        total_for_month = month_charge.get("total", 0.0)
        grand_total_cost += total_for_month
        
        total_extra_for_month = month_charge.get("total_extra", 0.0)
        grand_total_extra_cost += total_extra_for_month

    grand_total_base_cost = grand_total_cost - grand_total_extra_cost
    
    return {
        "grand_total_cost": round(grand_total_cost, 2),
        "grand_total_extra_cost": round(grand_total_extra_cost, 2),
        "grand_total_base_cost": round(grand_total_base_cost, 2)
    }


if __name__ == "__main__":
    cost_per_month = calc_costs("C-24M-001",2024,10,2025,10);
    print(cost_per_month)
    grand_total_cost = calculate_total_charges_summary(cost_per_month);
    print(grand_total_cost)
   