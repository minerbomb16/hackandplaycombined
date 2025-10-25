from elasticsearch import Elasticsearch


def get_all_phones(es: Elasticsearch, size: int = 1000):
    """Return up to `size` phone docs from telecom-offers-devices."""
    resp = es.search(
        index="telecom-offers-devices",
        size=size,
        query={"match_all": {}},
        _source=["offer_id","model","description","additional_monthly","min_phone_bundle"]
    )
    return [dict(h["_source"]) for h in resp["hits"]["hits"]]

if __name__ == '__main__':
    from elastic_utils import get_elastic_client
    es = get_elastic_client()
    phones = get_all_phones(es)   # returns up to 1000 docs
    print(phones)