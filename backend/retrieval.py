"""Small, inspectable BM25-like lexical retrieval implementation."""
from collections import Counter
import math
import re

STOP = set("a an and are as at be by can could do does for from give how i in is it me of on or please should so tell than that the them then there these this to use was what when where which who why will with would you your explain compare example simple terms about describe show difference summarize".split())

def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[^\W_]+", text.lower(), re.UNICODE)
    return [word[:-1] if len(word) > 4 and word.endswith("s") else word
            for word in tokens if len(word) > 1 and word not in STOP]

def retrieve(question: str, documents: list[dict], limit: int = 4) -> list[dict]:
    terms = set(tokenize(question))
    if not terms:
        return []
    entries = [
        {**chunk, "docId": doc["id"], "docName": doc["name"]}
        for doc in documents for chunk in doc["chunks"]
    ]
    if not entries:
        return []
    counts = [Counter(tokenize(entry["label"] + " " + entry["text"])) for entry in entries]
    average_length = max(1, sum(sum(c.values()) for c in counts) / len(counts))
    idf = {
        term: math.log(1 + (len(entries) - sum(term in c for c in counts) + 0.5)
                       / (sum(term in c for c in counts) + 0.5))
        for term in terms
    }
    scored = []
    for entry, counts_for_doc in zip(entries, counts):
        length = sum(counts_for_doc.values())
        score = sum(
            idf[t] * (counts_for_doc[t] * 2.2)
            / (counts_for_doc[t] + 1.2 * (0.25 + 0.75 * length / average_length))
            for t in terms if counts_for_doc[t]
        )
        if score > 0:
            scored.append({**entry, "score": score})
    return sorted(scored, key=lambda x: x["score"], reverse=True)[:limit]

def extractive_answer(sources: list[dict], question: str) -> tuple[str, list[dict]]:
    if not sources:
        return ("I couldn't find relevant information in your study materials. "
                "Try asking about a topic in the notes or adding another document.", [])
    chosen = sources[:2] if re.search(r"compare|difference|\bvs\b|versus", question, re.I) else sources[:1]
    answer = "Here's what your study material says:\n\n" + "\n\n".join(
        f"{source['text']} [{i}]" for i, source in enumerate(chosen, start=1)
    )
    return answer, chosen
