from openai import AsyncClient
from src.core.config import settings


class Agent:
    def __init__(self, llm: AsyncClient):
        self.llm = llm
    
    async def invoke(self, system_prompt: str, prompt: str) -> str:
        response = await self.llm.chat.completions.create(
            model="/model",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
                ],
            temperature=0.1
            )
        print("agent: ", response.choices[0].message.content)
        return response.choices[0].message.content