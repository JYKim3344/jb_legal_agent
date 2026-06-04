from __future__ import annotations

from typing import Optional, Union
from typing_extensions import TypedDict

from langgraph.graph import END, StateGraph

from finance_ai.agents import attorney, clarifier, editor, researcher
from finance_ai.schemas import (
    AttorneyOutput,
    ClarifierOutput,
    FinalReport,
    ResearcherOutput,
)


class PipelineState(TypedDict):
    query: str
    clarifier_output: Optional[ClarifierOutput]
    researcher_output: Optional[ResearcherOutput]
    attorney_output: Optional[AttorneyOutput]
    final_report: Optional[FinalReport]
    short_circuit_message: Optional[str]


def _node_clarifier(state: PipelineState) -> PipelineState:
    result = clarifier.run(state["query"])
    if isinstance(result, str):
        return {**state, "short_circuit_message": result}
    return {**state, "clarifier_output": result}


def _node_researcher(state: PipelineState) -> PipelineState:
    result = researcher.run(state["clarifier_output"])
    if isinstance(result, str):
        return {**state, "short_circuit_message": result}
    return {**state, "researcher_output": result}


def _node_attorney(state: PipelineState) -> PipelineState:
    result = attorney.run(state["clarifier_output"], state["researcher_output"])
    return {**state, "attorney_output": result}


def _node_editor(state: PipelineState) -> PipelineState:
    result = editor.run(state["attorney_output"])
    return {**state, "final_report": result}


def _gate(state: PipelineState) -> str:
    return "end" if state.get("short_circuit_message") else "continue"


def build_graph():
    graph = StateGraph(PipelineState)

    graph.add_node("clarifier", _node_clarifier)
    graph.add_node("researcher", _node_researcher)
    graph.add_node("attorney", _node_attorney)
    graph.add_node("editor", _node_editor)

    graph.set_entry_point("clarifier")
    graph.add_conditional_edges("clarifier", _gate, {"continue": "researcher", "end": END})
    graph.add_conditional_edges("researcher", _gate, {"continue": "attorney", "end": END})
    graph.add_edge("attorney", "editor")
    graph.add_edge("editor", END)

    return graph.compile()


def run(query: str) -> dict:
    app = build_graph()
    initial: PipelineState = {
        "query": query,
        "clarifier_output": None,
        "researcher_output": None,
        "attorney_output": None,
        "final_report": None,
        "short_circuit_message": None,
    }
    result = app.invoke(initial)

    if result.get("short_circuit_message"):
        return {"status": "short_circuit", "message": result["short_circuit_message"]}

    return {
        "status": "ok",
        "report": result["final_report"].markdown,
        "disclaimer_injected": result["final_report"].disclaimer_injected,
    }
