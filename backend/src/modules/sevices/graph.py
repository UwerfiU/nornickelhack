from neo4j import GraphDatabase
from typing import List, Tuple, Union, Optional
from enum import Enum


class CauseType(Enum):
    ACTION = "Action"
    PROPERTY = "Property"


class Neo4jCauseGraph:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def clear_database(self):
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")

    def create_cause_structure(
            self,
            cause_name: str,
            cause_type: Union[CauseType, str],
            object_name: str = None,
            properties: List[Tuple[str, str]] = None
    ):
        properties = properties or []
        increase_props = [prop for prop, direction in properties if direction == "increase"]
        decrease_props = [prop for prop, direction in properties if direction == "decrease"]

        if isinstance(cause_type, CauseType):
            cause_type_str = cause_type.value
        else:
            cause_type_str = cause_type

        with self.driver.session() as session:
            if cause_type_str == "Action":
                query = """
                MERGE (cause:Action {name: $cause_name})

                FOREACH (ignore IN CASE WHEN size($increase_props) > 0 THEN [1] ELSE [] END |
                    CREATE (e:Effect {type: 'increase'})
                    CREATE (cause)-[:HAS_EFFECT]->(e)
                    FOREACH (ignore2 IN CASE WHEN $object_name IS NOT NULL THEN [1] ELSE [] END |
                        MERGE (o:Object {name: $object_name})
                        CREATE (e)-[:ACTED_ON]->(o)
                    )
                    FOREACH (prop IN $increase_props |
                        MERGE (p:Property {name: prop})
                        CREATE (e)-[:AFFECTS]->(p)
                    )
                )

                FOREACH (ignore IN CASE WHEN size($decrease_props) > 0 THEN [1] ELSE [] END |
                    CREATE (e:Effect {type: 'decrease'})
                    CREATE (cause)-[:HAS_EFFECT]->(e)
                    FOREACH (ignore2 IN CASE WHEN $object_name IS NOT NULL THEN [1] ELSE [] END |
                        MERGE (o:Object {name: $object_name})
                        CREATE (e)-[:ACTED_ON]->(o)
                    )
                    FOREACH (prop IN $decrease_props |
                        MERGE (p:Property {name: prop})
                        CREATE (e)-[:AFFECTS]->(p)
                    )
                )

                RETURN cause
                """
            else:
                query = """
                MERGE (cause:Property {name: $cause_name})

                FOREACH (ignore IN CASE WHEN size($increase_props) > 0 THEN [1] ELSE [] END |
                    CREATE (e:Effect {type: 'increase'})
                    CREATE (cause)-[:CAUSES]->(e)
                    FOREACH (ignore2 IN CASE WHEN $object_name IS NOT NULL THEN [1] ELSE [] END |
                        MERGE (o:Object {name: $object_name})
                        CREATE (e)-[:ACTED_ON]->(o)
                    )
                    FOREACH (prop IN $increase_props |
                        MERGE (p:Property {name: prop})
                        CREATE (e)-[:AFFECTS]->(p)
                    )
                )

                FOREACH (ignore IN CASE WHEN size($decrease_props) > 0 THEN [1] ELSE [] END |
                    CREATE (e:Effect {type: 'decrease'})
                    CREATE (cause)-[:CAUSES]->(e)
                    FOREACH (ignore2 IN CASE WHEN $object_name IS NOT NULL THEN [1] ELSE [] END |
                        MERGE (o:Object {name: $object_name})
                        CREATE (e)-[:ACTED_ON]->(o)
                    )
                    FOREACH (prop IN $decrease_props |
                        MERGE (p:Property {name: prop})
                        CREATE (e)-[:AFFECTS]->(p)
                    )
                )

                RETURN cause
                """

            session.run(
                query,
                cause_name=cause_name,
                object_name=object_name,
                increase_props=increase_props,
                decrease_props=decrease_props
            )

    # ─── Все утверждения объекта ────────────────────────────────────────────

    def get_object_patterns(self, object_name: str) -> List[dict]:
        """
        Все утверждения (причина → эффект → свойство) для объекта.
        """
        query = """
        MATCH (cause)-[:HAS_EFFECT|CAUSES]->(e:Effect)-[:AFFECTS]->(p:Property),
              (e)-[:ACTED_ON]->(o:Object {name: $object_name})
        RETURN cause.name AS cause_name, labels(cause)[0] AS cause_type,
               e.type AS effect_type, p.name AS property_name
        """
        with self.driver.session() as session:
            result = session.run(query, object_name=object_name)
            return [
                {
                    "cause": record["cause_name"],
                    "type": record["cause_type"],
                    "effect": record["effect_type"],
                    "target": record["property_name"]
                }
                for record in result
            ]

    # ─── Реальные цепочки влияния ───────────────────────────────────────────

    def find_all_influence_chains(
            self,
            object_name: str,
            target_property: str
    ) -> List[List[dict]]:
        """
        Реальные цепочки влияния на (object_name, target_property).

        Каждая цепочка — список шагов от корневой причины к цели.
        """

        def find_direct_causes(prop_name: str) -> List[dict]:
            query = """
            MATCH (cause)-[:HAS_EFFECT|CAUSES]->(e:Effect)-[:AFFECTS]->(p:Property {name: $prop_name})
            MATCH (e)-[:ACTED_ON]->(o:Object {name: $object_name})
            RETURN
                cause.name       AS cause_name,
                labels(cause)[0] AS cause_type,
                e.type           AS effect_type
            """
            with self.driver.session() as session:
                result = session.run(query, prop_name=prop_name, object_name=object_name)
                return [
                    {
                        "cause":  record["cause_name"],
                        "type":   record["cause_type"],
                        "effect": record["effect_type"],
                        "target": prop_name
                    }
                    for record in result
                ]

        def has_causes_as_property(prop_name: str) -> bool:
            query = """
            MATCH (e:Effect)-[:AFFECTS]->(p:Property {name: $prop_name})
            MATCH (e)-[:ACTED_ON]->(o:Object {name: $object_name})
            MATCH (cause)-[:HAS_EFFECT|CAUSES]->(e)
            RETURN count(cause) AS cause_count
            """
            with self.driver.session() as session:
                result = session.run(query, prop_name=prop_name, object_name=object_name)
                record = result.single()
                return record["cause_count"] > 0

        def build_chains(
                current_property: str,
                current_chain: List[dict],
                visited: set
        ) -> List[List[dict]]:
            if current_property in visited:
                return []

            visited = visited | {current_property}
            direct_causes = find_direct_causes(current_property)

            if not direct_causes:
                return []

            completed_chains = []

            for cause in direct_causes:
                new_chain = current_chain + [cause]
                cause_name = cause["cause"]

                if has_causes_as_property(cause_name):
                    sub_chains = build_chains(
                        current_property=cause_name,
                        current_chain=new_chain,
                        visited=visited
                    )
                    if sub_chains:
                        completed_chains.extend(sub_chains)
                    else:
                        completed_chains.append(new_chain)
                else:
                    completed_chains.append(new_chain)

            return completed_chains

        return build_chains(
            current_property=target_property,
            current_chain=[],
            visited=set()
        )

    # ─── Похожие объекты (для конкретного объекта) ─────────────────────────

    def find_similar_objects(self, object_name: str, min_shared: int = 1) -> List[dict]:
        """
        Объекты, похожие на object_name по утверждениям.

        Каждая запись:
          - similar_object   — имя похожего объекта
          - shared_count     — количество общих утверждений
          - total_source     — всего утверждений у исходного
          - total_similar    — всего утверждений у похожего
          - shared_patterns  — список общих утверждений
          - jaccard_index    — мера Жаккара
        """
        source_patterns = self.get_object_patterns(object_name)
        source_set = {(p["cause"], p["type"], p["effect"], p["target"]) for p in source_patterns}

        # Получаем все утверждения всех других объектов
        query = """
        MATCH (cause)-[:HAS_EFFECT|CAUSES]->(e:Effect)-[:AFFECTS]->(p:Property),
              (e)-[:ACTED_ON]->(o:Object)
        WHERE o.name <> $object_name
        RETURN o.name AS object_name, cause.name AS cause_name,
               labels(cause)[0] AS cause_type, e.type AS effect_type,
               p.name AS property_name
        """
        with self.driver.session() as session:
            result = session.run(query, object_name=object_name)
            other_patterns = {}
            for record in result:
                obj = record["object_name"]
                pattern = (
                    record["cause_name"],
                    record["cause_type"],
                    record["effect_type"],
                    record["property_name"]
                )
                if obj not in other_patterns:
                    other_patterns[obj] = set()
                other_patterns[obj].add(pattern)

        similarities = []

        for other_obj, other_set in other_patterns.items():
            shared = source_set & other_set

            if len(shared) >= min_shared:
                union = source_set | other_set
                jaccard = len(shared) / len(union) if union else 0

                similarities.append({
                    "similar_object": other_obj,
                    "shared_count": len(shared),
                    "total_source": len(source_set),
                    "total_similar": len(other_set),
                    "shared_patterns": [
                        {"cause": c, "type": t, "effect": e, "target": p}
                        for c, t, e, p in sorted(shared)
                    ],
                    "jaccard_index": round(jaccard, 4)
                })

        similarities.sort(key=lambda x: x["jaccard_index"], reverse=True)
        return similarities

    # ─── Разница утверждений между двумя объектами ──────────────────────────

    def find_object_differences(self, object_name_1: str, object_name_2: str) -> dict:
        """
        Разница в утверждениях между двумя объектами.
        """
        patterns1 = self.get_object_patterns(object_name_1)
        patterns2 = self.get_object_patterns(object_name_2)

        set1 = {(p["cause"], p["type"], p["effect"], p["target"]) for p in patterns1}
        set2 = {(p["cause"], p["type"], p["effect"], p["target"]) for p in patterns2}

        only_in_1 = set1 - set2
        only_in_2 = set2 - set1
        shared = set1 & set2
        union = set1 | set2

        def _to_dict_list(pattern_set):
            return [
                {"cause": c, "type": t, "effect": e, "target": p}
                for c, t, e, p in sorted(pattern_set)
            ]

        return {
            "object1": object_name_1,
            "object2": object_name_2,
            "shared": _to_dict_list(shared),
            "only_in_object1": _to_dict_list(only_in_1),
            "only_in_object2": _to_dict_list(only_in_2),
            "shared_count": len(shared),
            "total_unique": len(union),
            "jaccard_index": round(len(shared) / len(union), 4) if union else 0
        }

    # ─── Гипотетические цепочки ─────────────────────────────────────────────

    def find_hypothetical_chains(
            self,
            object_name: str,
            target_property: str,
            min_shared: int = 1
    ) -> dict:
        """
        Главная точка входа: (object_name, target_property).

        Возвращает:
          - real_chains           — реальные цепочки для (object_name, target_property)
          - hypothetical_chains   — список гипотез от похожих объектов:
              [
                {
                  "similar_object": "woman",
                  "jaccard_index": 0.5,
                  "shared_count": 2,
                  "chains": [
                    {
                      "chain": [ ... шаги ... ],
                      "confidence": 0.5,
                      "reason": "..."
                    }
                  ]
                },
                ...
              ]

        Логика гипотез:
          У похожего объекта есть цепочки на target_property,
          которых нет у исходного — переносим их как гипотезу.
          Если у похожего объекта нет цепочек на target_property — пропускаем.
        """
        # 1. Реальные цепочки
        real_chains = self.find_all_influence_chains(object_name, target_property)

        # Множество «покрытых» причин на конечном шаге у исходного объекта
        real_leaf_causes = set()
        for chain in real_chains:
            for step in chain:
                real_leaf_causes.add((step["cause"], step["effect"], step["target"]))

        # Множество всех уникальных цепочек исходного объекта (для сравнения)
        real_chain_signatures = set()
        for chain in real_chains:
            sig = tuple((s["cause"], s["type"], s["effect"], s["target"]) for s in chain)
            real_chain_signatures.add(sig)

        # 2. Похожие объекты
        similar_objects = self.find_similar_objects(object_name, min_shared=min_shared)

        hypothetical_chains = []

        for sim in similar_objects:
            sim_obj = sim["similar_object"]
            jaccard = sim["jaccard_index"]
            shared_count = sim["shared_count"]

            # Цепочки похожего объекта на то же свойство
            sim_chains = self.find_all_influence_chains(sim_obj, target_property)

            entry = {
                "similar_object": sim_obj,
                "jaccard_index": jaccard,
                "shared_count": shared_count,
                "chains": []
            }

            if not sim_chains:
                # У похожего объекта НЕТ цепочек на target_property —
                # нечего переносить, пропускаем
                continue
            else:
                # У похожего объекта ЕСТЬ цепочки —
                # отбираем те, которых нет у исходного
                for chain in sim_chains:
                    sig = tuple((s["cause"], s["type"], s["effect"], s["target"]) for s in chain)
                    if sig not in real_chain_signatures:
                        entry["chains"].append({
                            "chain": chain,
                            "confidence": jaccard,
                            "reason": (
                                f"Объект '{sim_obj}' имеет цепочку на '{target_property}', "
                                f"которой нет у '{object_name}', "
                                f"но объекты похожи (общих: {shared_count})."
                            )
                        })


            if entry["chains"]:
                hypothetical_chains.append(entry)

        return {
            "object": object_name,
            "target_property": target_property,
            "real_chains": real_chains,
            "hypothetical_chains": hypothetical_chains
        }

    def get_all_objects(self) -> List[str]:
        """
        Получить список всех объектов в базе данных.

        Returns:
            List[str]: Список имен всех объектов
        """
        query = """
        MATCH (o:Object)
        RETURN o.name AS object_name
        ORDER BY o.name
        """
        with self.driver.session() as session:
            result = session.run(query)
            return [record["object_name"] for record in result]

    def get_all_properties(self) -> List[str]:
        """
        Получить список всех свойств в базе данных.

        Returns:
            List[str]: Список имен всех свойств
        """
        query = """
        MATCH (p:Property)
        RETURN p.name AS property_name
        ORDER BY p.name
        """
        with self.driver.session() as session:
            result = session.run(query)
            return [record["property_name"] for record in result]


