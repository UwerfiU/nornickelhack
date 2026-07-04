import time
from pathlib import Path
from docling.document_converter import DocumentConverter

class DocumentToMarkdownProcessor:
    def __init__(self, input_dir: Path, output_dir: Path):
        self.input_dir = input_dir
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        print("Инициализация DocumentConverter (загрузка моделей)...")
        self.converter = DocumentConverter()

    def process_all(self):
        sources = [f for f in self.input_dir.iterdir() if f.is_file()]
        
        if not sources:
            print(f"Файлы в папке {self.input_dir} не найдены.")
            return

        print(f"Найдено файлов: {len(sources)}")
        
        for source in sources:
            self.process_single_file(source)
            
        print("\nВсе файлы успешно обработаны!")

    def process_single_file(self, file_path: Path):
        start_time = time.time()
        print(f"\nОбработка: {file_path.name}...")
        
        try:
            # Конвертация
            result = self.converter.convert(str(file_path.resolve()))
            markdown_text = result.document.export_to_markdown()
            
            # Формирование пути сохранения
            output_file_path = self.output_dir / f"{file_path.stem}.md"
            
            # Запись в файл
            with open(output_file_path, "w", encoding="utf-8") as f:
                f.write(markdown_text)
                
            duration = time.time() - start_time
            print(f"Успешно сохранено: {output_file_path.name} (за {duration:.2f} сек.)")
            
        except Exception as e:
            print(f"Ошибка при обработке файла {file_path.name}: {e}")