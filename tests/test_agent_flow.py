"""Integration-style tests for agent conversation flow."""

from pathlib import Path

from agent.workflow import SocialLeadAgent
from config.settings import AppConfig
from tools.lead_capture import LeadCaptureTool


def _build_agent() -> SocialLeadAgent:
    test_lead_store = Path(__file__).resolve().parent.parent / "data" / "captured_leads_test.json"
    if test_lead_store.exists():
        test_lead_store.unlink()

    agent = SocialLeadAgent(
        AppConfig(
            provider="mock",
            model_name="mock-model-v1",
            knowledge_base_path=str(
                (__import__("pathlib").Path(__file__).resolve().parent.parent / "data" / "knowledge_base.json")
            ),
            max_memory_turns=6,
        )
    )
    agent.lead_tool = LeadCaptureTool(str(test_lead_store))
    return agent


def _build_persistent_agent_pair() -> tuple[SocialLeadAgent, SocialLeadAgent]:
    test_lead_store = Path(__file__).resolve().parent.parent / "data" / "captured_leads_test.json"
    if test_lead_store.exists():
        test_lead_store.unlink()

    config = AppConfig(
        provider="mock",
        model_name="mock-model-v1",
        knowledge_base_path=str(
            (__import__("pathlib").Path(__file__).resolve().parent.parent / "data" / "knowledge_base.json")
        ),
        max_memory_turns=6,
    )

    first = SocialLeadAgent(config)
    first.lead_tool = LeadCaptureTool(str(test_lead_store))

    second = SocialLeadAgent(config)
    second.lead_tool = LeadCaptureTool(str(test_lead_store))

    return first, second


def test_lead_capture_only_after_required_fields() -> None:
    agent = _build_agent()

    response_1 = agent.process_turn("I want to buy this product")
    assert "Please share your" in response_1
    assert len(agent.lead_tool.leads) == 0

    response_2 = agent.process_turn("name: Alice")
    assert "Please share your" in response_2
    assert len(agent.lead_tool.leads) == 0

    response_3 = agent.process_turn("email: alice@example.com")
    assert "Please share your" in response_3
    assert len(agent.lead_tool.leads) == 0

    response_4 = agent.process_turn("platform: Instagram")
    assert "captured your lead" in response_4.lower()
    assert len(agent.lead_tool.leads) == 1


def test_lead_capture_with_comma_separated_input() -> None:
    agent = _build_agent()

    response_1 = agent.process_turn("I want to try this")
    assert "Please share your" in response_1
    assert len(agent.lead_tool.leads) == 0

    response_2 = agent.process_turn("Siddhartha,[sbhaduri214@gmail.com](mailto:sbhaduri214@gmail.com),youtube")
    assert "captured your lead" in response_2.lower()
    assert len(agent.lead_tool.leads) == 1
    assert agent.lead_tool.leads[0].name == "Siddhartha"
    assert agent.lead_tool.leads[0].email == "sbhaduri214@gmail.com"
    assert agent.lead_tool.leads[0].platform.lower() == "youtube"


def test_leads_are_persisted_to_file_between_tool_instances() -> None:
    first_agent, second_agent = _build_persistent_agent_pair()

    capture = first_agent.lead_tool.execute(
        name="Persistent User",
        email="persist@example.com",
        platform="YouTube",
    )

    assert capture["lead_id"]
    assert len(first_agent.lead_tool.leads) == 1

    # Re-initialize to simulate app/tool restart reading persisted file.
    second_agent.lead_tool = LeadCaptureTool(str(second_agent.lead_tool.storage_path))
    assert len(second_agent.lead_tool.leads) == 1
    assert second_agent.lead_tool.leads[0].email == "persist@example.com"