# ═══════════════════════════════════════════════════════════════════════════════
# ФОРМАТИРОВАНИЕ РЕЗУЛЬТАТОВ В СТРОКИ ДЛЯ LLM
# ═══════════════════════════════════════════════════════════════════════════════

def _effect_label(effect_type: str) -> str:
    mapping = {"increase": "повышает", "decrease": "понижает"}
    return mapping.get(effect_type, effect_type)


def _cause_type_label(cause_type: str) -> str:
    mapping = {"Action": "действие", "Property": "свойство"}
    return mapping.get(cause_type, cause_type)


def format_assertion(pattern: dict, object_name: str = None) -> str:
    """
    Одно утверждение в строку.
    Пример: "действие 'плавание' для 'мужчина' повышает 'радость'"
    """
    cause_label = _cause_type_label(pattern["type"])
    effect_label = _effect_label(pattern["effect"])
    object_part = f" для '{object_name}'" if object_name else ""
    return f"{cause_label} '{pattern['cause']}'{object_part} {effect_label} '{pattern['target']}'"


def format_chain(chain: List[dict], indent: int = 0) -> str:
    """
    Одна цепочка в многострочный текст с отступом.
    Шаги выводятся от корневой причины к целевому свойству.
    """
    # В данных цепочка хранится от цели к корню — разворачиваем
    ordered = list(reversed(chain))
    lines = []
    prefix = "  " * indent
    for j, step in enumerate(ordered):
        is_last = j == len(ordered) - 1
        arrow = "⟹" if is_last else "→"
        cause_label = _cause_type_label(step["type"])
        effect_label = _effect_label(step["effect"])
        lines.append(
            f"{prefix}[{cause_label}] '{step['cause']}' "
            f"--({effect_label})--> '{step['target']}' {arrow}"
        )
    return "\n".join(lines)


