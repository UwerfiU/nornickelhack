from src.modules.interfaces.BaseAgent import BaseAgentFather
from src.core.config import settings
from openai import Client

SYSTEM_PROMPTS = settings.SYSTEM_PROMPTS

class AgentFather(BaseAgentFather):
    def __init__(self):
        self.llm = Client()
        self.critic_prompt = SYSTEM_PROMPTS["CRITIC"]
        self.knowledge_extractor_prompt = SYSTEM_PROMPTS["KNOWLEDGE_EXTRACTOR"]
        self.squeezer_prompt = SYSTEM_PROMPTS["SQUEEZER"]
        self.docs_picker_prompt = SYSTEM_PROMPTS["DOCS_PICKER"]
        self.hypothesis_generator_prompt = SYSTEM_PROMPTS["HYPOTHESIS_GENERATOR"]

    def squeezer(self, prompt: str):
        response = self.llm.chat.completions.create(
            model="\\model",
            messages=[
                {"role": "system", "content": self._prompt},
                {"role": "user", "content": prompt}
                ],
            temperature=1.0
            )
        return response.choices[0].message.content

    def critic(self, prompt: str):
        response = self.llm.chat.completions.create(
            model="\\model",
            messages=[
                {"role": "system", "content": self.critic_prompt},
                {"role": "user", "content": prompt}
                ],
            temperature=1.0
            )
        return response.choices[0].message.content

    def docs_picker(self, prompt: str):
        response = self.llm.chat.completions.create(
            model="\\model",
            messages=[
                {"role": "system", "content": self.docs_picker_prompt},
                {"role": "user", "content": prompt}
                ],
            temperature=1.0
            )
        return response.choices[0].message.content

    def knowledge_extractor(self, prompt: str):
        response = self.llm.chat.completions.create(
            model="\\model",
            messages=[
                {"role": "system", "content": self.knowledge_extractor_prompt},
                {"role": "user", "content": prompt}
                ],
            temperature=1.0
            )
        return response.choices[0].message.content

    def hypothesis_generator(self, prompt: str):
        response = self.llm.chat.completions.create(
            model="\\model",
            messages=[
                {"role": "system", "content": self.hypothesis_generator_prompt},
                {"role": "user", "content": prompt}
                ],
            temperature=1.0
            )
        return response.choices[0].message.content