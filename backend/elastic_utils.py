from elasticsearch import Elasticsearch

ES_HOST = 'https://51.158.105.136:9200'
ES_USER = 'elastic'
ES_PASS = 'qE1S87CaI3yohcu3ieE0'


def get_elastic_client() -> Elasticsearch:
    client = Elasticsearch(ES_HOST,
                           basic_auth=(ES_USER, ES_PASS), verify_certs=False)
    return client
