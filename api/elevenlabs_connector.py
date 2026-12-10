from elevenlabs.client import ElevenLabs
from .settings import get_setting

def get_agents():
    agent_settings = get_setting("AGENTS")
    elevenlabs = ElevenLabs(api_key=agent_settings.get("ELEVENLABS_API_KEY",""))
    agents_list = elevenlabs.conversational_ai.agents.list()
    agents = []
    for agent in agents_list.agents:
        agents.append({'id': agent.agent_id, 'name': agent.name})
    return agents