def format_chain_as_assertion(chain: List[dict], object_name: str = None) -> str:
    """
    Вся цепочка в виде одного утверждения на естественном языке.
    Шаги выводятся от корневой причины к целевому свойству.

    Примеры:
      Одношаговая: "действие 'плавание' для 'man' повышает 'energy'"
      Двухшаговая: "действие 'heat' для 'cast_iron' повышает 'temp', что понижает 'hardness'"
      Трёхшаговая: "действие 'a' повышает 'x', что повышает 'y', что понижает 'z'"
    """
    ordered = list(reversed(chain))
    parts = []

    for j, step in enumerate(ordered):
        effect_label = _effect_label(step["effect"])
        if j == 0:
            # Первый шаг — полный формат с типом причины и объектом
            cause_label = _cause_type_label(step["type"])
            object_part = f" для '{object_name}'" if object_name else ""
            parts.append(
                f"{cause_label} '{step['cause']}'{object_part} "
                f"{effect_label} '{step['target']}'"
            )
        else:
            # Последующие шаги — через «что»
            parts.append(f"что {effect_label} '{step['target']}'")

    return ", ".join(parts)


def format_real_chains(result: dict) -> str:
    """
    Форматирует реальные цепочки влияния.
    result — словарь из find_hypothetical_chains (поля object, target_property, real_chains).
    """
    object_name = result["object"]
    target_property = result["target_property"]
    chains = result["real_chains"]

    lines = [
        f"Реальные цепочки влияния на ('{object_name}', '{target_property}'). "
        f"Найдено: {len(chains)}."
    ]

    for i, chain in enumerate(chains, 1):
        lines.append(f"\nЦепочка {i}:")
        lines.append(format_chain(chain, indent=1))
        lines.append(f"    Формулировка: {format_chain_as_assertion(chain, object_name)}")
        lines.append(f"    🎯 ('{object_name}', '{target_property}')")

    if not chains:
        lines.append("\nЦепочек не найдено.")

    return "\n".join(lines)


