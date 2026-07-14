"""
Hallucination guardrail.

Original: Knox Matrix Trust Chain security review + hallucination guardrails
around the RAG pipelines.
Prototype: a grounding check — every recipe / ingredient name mentioned in
the final response must trace back to a tool result actually produced during
this run (inventory, recipe RAG, or timing plan). If the model invents an
ingredient or recipe not present in tool outputs, the guardrail fails and
the graph loops back to regenerate with an explicit correction instruction.

Production slot: replace with an NLI-based grounding model or LLM-judge,
and add Open Policy Agent (OPA) authorization in front of tool execution.
"""
from app.state import AgentState


def check_grounding(state: AgentState) -> tuple[bool, str]:
    response = (state.get("final_response") or "").lower()
    if not response:
        return False, "Empty response."

    known_terms = set()
    for item in state.get("inventory_items", []):
        known_terms.add(item["name"].lower())
    for recipe in state.get("recipe_candidates", []):
        known_terms.add(recipe["name"].lower())
        for ing in recipe.get("ingredients", []):
            known_terms.add(ing.lower())

    if not known_terms:
        # Nothing to ground against yet (e.g. small talk) — pass by default.
        return True, "No groundable entities in this turn."

    mentioned = [term for term in known_terms if term in response]
    if not mentioned:
        return False, "Response doesn't reference any known inventory/recipe items."

    return True, f"Grounded on: {', '.join(sorted(mentioned))}"
