"""
LangGraph state machine implementing:

    inventory -> recipe RAG -> timing reasoning -> reminder -> shopping list
        -> guardrail check -> respond (or loop back once on guardrail failure)
"""
import logging
import re
from typing import Optional

from langgraph.graph import StateGraph, END

from app.state import AgentState
from app.llm_router import router, TaskType
from app.guardrails import check_grounding
from app.tools.inventory import check_inventory
from app.tools.recipe_rag import search_recipes
from app.tools.timing import reason_about_timing
from app.tools.reminders import create_reminder
from app.tools.shopping_list import update_shopping_list, missing_ingredients

logger = logging.getLogger("graph")

MAX_GUARDRAIL_RETRIES = 1


def _trace(state: AgentState, node: str) -> list[str]:
    return [*state.get("trace", []), node]


_TIME_PATTERN = re.compile(r'(\d{1,2})(?::(\d{2}))?\s*(am|pm|AM|PM)')


def _extract_target_time(user_query: str) -> Optional[str]:
    """Pull a natural-language target time (e.g. 'ready by 7pm') out of the
    user's message so the timing node can anchor its schedule to it, instead
    of always computing from 'now'."""
    match = _TIME_PATTERN.search(user_query)
    if not match:
        return None
    hour, minute, meridiem = match.groups()
    minute = minute or "00"
    return f"{int(hour)}:{minute} {meridiem.upper()}"


async def node_inventory(state: AgentState) -> AgentState:
    items = check_inventory()
    return {"inventory_items": items, "trace": _trace(state, "inventory")}


async def node_recipe_rag(state: AgentState) -> AgentState:
    candidates = search_recipes(state["user_query"], top_k=3)
    return {"recipe_candidates": candidates, "trace": _trace(state, "recipe_rag")}


async def node_timing(state: AgentState) -> AgentState:
    if not state.get("recipe_candidates"):
        return {"timing_plan": None, "trace": _trace(state, "timing_reasoning")}

    top_recipe = state["recipe_candidates"][0]
    target_time = _extract_target_time(state["user_query"])
    schedule = reason_about_timing(top_recipe, target_ready_time=target_time)

    llm_result = await router.generate(
        prompt=(
            f"Explain this cooking schedule in one friendly sentence for a kitchen "
            f"display: {schedule}"
        ),
        task_type=TaskType.REASONING,
        system="You are a concise kitchen assistant. One sentence only.",
    )

    return {
        "timing_plan": llm_result["text"],
        "trace": _trace(state, "timing_reasoning"),
    }


async def node_reminder(state: AgentState) -> AgentState:
    if not state.get("recipe_candidates"):
        return {"reminder": None, "trace": _trace(state, "reminder_step")}

    top_recipe = state["recipe_candidates"][0]
    reminder = create_reminder(
        message=f"Start cooking: {top_recipe['name']}",
        trigger_time=None,
    )
    return {"reminder": reminder, "trace": _trace(state, "reminder_step")}


async def node_shopping_list(state: AgentState) -> AgentState:
    if not state.get("recipe_candidates"):
        return {"shopping_list": [], "trace": _trace(state, "shopping_list_step")}

    top_recipe = state["recipe_candidates"][0]
    gaps = missing_ingredients(top_recipe["ingredients"], state.get("inventory_items", []))
    current_list = update_shopping_list(gaps)
    return {"shopping_list": current_list, "trace": _trace(state, "shopping_list_step")}


async def node_compose_response(state: AgentState) -> AgentState:
    top_recipe = state["recipe_candidates"][0] if state.get("recipe_candidates") else None

    prompt = (
        f"User asked: {state['user_query']}\n"
        f"Top recipe candidate: {top_recipe}\n"
        f"Timing plan: {state.get('timing_plan')}\n"
        f"Shopping list gaps: {state.get('shopping_list')}\n\n"
        "Write a short, friendly response for a kitchen display. Only reference "
        "the recipe and ingredients given above -- do not invent other dishes "
        "or ingredients."
    )
    if state.get("guardrail_notes") and not state.get("guardrail_passed", True):
        prompt += (
            f"\n\nNOTE: a previous draft failed grounding review ({state['guardrail_notes']}). "
            "Stay strictly within the recipe/ingredients listed above."
        )

    llm_result = await router.generate(
        prompt=prompt,
        task_type=TaskType.CHAT,
        system="You are a helpful, concise smart-fridge kitchen assistant.",
    )
    return {"final_response": llm_result["text"], "trace": _trace(state, "compose_response")}


async def node_guardrail(state: AgentState) -> AgentState:
    passed, notes = check_grounding(state)
    return {
        "guardrail_passed": passed,
        "guardrail_notes": notes,
        "trace": _trace(state, "guardrail_check"),
    }


def route_after_guardrail(state: AgentState) -> str:
    retries = state.get("trace", []).count("compose_response")
    if state.get("guardrail_passed") or retries > MAX_GUARDRAIL_RETRIES:
        return "end"
    return "retry"


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("inventory", node_inventory)
    graph.add_node("recipe_rag", node_recipe_rag)
    graph.add_node("timing_reasoning", node_timing)
    graph.add_node("reminder_step", node_reminder)
    graph.add_node("shopping_list_step", node_shopping_list)
    graph.add_node("compose_response", node_compose_response)
    graph.add_node("guardrail_check", node_guardrail)

    graph.set_entry_point("inventory")
    graph.add_edge("inventory", "recipe_rag")
    graph.add_edge("recipe_rag", "timing_reasoning")
    graph.add_edge("timing_reasoning", "reminder_step")
    graph.add_edge("reminder_step", "shopping_list_step")
    graph.add_edge("shopping_list_step", "compose_response")
    graph.add_edge("compose_response", "guardrail_check")

    graph.add_conditional_edges(
        "guardrail_check",
        route_after_guardrail,
        {"retry": "compose_response", "end": END},
    )

    return graph.compile()


compiled_graph = build_graph()
