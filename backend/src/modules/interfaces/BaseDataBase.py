from abc import ABC, abstractmethod

class BaseDataBase(ABC):
    @abstractmethod
    def sem_search(self):
        """векторный поиск"""
        pass