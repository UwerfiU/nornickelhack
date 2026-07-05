from openai import AsyncClient

from src.modules.sevices.agents import Agent


class KGraph:
    def __init__(self, llm: AsyncClient):
        self.agent = Agent(llm)
        
    def _create_cause_structure():
        pass

    async def get_context(self, query: str) -> str:
        """дает полный контекст по запросу пользователя"""
        pass