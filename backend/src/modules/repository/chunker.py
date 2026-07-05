import os
import re
import uuid
from src.modules.repository.database import DatabaseHandler, ChunkModel

class MarkdownChunker:
    def __init__(self, db_handler):
        self.db_handler = db_handler
        self.header_pattern = re.compile(r'(^#{1,6}\s+.*$)', re.MULTILINE)

    def split_and_save(self, directory_path):
        if not os.path.exists(directory_path):
            print(f"Ошибка: Путь {directory_path} не найден.")
            return

        session = self.db_handler.get_session()

        try:
            for filename in os.listdir(directory_path):
                if filename.endswith(".md"):
                    file_path = os.path.join(directory_path, filename)
                    doc_id = str(uuid.uuid4())[:8]
                    
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()

                    self._process_content(session, content, filename, doc_id)
            
            session.commit()
            print("Все файлы успешно обработаны.")
        except Exception as e:
            session.rollback()
            print(f"Произошла ошибка: {e}")
        finally:
            session.close()

    def _process_content(self, session, content, doc_name, doc_id):
        parts = self.header_pattern.split(content)
        
        current_header = "Начало документа"

        for part in parts:
            if not part:
                continue
            
            if self.header_pattern.match(part):
                current_header = part.strip('# ').strip()
            else:
                text_content = part.strip()
                
                if text_content:
                    new_chunk = ChunkModel(
                        chunk_name=current_header,
                        chunk_text=text_content,
                        document_name=doc_name,
                        document_id=doc_id
                    )
                    session.add(new_chunk)
                    print(f"Добавлен чанк: [{current_header}] из {doc_name}")