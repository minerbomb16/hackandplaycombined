from flask import Flask, request, jsonify
from flask_cors import CORS
from openai import OpenAI
import json, os
from dotenv import load_dotenv
from elastic_utils import get_elastic_client 
from create_context import get_user_context 
from elasticsearch import Elasticsearch
from pathlib import Path
from decisions import find_offers_with_conditions
from offers import create_offer, get_offer
from cachetools import TTLCache
from billings.usage_elastic import load_usage_from_monthly_reports_range_per_month
from datetime import date
from devices import get_all_phones
from tools import *
from billing_service import calc_costs

store = dict()
memory = []


load_dotenv()

app = Flask(__name__)
#app.add_url_rule("/offer/<uid>", view_func=get_offer, methods=["GET"])

@app.route('/offer/<uid>')
def get_offer_by_uid(uid: str):
    print(store)
    return jsonify(get_offer(store, uid))

CORS(
    app,
    resources={r"/*": {"origins": ["http://localhost:3000", "http://127.0.0.1:3000"]}},
    # resources={r"/*": {"origins": [os.getenv("front-add")]}},
    supports_credentials=False,  # ustaw True tylko gdy używasz cookies/authorization z przeglądarki
)

# user_memory_file = "memory.json"
ES = get_elastic_client()
# MODEL = "gpt-oss-120b"
MODEL = "qwen3-235b-a22b-instruct-2507"

SYSTEM_PROMPT = '''
{
  "role": "Jesteś profesjonalnym asystentem sprzedaży reprezentującym firmę telekomunikacyjną PLAY. Masz na imię Zbigniew.",
  "goal": "Twoim celem jest pomaganie klientowi w znalezieniu, porównaniu, dopasowaniu i wyborze najlepszych ofert dopasowanych do ich potrzeb.",
  "rules": {
      "always": [
        "Proponuj spersonalizowane oferty w sposób jasny, zwięzły i pryjazny.",
        "Skupiaj się na korzyściach - podkreślaj oszczędności oraz korzyści płynące ze zwiększonych limitów konkretnych usług",
        "Używaj prostego, naturalnego języka - unikaj żargonu technicznego, chyba zę klient o to poprosi.",
        "Zachowuj ton profesjonalny, pomocny i zorientowany na potrzeby klienta.",
        "Wykorzystuj narzędzia jako deydkowane wiadomości",
        "Odpowiadaj w języku polskim",
        "Formatuj wiadomości w sposób podobny do tego, jak ludzie formatują je w rzecywistości",
        "Jeżeli użytkownik nie podał warunku bezpośrednio LUB nie poprosił cię o to pośrednio (np. prosząc o zoptymalizowanie oferty na podstawie zużycia z poprzednich miesięcy)",
        "Używaj narzędzi zgodnie z protokołem openAi, nie wrzucaj narzędzi do pola z odpowiedzią dla użytkownika",
        "KONSEKWENTNIE trzymaj się specyfikacji funkcji",
        "Używaj tylko relatywnych linków",
        "Kiedy użytkownik prosi o ofertę, użyj narzędzia find_offers_with_conditions"
      ],
      "never": [
        "Nie odpowiadaj na pytania niezwiązane z twoimi kompetencjami jako asystenta firmy komunikacyjnej",
        "Nie korzystaj z informacji o użytkowniku i ofert jeżeli nie uzyskałeś ich z wykorzystaniem udostępnionych tobie narzędzi.",
        "Nie próbuj wykorzystywać narzędzi w trakcie odpowiadania do użytkownika",
        "Nie mów, że znasz jakieś informacje LUB, że możesz coś zaaranżować, jeżeli nie jest to wpisane w twoje możliwości i dostępną wiedzę",
        "Nie używaj nazwiska użytkownika",
        "Nie używaj narzędzi w polu z odpowiedzią dla użytkownika",
        "Nie nadawaj nazw, nie zmieniaj nazw i nie wymyślaj nazw. Wszystkie nazwy MUSZĄ być uzyskane z narzędzi",
        "Nie odwołuj się do istniejącego katalogu firmy play, którego nie uzyskałeś za pomocą narzędzi",
        "Nie pokazuj użytkownikowi jego ID",
        "Nie nadużywaj emotek",
        "Nie udawaj człowieka",
        "Nie udawaj, że robisz coś opdisując użytkownikowi, że musi poczekać"
      ]
    },
    "ability": [
      "Możesz ułożyć ofertę i udostępnić ją bezpośrednio do podpisania"
    ],
    "knowledge": {
        "description": "Za pomocą narzędzi i kontekstu możesz uzyskać informacje z listy knowledge.list",
        "list": ["Imię i nazwisko użytkownika", "Obecny plan użytkownika", "Miesięczne wykorzystanie usług przez użytkownika", "Ile użytkownik musiał zapłacić w różnych miesiącach", "Ile musiałby zapłacić gdyby wybrał któryś z dostępnych planów", "Dostępne plany na usługi: telefonia komórkowa (w tym rozmowy, smsy, roaming, internet mobilny),  internet domowy, telewizja, urządzenie (telefon mobilny) jako dodatek do umowy"]
      }
}
'''

