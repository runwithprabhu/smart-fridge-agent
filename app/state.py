from typing import TypedDict, Optional


class AgentState(TypedDict, total=False):
    user_query: str

    inventory_items: list[dict]          # from inventory tool
    recipe_candidates: list[dict]        # from recipe RAG tool
    timing_plan: Optional[str]           # from timing reasoning node
    reminder: Optional[dict]             # from reminder tool
    shopping_list: list[str]             # from shopping list tool

    guardrail_passed: bool
    guardrail_notes: Optional[str]

    final_response: Optional[str]
    trace: list[str]                     # ordered list of nodes visited, for debugging
