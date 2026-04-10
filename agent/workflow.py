"""LangGraph-powered conversational workflow for social-to-lead automation."""

from __future__ import annotations

from typing import Any, Dict, List, TypedDict

from langgraph.graph import END, StateGraph

from agent.intent_classifier import Intent, IntentClassifier
from config.providers import build_llm_client
from config.settings import AppConfig
from memory.conversation_memory import AgentMemory
from rag.pipeline import RAGPipeline
from tools.lead_capture import LeadCaptureTool
from utils.validators import extract_lead_fields


class AgentGraphState(TypedDict, total=False):
    """Graph state for processing one conversation turn."""

    user_input: str
    intent: str
    response: str
    context_docs: List[Dict[str, Any]]
    tool_called: bool


class SocialLeadAgent:
    """Main agent orchestrator that combines intent, RAG, memory, and tools."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.llm = build_llm_client(config)
        self.memory = AgentMemory(max_turns=config.max_memory_turns)
        self.classifier = IntentClassifier(self.llm)
        self.rag_pipeline = RAGPipeline(config.knowledge_base_path, self.llm)
        self.lead_tool = LeadCaptureTool()
        self.graph = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(AgentGraphState)
        workflow.add_node("classify_intent", self._classify_intent_node)
        workflow.add_node("handle_greeting", self._handle_greeting_node)
        workflow.add_node("handle_inquiry", self._handle_inquiry_node)
        workflow.add_node("handle_high_intent", self._handle_high_intent_node)

        workflow.set_entry_point("classify_intent")

        workflow.add_conditional_edges(
            "classify_intent",
            self._route_by_intent,
            {
                "greeting": "handle_greeting",
                "product_inquiry": "handle_inquiry",
                "high_intent_lead": "handle_high_intent",
            },
        )

        workflow.add_edge("handle_greeting", END)
        workflow.add_edge("handle_inquiry", END)
        workflow.add_edge("handle_high_intent", END)

        return workflow.compile()

    def process_turn(self, user_input: str) -> str:
        """Process a single user turn and return assistant response."""
        self.memory.add_turn(role="user", content=user_input)

        state: AgentGraphState = {
            "user_input": user_input,
            "tool_called": False,
        }

        result = self.graph.invoke(state)
        response = result.get("response", "I am here to help.")
        self.memory.add_turn(role="assistant", content=response)
        return response

    def _classify_intent_node(self, state: AgentGraphState) -> AgentGraphState:
        user_input = state["user_input"]

        lead_in_progress = self.memory.is_lead_collection_in_progress()
        if lead_in_progress:
            intent_value = Intent.HIGH_INTENT_LEAD.value
        else:
            summary = self.memory.history_as_text(limit=4)
            result = self.classifier.classify(user_input, summary)
            intent_value = result.intent.value

        self.memory.current_intent = intent_value
        return {**state, "intent": intent_value}

    @staticmethod
    def _route_by_intent(state: AgentGraphState) -> str:
        return state.get("intent", Intent.PRODUCT_INQUIRY.value)

    def _handle_greeting_node(self, state: AgentGraphState) -> AgentGraphState:
        response = (
            "Hey! I can help with product info, pricing details, and onboarding. "
            "What would you like to know today?"
        )
        return {**state, "response": response}

    def _handle_inquiry_node(self, state: AgentGraphState) -> AgentGraphState:
        answer, docs = self.rag_pipeline.answer_query(state["user_input"])
        return {**state, "response": answer, "context_docs": docs}

    def _handle_high_intent_node(self, state: AgentGraphState) -> AgentGraphState:
        user_input = state["user_input"]
        extracted = extract_lead_fields(user_input)
        self.memory.update_lead_fields(extracted)

        if self.memory.is_lead_ready() and not self.memory.lead_captured:
            lead = self.memory.lead_fields
            capture_result = self.lead_tool.execute(
                name=lead["name"],
                email=lead["email"],
                platform=lead["platform"],
            )
            self.memory.lead_captured = True
            response = (
                "Perfect — I have captured your lead details successfully. "
                f"Reference ID: {capture_result['lead_id']}. "
                "Our team will reach out shortly."
            )
            return {**state, "response": response, "tool_called": True}

        missing = self.memory.missing_fields()
        missing_display = ", ".join(missing)
        response = (
            "Great, I can connect you with sales. "
            f"Please share your {missing_display} so I can complete the lead capture."
        )
        return {**state, "response": response}
