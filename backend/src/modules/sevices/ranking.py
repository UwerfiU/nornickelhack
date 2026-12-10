"""Ранжирование сгенерированных гипотез по критериям кейса «Фабрика гипотез».

Критерии (шкала 0-10): новизна, реализуемость, ожидаемый эффект; риск —
штрафной критерий (чем выше риск, тем ниже балл). Веса настраиваются
переменной окружения RANKING_WEIGHTS ("режим экспертной настройки").
"""

from __future__ import annotations

import csv
import io
import json

DEFAULT_WEIGHTS = {
    "novelty": 1.0,        # новизна
    "feasibility": 1.0,    # реализуемость
    "impact": 1.0,         # ожидаемый эффект
    "risk": 0.5,           # риск (вычитается из балла)
}

CRITERION_RU = {
    "novelty": "Новизна",
    "feasibility": "Реализуемость",
    "impact": "Ожидаемый эффект",
    "risk": "Риски",
}


def parse_weights(raw) -> dict:
    """RANKING_WEIGHTS из env: JSON-строка или пустая строка -> dict весов."""
    if not raw:
        return dict(DEFAULT_WEIGHTS)
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict) and parsed:
            weights = {k: float(v) for k, v in parsed.items()
                       if k in DEFAULT_WEIGHTS}
            return weights or dict(DEFAULT_WEIGHTS)
    except (ValueError, TypeError):
        pass
    return dict(DEFAULT_WEIGHTS)


def strip_code_fence(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`").strip()
        if text.lower().startswith("json"):
            text = text[4:].strip()
    return text


def score_hypothesis(item: dict, weights: dict) -> float:
    s = 0.0
    for criterion, weight in weights.items():
        value = float(item.get(criterion, 0) or 0)
        if criterion == "risk":
            s -= weight * value
        else:
            s += weight * value
    return round(s, 2)


def rank(hypotheses: list[dict], weights: dict) -> list[dict]:
    """Проставляет итоговый балл и сортирует по убыванию."""
    ranked = []
    for item in hypotheses:
        item = dict(item)
        item["score"] = score_hypothesis(item, weights)
        ranked.append(item)
    ranked.sort(key=lambda x: x["score"], reverse=True)
    for i, item in enumerate(ranked, start=1):
        item["rank"] = i
    return ranked


CSV_HEADER = [
    "Ранг", "Название", "Формулировка", "Механизм",
    "Новизна (0-10)", "Реализуемость (0-10)", "Ожидаемый эффект (0-10)",
    "Риски (0-10)", "Уверенность (%)", "Итоговый балл",
]


def to_csv(ranked: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow(CSV_HEADER)
    for item in ranked:
        writer.writerow([
            item.get("rank"),
            item.get("name", ""),
            item.get("statement", ""),
            item.get("mechanism", ""),
            item.get("novelty", ""),
            item.get("feasibility", ""),
            item.get("expected_impact", ""),
            item.get("risk", ""),
            item.get("confidence", ""),
            item.get("score", ""),
        ])
    # BOM, чтобы Excel корректно открывал кириллицу
    return "\ufeff" + buffer.getvalue()