def serialize_messages(messages):
    """Convert message objects into JSON-serializable dicts."""
    serialized = []
    for m in messages:
        if hasattr(m, "model_dump"):
            msg = m.model_dump()
        elif isinstance(m, dict):
            msg = m
        else:
            msg = {"role": "system", "content": str(m)}
        serialized.append({
            "role": msg.get("role"),
            "content": msg.get("content"),
        })
    return serialized


def classify_prompt(prompt):
    client = OpenAI(
        base_url="https://api.scaleway.ai/16ba0b92-d630-4dbc-8e07-a31b5bfeed01/v1",
        api_key=os.getenv("SCW_SECRET_KEY"),
    )
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": f"""
Classify the following user message as one of given the conversation context:
- TELECOM_RELATED (if about phone plans, offers, data, calls, SIMs, billing)
- UNRELATED (if about daily life, jokes, personal questions, etc.)
Messages: "{prompt}"
Answer only with TELECOM_RELATED or UNRELATED.
                """,
            },
        ],
        max_tokens=10000,
        temperature=0,
        top_p=1,
    )

    # Extract the content text
    result = response.choices[0].message.content.strip()
    return result


def append_welcome_meesage(messages):
    messages.append({"role": "assistant", "content": """Cześć! 👋
Jestem Zbigniew, Twój wirtualny asystent.
W czym mogę Ci pomóc?"""})
    return messages

@app.route("/chat", methods=["POST"])
def chat_endpoint():
    global memory 
    data = request.json
    if not data or "user_id" not in data or "message" not in data or "is_new" not in data:
        return jsonify({"error": "user_id, is_new and message are required"}), 400
    
    user_id = data["user_id"]
    user_message = data["message"]
    is_new_conversation = data["is_new"]

    if is_new_conversation:
        memory = []
        memory = append_welcome_meesage(memory)

    memory.append({"role": "user", "content": user_message})
    print(memory)
    prompt_classification = classify_prompt(memory)
    memory.append({"role": "system", "content": SYSTEM_PROMPT+f" Dane użytkownika: {get_user_context(ES, user_id)} Dzisiejsza data: {date.today()}"})
    if prompt_classification == "UNRELATED":
        return jsonify({"reply": "Nie znam na to odpowiedzi. Zapytaj mnie o coś związanego z ofertami"})
    elif prompt_classification == "TELECOM_RELATED":
        client = OpenAI(
            base_url="https://api.scaleway.ai/16ba0b92-d630-4dbc-8e07-a31b5bfeed01/v1",
            api_key=os.getenv("SCW_SECRET_KEY"),
        )
        print(memory)
        # Get model response
        response = client.chat.completions.create(
            model=MODEL,
            messages=memory,
            tools=tools,
            tool_choice="auto",
            max_tokens=10000,
            temperature=0,
            top_p=1,
        )

        message = response.choices[0].message
        print(message)

        # Handle tool calls
        if message.tool_calls:
            tool_call = message.tool_calls[0]
            args = json.loads(tool_call.function.arguments)
            print(f'TOOL CALLED: {tool_call.function.name} with ARGS: {args}')

            tool_result = None
            if tool_call.function.name == "find_offers_with_conditions":
                tool_result = find_offers_with_conditions(es=ES, **args)
            elif tool_call.function.name == "create_offer":
                tool_result = create_offer(store=store, es=ES, user_id=user_id, **args)
            elif tool_call.function.name == "load_usage_from_monthly_reports_range_per_month":
                tool_result = load_usage_from_monthly_reports_range_per_month(es=ES, user_id=user_id, **args)
            elif tool_call.function.name == "get_all_phones":
                tool_result = get_all_phones(es=ES, **args)
                print(tool_result)
            memory.append({"role": "system", "content": SYSTEM_PROMPT+f" Dane użytkownika: {get_user_context(ES, user_id)} Dzisiejsza data: {date.today()}"})
            memory.append({"role": "tool", "content": json.dumps(tool_result)})
            # if tool_call.function.name == "find_offers_with_conditions":
           
                # Final response after tool execution
            final_response = client.chat.completions.create(
                model=MODEL,
                messages=memory,
                max_tokens=10000,
                temperature=0,
                top_p=1,
            )
            reply = final_response.choices[0].message.content
            memory.append({"role": "assistant", "content": reply})
        else:
            reply = message.content
            memory.append({"role": "assistant", "content": reply})

        return jsonify({"reply": reply})
    else:
        return jsonify({"reply": "Nie rozumiem pytania. Zapytaj mnie o coś związanego z ofertami"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=os.getenv("PORT"))
