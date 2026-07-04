from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.models import Paragraph
from src.schemas.paragraph import ParagraphCreate, ParagraphRead, ParagraphUpdate

from src.auth.hashing import get_password_hash


async def create_paragraph(session: AsyncSession, paragraph_in: ParagraphCreate) -> Paragraph | None:
    paragraph = Paragraph(...)
    session.add(paragraph)
    await session.commit()
    await session.refresh(paragraph)
    return paragraph


async def get_paragraph(session: AsyncSession, paragraph_id: int) -> Paragraph | None:
    result = await session.execute(select(Paragraph).where(Paragraph.id == paragraph_id))
    return result.scalar_one_or_none()


async def get_paragraphs(session: AsyncSession):
    result = await session.execute(select(Paragraph))
    return result.scalars().all()
