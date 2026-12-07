import os
import sys
import time
import pandas as pd
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance, PointStruct


def classify_configuration(text: str) -> str:
    t = text.lower()
    if "унф" in t or "наша фирма" in t:
        return "УНФ"
    if "зуп" in t or "зарплат" in t:
        return "ЗУП"
    if "erp" in t or "ерп" in t:
        return "ERP"
    if "комплексная автоматизация" in t or " ка " in t or "ка 2" in t:
        return "КА"
    if "розница" in t:
        return "Розница"
    if "бп" in t or "бухгалтер" in t:
        return "БП / Бухгалтерия"
    if "ут" in t or "управление торговлей" in t:
        return "УТ"
    return "Платформа / Общее"


def classify_category(text: str) -> str:
    t = text.lower()
    if "выбрать" in t or "запрос" in t:
        return "Запросы 1С"
    if "скд" in t or "компоновк" in t:
        return "СКД"
    if "регистр" in t:
        return "Регистры"
    if "блокировк" in t or "транзакц" in t or "ошибк" in t:
        return "Ошибки и транзакции"
    if "документ" in t or "проведен" in t:
        return "Документы и проведение"
    if "com" in t or "excel" in t or "http" in t or "обмен" in t or "интеграц" in t:
        return "Интеграция / COM / Excel"
    if "форм" in t or "интерфейс" in t or "управляемое приложение" in t:
        return "Интерфейс и формы"
    return "Разработка / Общее"


def detect_has_code(text: str) -> bool:
    markers = ("```", "ВЫБРАТЬ", "Процедура", "КонецПроцедуры", "Функция", "КонецФункции")
    return any(m in text for m in markers)


def prepare_records(csv_path: str):
    df = pd.read_csv(csv_path, keep_default_na=False)
    records = []
    for idx, row in df.iterrows():
        prompt = str(row.get("prompt", ""))
        solution = str(row.get("solution", ""))
        combined = f"{prompt}\n{solution}"
        records.append({
            "index": int(idx),
            "id": str(row.get("in_source_id", idx)),
            "source": str(row.get("source", "")),
            "title_snippet": prompt[:180].strip(),
            "configuration": classify_configuration(combined),
            "category": classify_category(combined),
            "prompt": prompt,
            "solution": solution,
            "think_process": str(row.get("think_process", "")),
            "has_code": detect_has_code(solution),
            "has_link": bool(row.get("has_link", False)),
            "is_answer_a_link": bool(row.get("is_answer_a_link", False)),
            "prompt_length": len(prompt),
            "solution_length": len(solution),
            "tags": str(row.get("tags", "[]")),
        })
    return records


def main(force_rebuild: bool = False):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "result_parsing_forums.csv")
    storage_path = os.path.join(base_dir, "qdrant_storage")
    collection_name = "onec_forum_archive"

    print("1. Чтение исходного архива форумов 1С...")
    t0 = time.time()
    records = prepare_records(csv_path)
    total = len(records)
    print(f"Загружено и классифицировано {total} записей за {time.time() - t0:.2f} сек.")

    client = QdrantClient(path=storage_path)
    if client.collection_exists(collection_name):
        existing_count = client.get_collection(collection_name).points_count
        if existing_count >= total and not force_rebuild:
            print(f"База '{collection_name}' уже содержит {existing_count} векторов. Пересоздание не требуется.")
            client.close()
            return
        client.delete_collection(collection_name)

    print("2. Загрузка модели векторизации cointegrated/rubert-tiny2...")
    model_name = "cointegrated/rubert-tiny2"
    try:
        model = SentenceTransformer(model_name, local_files_only=True)
    except Exception:
        model = SentenceTransformer(model_name)

    vector_size = model.get_sentence_embedding_dimension()
    client.create_collection(
        collection_name=collection_name,
        vectors_config={
            "prompt": VectorParams(size=vector_size, distance=Distance.COSINE),
            "solution": VectorParams(size=vector_size, distance=Distance.COSINE),
        },
    )

    print(f"3. Векторизация и сохранение {total} записей в Qdrant...")
    batch_size = 256
    t_start = time.time()

    for start in range(0, total, batch_size):
        end = min(start + batch_size, total)
        batch = records[start:end]

        prompts = [r["prompt"][:500] for r in batch]
        solutions = [r["solution"][:500] for r in batch]

        p_vecs = model.encode(prompts, batch_size=128, show_progress_bar=False)
        s_vecs = model.encode(solutions, batch_size=128, show_progress_bar=False)

        points = [
            PointStruct(
                id=start + idx,
                vector={
                    "prompt": p_vecs[idx].tolist(),
                    "solution": s_vecs[idx].tolist(),
                },
                payload=rec,
            )
            for idx, rec in enumerate(batch)
        ]
        client.upsert(collection_name=collection_name, points=points)

    print(f"Готово! Векторная база сохранена в '{storage_path}' ({total} векторов за {time.time() - t_start:.2f} сек.).")
    client.close()


if __name__ == "__main__":
    main(force_rebuild="--rebuild" in sys.argv)
