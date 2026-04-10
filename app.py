"""CLI entrypoint for the Social-to-Lead Agentic Workflow project."""

from __future__ import annotations

from agent.workflow import SocialLeadAgent
from config.settings import ConfigLoader


def main() -> None:
    """Run a simple interactive CLI loop for local testing."""
    config = ConfigLoader.load()
    agent = SocialLeadAgent(config=config)

    print("\nSocial-to-Lead Agentic Workflow")
    print("Type 'exit' to quit.\n")

    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in {"exit", "quit"}:
            print("Agent: Goodbye! Have a great day.")
            break

        if not user_input:
            print("Agent: Please enter a message so I can help.")
            continue

        response = agent.process_turn(user_input)
        print(f"Agent: {response}\n")


if __name__ == "__main__":
    main()
