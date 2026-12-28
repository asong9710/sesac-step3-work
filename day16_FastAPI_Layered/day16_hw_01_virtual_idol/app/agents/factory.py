from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain_upstage import ChatUpstage

from app.agents.context import AgentContext
from app.agents.prompts import idol_system_prompt
from app.agents.tools import find_upcoming_schedule, remember_fan, send_photo

TOOLS = [find_upcoming_schedule, remember_fan, send_photo]


def build_agents(settings: Any, idols: list[dict]) -> dict[int, Any]:
    model = ChatUpstage(
        model="solar-mini-4-5",
        api_key=settings.upstage_api_key.get_secret_value(),
    )
    return {
        idol["id"]: create_agent(
            model=model,
            tools=TOOLS,
            system_prompt=idol_system_prompt(idol),
            context_schema=AgentContext,
            middleware=[ModelCallLimitMiddleware(run_limit=5, exit_behavior="error")],
        )
        for idol in idols
    }
