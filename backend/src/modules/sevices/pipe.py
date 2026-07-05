import json
from openai import AsyncClient

from src.modules.sevices.agents import Agent
from src.modules.repository.database import DataBase
from src.crud import paragraph
from backend.src.modules.sevices.graph import KGraph
from src.core.config import settings


class Pipe():
    def __init__(self, llm: AsyncClient, kgraph: KGraph):
        self.agent = Agent(llm)
        self.kgraph = kgraph
    
    async def _entities_ext(self, query: str) -> dict[str]:
        response = await self.agent.invoke(settings.SYSTEM_PROMPTS["ENTITY_EXTRACTOR"], query)
        return json.loads(response)

    async def process_query(self, query: str) -> list[dict]:
        target_entities = await self._entities_ext(query)
        context = self.kgraph.get_context(target_entities)
        response = await self.agent.invoke(settings.SYSTEM_PROMPTS["HYPOTHESIS_GENERATOR"], query + '\n' + context)
        return json.loads(await self.agent.invoke(settings.SYSTEM_PROMPTS["JSON_PARSER"], response))
    