def format_hypothetical_chains(result: dict) -> str:
    """
    Форматирует гипотетические цепочки влияния.
    result — словарь из find_hypothetical_chains.
    """
    object_name = result["object"]
    target_property = result["target_property"]
    hyp = result["hypothetical_chains"]

    lines = [
        f"Гипотетические цепочки влияния на ('{object_name}', '{target_property}'). "
        f"Похожих объектов с гипотезами: {len(hyp)}."
    ]

    if not hyp:
        lines.append("\nГипотез не найдено.")
        return "\n".join(lines)

    hyp_num = 0

    for entry in hyp:
        sim_obj = entry["similar_object"]
        jaccard = entry["jaccard_index"]
        shared_count = entry["shared_count"]
        conf_pct = round(jaccard * 100, 1)

        lines.append(f"\nПохожий объект: '{sim_obj}' "
                      f"(индекс Жаккара: {jaccard}, общих утверждений: {shared_count}, "
                      f"уверенность: {conf_pct}%)")

        for chain_entry in entry["chains"]:
            hyp_num += 1
            chain = chain_entry["chain"]
            reason = chain_entry["reason"]

            lines.append(f"\n  Гипотеза {hyp_num} (обнаружена у '{sim_obj}'):")
            lines.append(format_chain(chain, indent=2))
            lines.append(
                f"      Формулировка для '{object_name}': "
                f"{format_chain_as_assertion(chain, object_name)}"
            )
            lines.append(f"      Обоснование: {reason}")

    return "\n".join(lines)


