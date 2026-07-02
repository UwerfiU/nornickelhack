from abc import ABC, abstractmethod

class BaseAgent(ABC):
    @abstractmethod
    def __init__(self, system_prompt: str):
        pass

    @abstractmethod
    def invoke(self, prompt: str):
        pass