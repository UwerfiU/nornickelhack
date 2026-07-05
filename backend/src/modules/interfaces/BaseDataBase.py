from abc import ABC, abstractmethod

class BaseDataBase(ABC):
    @abstractmethod
    def get_chunks(self) -> list[str]:
        """выдает список всех чанков"""
        pass
    