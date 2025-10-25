from elastic_utils import get_elastic_client
import json
import uuid


def jprint(obj):
    """Pretty-print any dict/list as UTF-8 JSON."""
    print(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=False))


SERVICE_TYPE_BUNDLE_INDEX = {
    "phone": "telecom-offers-phone",
    "tv":    "telecom-offers-tv",
    "home":  "telecom-offers-home",
    'device': 'telecom-offers-devices'
}


BUNDLE_INDEX_SERVICE_TYPE = {
    "telecom-offers-phone": 'phone',
    "telecom-offers-tv": "tv",
    "telecom-offers-home": "home",
    'telecom-offers-devices': 'device'
}


def create_offer(es, store, user_id, offers):
    '''
        get elastic search offer ids and returns a single value,
        link to a web page that shows the offer and lets the user
        buy it

        offers is a dictionary indexed by bundle type and having offer id as a 
        value for each
    '''

    user = es.get(index='telecom-users', id=user_id)['_source']
    offer_docs = es.mget(docs=[
        {'_index': SERVICE_TYPE_BUNDLE_INDEX[service], '_id': id} for service, id in offers.items()
    ])

    
    uid = str(uuid.uuid4())
    store[uid] = {'user': user, 'offers': prepare_offers(offer_docs['docs'])}
    return f'/offer/{uid}'


def get_offer(store, uid):
    return store[uid] if uid in store else None

def prepare_offers(offer_docs):
    result = []
    for doc in offer_docs:
        new_doc = dict()
        new_doc['type'] = BUNDLE_INDEX_SERVICE_TYPE[doc['_index']]
        print(doc, '\n\n\n\n')
        new_doc['name'] = doc['_source']['name'] if 'name' in doc['_source'] else doc['_source']['model']
        
        prepare_doc(doc['_source'], new_doc, new_doc['type'])
        result.append(new_doc)

    return result


def prepare_doc(source, new_doc, service_type):
    if service_type == 'phone':
        prepare_phone(source, new_doc)
    elif service_type == 'home':
        prepare_home_internet(source, new_doc)
    elif service_type == 'tv':
        prepare_tv(source, new_doc)
    elif service_type == 'device':
        prepare_device(source, new_doc)


def prepare_home_internet(source, new_doc):
    new_doc['speed'] = source['speed_mbps']
    new_doc['limit'] = 'unlimited' if source['limit']['available'] == -1 else f'{source['limit']['available']}GB'
    new_doc['price'] = source['price']


def prepare_tv(source, new_doc):
    new_doc['channels'] = source['channels']
    new_doc['netflix'] = source['netflix']
    new_doc['price'] = source['price']


def prepare_phone(source, new_doc):
    new_doc['services'] = source['services']
    for service in new_doc['services']:
        if 'overage' in service:
            del service['overage']
    new_doc['price'] = source['bundle_price']


def prepare_device(source, new_doc):
    new_doc['name'] = source['model']
    new_doc['price'] = source['additional_monthly']


if __name__ == '__main__':
    es = get_elastic_client()
    res = create_offer(es, 'C-0E171827', {
        'phone': 'PB-SMART-S',
        'home': 'HI-F300',
        'tv': 'TV-START',
        'device': 'DEV-S24'
    })
    jprint(res)
