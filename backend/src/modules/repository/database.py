from sqlalchemy import create_engine, Column, Integer, String, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()

class ChunkModel(Base):
    __tablename__ = 'document_chunks'

    id = Column(Integer, primary_key=True, autoincrement=True)
    chunk_name = Column(String, nullable=False)
    chunk_text = Column(Text, nullable=False)
    document_name = Column(String, nullable=False)
    document_id = Column(String, nullable=False)

class DatabaseHandler:
    def __init__(self, db_url="sqlite:///chunks.db"):
        self.engine = create_engine(db_url)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def get_session(self):
        return self.Session()