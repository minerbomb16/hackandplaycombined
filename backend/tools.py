tools = [
    {
        "type": "function",
        "function": {
            "name": "find_offers_with_conditions",
            "description": (
                "Get the best offer for multiple services based on specified conditions. "
                "Supports service types: 'phone', 'home', 'tv'. Each service can have multiple "
                "metrics with comparison operators (gte, lte, gt, lt, eq). "
                "The function queries Elasticsearch indices for each service type and returns "
                "the top matching bundle sorted by price."
                "USe when cuser asks for offers"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "conditions": {
                        "type": "object",
                        "description": (
                            "Dictionary specifying the desired conditions for each service type. "
                            "Each metric uses one of the allowed operators: gt(greater than), gte(greater than or equal), lt(less than), lte(less than or equal), eq(equal). "
                            "Example:\n"
                            "{\n"
                            "  'phone': {\n"
                            "      'voice': {'gte': 100},\n"
                            "      'data': {'gte': 5}\n"
                            "  },\n"
                            "  'home': {\n"
                            "      'speed_mbps': {'gte': 600},\n"
                            "      'price': {'lte': 7999}\n"
                            "  },\n"
                            "  'tv': {\n"
                            "      'channels': {'gte': 150},\n"
                            "      'price': {'lte': 6999},\n"
                            "      'netflix': {'eq': True}\n"
                            "  }\n"
                            "}"
                        )
                    }
                },
                "required": ["conditions"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_offer",
            "description": (
                "Make a final confirmation of personalized offer"
                "Generate a unique link for a personalized created offer that combines multiple services. "
                "Takes Elasticsearch offer IDs and user information, creates an offer bundle, and returns "
                "a unique URL which when clicked immidieatly takes user to purchasing process"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "offers": {
                        "type": "object",
                        "description": (
                            "Dictionary mapping service types ('phone', 'home', 'tv', 'device') "
                            "to corresponding offer IDs in Elasticsearch. Example:\n"
                            "{ 'phone': 'abc123', 'tv': 'xyz789' }"
                        )
                    }
                },
                "required": ["offers"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "load_usage_from_monthly_reports_range_per_month",
            "description": (
                "Load detailed monthly usage statistics for a given user over a specified date range. "
                "Retrieves data such as minutes, SMS, data usage, and roaming consumption per month "
                "from the 'telecom-monthly-usage' Elasticsearch index. "
                "Useful for analyzing trends or calculating billing over time."
                "Use when user asks for their historical usage"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "from_year": {
                        "type": "integer",
                        "description": "Start year for the usage range (e.g. 2023)."
                    },
                    "from_month": {
                        "type": "integer",
                        "description": "Start month (1–12)."
                    },
                    "to_year": {
                        "type": "integer",
                        "description": "End year for the usage range (e.g. 2025)."
                    },
                    "to_month": {
                        "type": "integer",
                        "description": "End month (1–12)."
                    }
                },
                "required": ["from_year", "from_month", "to_year", "to_month"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_all_phones",
            "description": "Return up to `size` phone offers from the 'telecom-offers-devices' index.",
            "parameters": {
                "type": "object",
                "properties": {
                    "size": {
                        "type": "integer",
                        "description": "Maximum number of phone documents to return",
                        "default": 1000
                    }
                },
                "required": []
            }
        }
    }
]