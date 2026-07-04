from src.modules.sevices.agent_father import AgentFather
from src.modules.repository.database import DataBase
from src.core.config import settings

DATABASE_URL = settings.DATABASE_URL


class AgentsPipe():
    def __init__(self):
        self.db = DataBase(DATABASE_URL, "db_name")
        self.agent_hub = AgentFather()
    
    def process_query(self, query: str):
        pass