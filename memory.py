import json
import os
from datetime import datetime, timezone

LEARNED_FILE = "learned_data.json"


def load_learned_data() -> list[dict]:
    if not os.path.exists(LEARNED_FILE):
        return []
    try:
        with open(LEARNED_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def save_learned_data(items: list[dict]) -> None:
    with open(LEARNED_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def build_memory_context(max_items: int = 25) -> str:
    items = load_learned_data()[-max_items:]
    if not items:
        return ""
    lines = [
        f"- [{item.get('category', 'fact')}] {item.get('content', '').strip()}"
        for item in items
        if item.get("content", "").strip()
    ]
    if not lines:
        return ""
    return (
        "زانیاری و خواستە فێربووەکانی پێشوو لە بەکارهێنەر (بە شێوەی سروشتی بەکاریان بهێنە ئەگەر پەیوەندیدار بن):\n"
        + "\n".join(lines)
    )


def extract_key_points_from_turn(
    client, model_name: str, user_msg: str, assistant_reply: str
) -> list[dict]:
    prompt = f"""
لەم گفتوگۆیەی خوارەوەدا، تەنها خاڵە گرنگ و بەردەوامەکان دەربهێنە کە شایەنی لەبیرمانن بۆ گفتوگۆکانی داهاتوو (وەک خواستی بەکارهێنەر، زانیاریی کەسی/پڕۆژە، یان ڕاستکردنەوەی هەڵە).
سڵاوی ئاسایی، پرسیاری کاتی، یان قسەی بێمانا مەهێنە. ئەگەر هیچ شتێکی گرنگی نوێ نییە، لیستێکی بەتاڵ [] بگەڕێنەرەوە.

تەنها JSON بگەڕێنەرەوە بەم شێوەیە:
[{{"category": "preference|fact|correction", "content": "کورتە و ڕوون"}}]

بەکارهێنەر: {user_msg}
یاریدەدەر: {assistant_reply}
"""
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
    )
    raw_text = (response.text or "").strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`").replace("json", "", 1).strip()

    try:
        extracted = json.loads(raw_text)
        return extracted if isinstance(extracted, list) else []
    except json.JSONDecodeError:
        return []


def store_new_learnings(
    client, model_name: str, user_msg: str, assistant_reply: str
) -> list[dict]:
    existing = load_learned_data()
    existing_contents = {item.get("content", "").strip() for item in existing}
    candidates = extract_key_points_from_turn(
        client, model_name, user_msg, assistant_reply
    )

    added = []
    for entry in candidates:
        content = str(entry.get("content", "")).strip()
        category = str(entry.get("category", "fact")).strip() or "fact"
        if content and content not in existing_contents:
            record = {
                "category": category,
                "content": content,
                "saved_at": datetime.now(timezone.utc).isoformat(),
            }
            existing.append(record)
            existing_contents.add(content)
            added.append(record)

    if added:
        save_learned_data(existing)
    return added