from elevenlabs.client import ElevenLabs
from flask import json

from .settings import ConfigurationError, get_setting


def get_agents():
    agents = []
    agent_settings = get_setting("AGENTS")
    if agent_settings is None:
        raise ConfigurationError("No agent service configuration found")
    try:
        agent_settings = json.loads(agent_settings)
        elevenlabs = ElevenLabs(api_key=agent_settings.get("ELEVENLABS_API_KEY", ""))
        agents_list = elevenlabs.conversational_ai.agents.list()
        for agent in agents_list.agents:
            agents.append({"id": agent.agent_id, "name": agent.name})
        return agents
    except:  # noqa: E722
        raise ConfigurationError("Invalid agent service configuration")
