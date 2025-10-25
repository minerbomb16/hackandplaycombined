from elasticsearch import Elasticsearch
from elastic_utils import get_elastic_client
import elasticsearch


def get_user_context(es: Elasticsearch, customer_id: str):
    client = get_tcm_client(es, customer_id)
    current_plan = get_current_client_plan(es, customer_id)
    return {'client': dict(client), 'current_plan': dict(current_plan)}


def get_tcm_client(es: Elasticsearch, customer_id: str):
    try:
        telecom_client = es.get(index='telecom-users', id=customer_id)
        return telecom_client['_source']
    except elasticsearch.NotFoundError:
        return None


def get_current_client_plan(es: Elasticsearch, customer_id: str):
    body = {
        "size": 1,
        "sort": [{"valid_from": {"order": "desc"}}],
        "query": {
            "bool": {
                "filter": [
                    {"term": {"user_id": customer_id}},
                    {"range": {"valid_from": {"lte": "now"}}},
                ],
                "should": [
                    {"bool": {"must_not": {"exists": {"field": "valid_to"}}}},
                    {"range": {"valid_to": {"gt": "now"}}},
                ],
                "minimum_should_match": 1,
            }
        },
    }

    res = es.search(index='telecom-plan-history', body=body)
    hits = res.get('hits', {}).get('hits', [])
    return hits[0]['_source'] if hits else None


def main():
    es = get_elastic_client()
    print(get_user_context(es, 'C-EA122654'))


if __name__ == "__main__":
    main()
