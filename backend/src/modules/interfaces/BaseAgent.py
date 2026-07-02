from abc import ABC, abstractmethod

class BaseAgentFather(ABC):
    
    @abstractmethod
    def squeezer(self, prompt: str):
        pass

    @abstractmethod
    def critic(self, prompt: str):
        pass

    @abstractmethod
    def docs_picker(self, prompt: str):
        pass

    @abstractmethod
    def knowledge_extractor(self, prompt: str):
        pass

    @abstractmethod
    def hypothesis_generator(self, prompt: str):
        pass

