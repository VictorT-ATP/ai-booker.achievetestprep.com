from elevenlabs.client import ElevenLabs
from .settings import get_setting, ConfigurationError

def get_agents():
    agents = []
    agent_settings = get_setting("AGENTS1")
    if agent_settings is None:
        raise ConfigurationError("No agent service configuration found")
    elevenlabs = ElevenLabs(api_key=agent_settings.get("ELEVENLABS_API_KEY",""))
    agents_list = elevenlabs.conversational_ai.agents.list()
    for agent in agents_list.agents:
        agents.append({'id': agent.agent_id, 'name': agent.name})
    return agents