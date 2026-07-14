"""
JSON Schema tool definitions, OpenAI/Anthropic function-calling style.
These describe the same tool surface an LLM would be given if it were doing
its own tool selection (task_type=TOOL_ROUTING in llm_router).
"""

TOOL_SCHEMAS = [
    {
        "name": "check_inventory",
        "description": "Look up current fridge/pantry inventory, optionally filtered by category.",
        "input_schema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "Optional category filter, e.g. 'produce', 'dairy', 'protein'.",
                }
            },
        },
    },
    {
        "name": "search_recipes",
        "description": "Semantic search over the recipe corpus given available ingredients or a query.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Natural language recipe query."},
                "top_k": {"type": "integer", "default": 3},
            },
            "required": ["query"],
        },
    },
    {
        "name": "reason_about_timing",
        "description": "Given a recipe and current time, produce a cook/prep timing plan.",
        "input_schema": {
            "type": "object",
            "properties": {
                "recipe_name": {"type": "string"},
                "target_ready_time": {"type": "string", "description": "e.g. '7:00 PM'"},
            },
            "required": ["recipe_name"],
        },
    },
    {
        "name": "create_reminder",
        "description": "Create a reminder tied to a cooking step or timing plan.",
        "input_schema": {
            "type": "object",
            "properties": {
                "message": {"type": "string"},
                "trigger_time": {"type": "string"},
            },
            "required": ["message"],
        },
    },
    {
        "name": "update_shopping_list",
        "description": "Add missing ingredients to the shopping list.",
        "input_schema": {
            "type": "object",
            "properties": {
                "items": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["items"],
        },
    },
    {
        "name": "control_device",
        "description": "Send a command to a connected appliance via the home automation hub.",
        "input_schema": {
            "type": "object",
            "properties": {
                "entity_id": {"type": "string"},
                "command": {"type": "string"},
            },
            "required": ["entity_id", "command"],
        },
    },
    {
        "name": "web_research",
        "description": "Run a web search for information not covered by internal RAG (e.g. a novel ingredient substitution).",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
]
