import asyncio
import json
import ast
from functools import lru_cache
from pathlib import Path
from typing import List, Dict
import time
from concurrent.futures import ThreadPoolExecutor
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from openai import AsyncClient

from src.auth.schemas import CurrentUserResponse
from src.auth.security import security, get_current_user
from src.core.db import get_session
from src.core.config import settings, SYSTEM_PROMPTS
from src.modules.sevices.graph import Neo4jCauseGraph, format_full_analysis
from src.modules.sevices.agents import Agent
# from src.modules.sevices.graph import KGraph

from src.modules.repository.chunker import MarkdownChunker
from src.modules.repository.database import DatabaseHandler, ChunkModel
# from src.modules.sevices.pipe import Pipe
# from src.crud import driver as driver_crud
# from src.schemas.user import UserRead

from authx import TokenPayload
from src.schemas.query import QueryResponse, QueryRequest


executor = ThreadPoolExecutor(max_workers=4)

router = APIRouter(prefix="/pipeline", tags=["pipeline"])

llm = AsyncClient(
    base_url=settings.LLM_BASE_URL,
    api_key=settings.LLM_API_KEY,
    )

agent = Agent(llm)
#
# kgraph = KGraph(llm)
#
# pipe = Pipe(llm, kgraph)


async def run_generation(question: str) -> tuple[str, list[dict]]:
    """Полный цикл: сущности -> контекст из графа -> гипотезы -> ранжирование.

    Возвращает (markdown-ответ, ранжированный список гипотез).
    """
    # 1. Извлекаем сущности (object/property) из запроса
    raw_entities = await agent.invoke(SYSTEM_PROMPTS["ENTITY_EXTRACTOR"], question)
    try:
        entities = ast.literal_eval(raw_entities)
    except (ValueError, SyntaxError):
        entities = json.loads(raw_entities)

    # 2. Строим контекст из графа причинно-следственных связей
    context = format_full_analysis(entities)

    # 3. Генерируем гипотезы и рекомендации
    answer_text = await agent.invoke(
        SYSTEM_PROMPTS["HYPOTHESIS_GENERATOR"] + context, question)

    # 4. Структурируем и ранжируем гипотезы по критериям кейса
    weights = ranking.parse_weights(settings.RANKING_WEIGHTS)
    raw_ranking = await agent.invoke(
        SYSTEM_PROMPTS["HYPOTHESIS_RANKER"],
        f"Запрос пользователя:\n{question}\n\nЧерновик ответа:\n{answer_text}")
    hypotheses: list[dict] = []
    try:
        parsed = json.loads(ranking.strip_code_fence(raw_ranking))
        hypotheses = parsed.get("hypotheses", []) if isinstance(parsed, dict) else parsed
    except (ValueError, TypeError):
        pass  # ранжирование необязательно: базовый ответ не ломаем

    return answer_text, ranking.rank(hypotheses, weights)


@router.post("/init", status_code=status.HTTP_200_OK)
async def post_init(current_user: CurrentUserResponse = Depends(get_current_user),
                     session: AsyncSession = Depends(get_session)):
    graph = Neo4jCauseGraph(settings.NEO4J_URI, settings.NEO4J_USER,
                             settings.NEO4J_PASSWORD)
    graph.clear_database()

    db_handler = DatabaseHandler()
    chunker = MarkdownChunker(db_handler)
    chunker.split_and_save("src/output_md")

    session = chunker.db_handler.get_session()
    result = session.query(ChunkModel).all()

    statements = ""

    for chunk in result:
        text = chunk.chunk_text
        response = await agent.invoke(SYSTEM_PROMPTS["STATEMENT_EXTRACTOR"], text)
        statements += "\n" + response

    normalized_statements = await agent.invoke(SYSTEM_PROMPTS["STATEMENT_NORMALIZE"], statements)
    
    for statement in ast.literal_eval(normalized_statements):
        graph.create_cause_structure(**statement)
        




    return None


@router.post("/query", response_model=QueryResponse)
async def post_query(query_request: QueryRequest,
                     current_user: CurrentUserResponse = Depends(get_current_user),
                     session: AsyncSession = Depends(get_session)):

    answer_text, ranked = await run_generation(query_request.question)

    return QueryResponse(answer=answer_text, confidence=0.95,
                         sources=[], related_topic=[],
                         ranked_hypotheses=ranked)


@router.post("/export")
async def post_export(export_request: ExportRequest,
                      current_user: CurrentUserResponse = Depends(get_current_user)):
    """Экспорт ранжированных гипотез по запросу в JSON или CSV."""
    _, ranked = await run_generation(export_request.question)

    if export_request.format.lower() == "csv":
        return Response(
            content=ranking.to_csv(ranked),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition":
                     'attachment; filename="hypotheses.csv"'})

    return {
        "question": export_request.question,
        "ranking_weights": ranking.parse_weights(settings.RANKING_WEIGHTS),
        "hypotheses": ranked,
    }


@router.get("/docs")
async def get_documents():
    """Возвращает список документов из папки src/static/docs"""
    folder_path = Path("src/static/docs")

    # Проверяем существует ли папка
    if not folder_path.exists() or not folder_path.is_dir():
        return {"documents": [], "message": "Папка не найдена"}

    # Получаем список файлов с детальной информацией
    documents = []

    for idx, file_path in enumerate(folder_path.iterdir(), start=1):
        if file_path.is_file():  # Проверяем что это файл
            # Получаем размер файла в байтах и конвертируем в мегабайты
            size_bytes = file_path.stat().st_size
            size_mb = size_bytes / (1024 * 1024)  # Конвертация в MB

            # Получаем расширение файла
            extension = file_path.suffix
            if extension:
                extension = extension[1:].lower()  # Убираем точку и приводим к нижнему регистру

            documents.append({
                "id": idx,
                "name": file_path.name,
                "size": round(size_mb, 2),  # Размер в MB с округлением до 2 знаков
                "extension": extension if extension else "unknown"
            })

    # Сортируем по имени файла
    documents.sort(key=lambda x: x["name"])

    return {
        "documents": documents,
        "count": len(documents)
    }