def format_full_analysis(result: dict) -> str:
    """
    Полный текстовый отчёт по результатам find_hypothetical_chains.
    Готов для передачи в LLM.
    """
    parts = []

    parts.append("=== РЕАЛЬНЫЕ ЦЕПОЧКИ ===\n")
    parts.append(format_real_chains(result))

    parts.append("\n\n=== ГИПОТЕТИЧЕСКИЕ ЦЕПОЧКИ ===\n")
    parts.append(format_hypothetical_chains(result))

    # Сводка для LLM
    object_name = result["object"]
    target_property = result["target_property"]
    real_count = len(result["real_chains"])
    hyp_count = sum(len(e["chains"]) for e in result["hypothetical_chains"])

    parts.append(f"\n\n=== СВОДКА ===")
    parts.append(
        f"Объект: '{object_name}', свойство: '{target_property}'. "
        f"Реальных цепочек: {real_count}. Гипотетических: {hyp_count}."
    )

    return "\n".join(parts)


# ═══════════════════════════════════════════════════════════════════════════════
# ТОЧКА ВХОДА
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    uri      = "bolt://localhost:7687"
    user     = "neo4j"
    password = "rootroot"

    graph = Neo4jCauseGraph(uri, user, password)

    try:
        graph.clear_database()

        # ── Мужчина ──────────────────────────────────────────────────────────
        graph.create_cause_structure(
            cause_name="swim",
            cause_type=CauseType.ACTION,
            object_name="man",
            properties=[("happy", "increase"), ("wetness", "increase")]
        )
        graph.create_cause_structure(
            cause_name="happy",
            cause_type=CauseType.PROPERTY,
            object_name="man",
            properties=[("energy", "increase")]
        )

        # ── Женщина ─────────────────────────────────────────────────────────
        graph.create_cause_structure(
            cause_name="swim",
            cause_type=CauseType.ACTION,
            object_name="woman",
            properties=[("happy", "increase"), ("wetness", "increase")]
        )
        graph.create_cause_structure(
            cause_name="swim",
            cause_type=CauseType.ACTION,
            object_name="woman",
            properties=[("temperature", "decrease")]
        )
        graph.create_cause_structure(
            cause_name="sing",
            cause_type=CauseType.ACTION,
            object_name="woman",
            properties=[("energy", "increase")]
        )

        # ── Чугун ───────────────────────────────────────────────────────────
        graph.create_cause_structure(
            cause_name="heat",
            cause_type=CauseType.ACTION,
            object_name="cast_iron",
            properties=[("temperature", "increase"), ("volume", "increase")]
        )
        graph.create_cause_structure(
            cause_name="cool",
            cause_type=CauseType.ACTION,
            object_name="cast_iron",
            properties=[("temperature", "decrease")]
        )

        graph.create_cause_structure(
            cause_name="action1",
            cause_type=CauseType.ACTION,
            object_name="cast_iron",
            properties=[("hardness", "decrease")]
        )

        # ── Сталь ───────────────────────────────────────────────────────────
        graph.create_cause_structure(
            cause_name="heat",
            cause_type=CauseType.ACTION,
            object_name="steel",
            properties=[("temperature", "increase"), ("volume", "increase")]
        )
        graph.create_cause_structure(
            cause_name="cool",
            cause_type=CauseType.ACTION,
            object_name="steel",
            properties=[("temperature", "decrease")]
        )
        graph.create_cause_structure(
            cause_name="temperature",
            cause_type=CauseType.PROPERTY,
            object_name="steel",
            properties=[("hardness", "increase")]
        )

        # ═══ АНАЛИЗ: мужчина + энергия ══════════════════════════════════════
        result = graph.find_hypothetical_chains(
            object_name="man",
            target_property="energy"
        )
        print(format_full_analysis(result))

        print("\n\n" + "=" * 70)

        # ═══ АНАЛИЗ: сталь + твёрдость ══════════════════════════════════════
        result2 = graph.find_hypothetical_chains(
            object_name="cast_iron",
            target_property="hardness"
        )
        print(format_full_analysis(result2))

    finally:
        graph.close()
