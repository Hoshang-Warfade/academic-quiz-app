"""Run against Workers AI with backend/.env, using only these synthetic examples."""

import asyncio
import json
from pathlib import Path

from app.config import Settings
from app.services.scoring_service import normalize_answer
from app.services.semantic_evaluation import MODEL, POOLING, SemanticEvaluationError, cosine_similarity, embed_texts

EXAMPLES = [
    ("DBMS", "Why does an index help reads and cost writes?",
     "An index speeds lookups and adds write work because the index must be updated.",
     ["A lookup can avoid scanning rows, but writes also maintain the index.",
      "An index speeds up lookups.",
      "Indexes encrypt rows on disk.",
      "An index speeds lookups and adds no write work because the index never needs updating."]),
    ("DBMS", "What does atomicity mean?",
     "Atomicity means that the operations in a transaction all commit or all roll back.",
     ["A transaction succeeds as a whole or its changes are undone as a whole.",
      "On failure, operations can roll back.",
      "Atomicity orders rows alphabetically.",
      "Atomicity means some operations in a transaction can commit even when the rest roll back."]),
    ("OS", "Why do page faults occur?",
     "A page fault occurs when a process accesses a virtual page that is not resident in physical memory.",
     ["Referencing a virtual-memory page absent from RAM triggers a page fault.",
      "A page fault involves a virtual-memory access.",
      "A fault occurs when a keyboard buffer fills.",
      "A page fault occurs only when the virtual page is already resident in physical memory."]),
    ("OS", "What is deadlock?",
     "Deadlock occurs when processes wait on resources held by each other and none can proceed.",
     ["Tasks block permanently because each needs a resource another blocked task holds.",
      "Processes are waiting for resources.",
      "Deadlock is a method for compressing files.",
      "Deadlock occurs when processes wait on resources held by each other but all can still proceed."]),
    ("Networking", "Why does TCP use sequence numbers?",
     "TCP sequence numbers let the receiver detect missing bytes and put data back in order.",
     ["They identify positions in the byte stream so gaps can be detected and delivery ordered.",
      "They tell the receiver what order the bytes belong in.",
      "They provide the Wi-Fi encryption key.",
      "TCP sequence numbers do not help the receiver detect missing bytes or put data back in order."]),
    ("Networking", "What does DNS resolve?",
     "DNS commonly resolves domain names to IP addresses.",
     ["It looks up the network address associated with a domain name.",
      "DNS looks up domain information.",
      "DNS retransmits lost TCP packets.",
      "DNS does not resolve domain names to IP addresses."]),
    ("Programming", "What does a base case do in recursion?",
     "A base case stops recursive calls when the simplest input is reached.",
     ["The terminating branch returns a value without recursing again.",
      "It handles the simplest input.",
      "It automatically gives a recursive function more memory.",
      "A base case never stops recursive calls when the simplest input is reached."]),
    ("Programming", "When is binary search applicable?",
     "Binary search needs ordered data and halves the search range at every step.",
     ["On sorted inputs, compare with the midpoint and discard the impossible half.",
      "Binary search needs ordered data.",
      "Use binary search to reverse an array.",
      "Binary search needs unordered data and never halves the search range."]),
]
LABELS = ("paraphrase", "partial", "incorrect", "misleading")


async def main():
    env_file = Path(__file__).resolve().parents[1] / ".env"
    settings = Settings(_env_file=env_file, MONGODB_URL="mongodb://127.0.0.1", SECRET_KEY="experiment-unused", DEBUG=False)
    texts = [text for _, _, reference, answers in EXAMPLES for text in [reference, *answers]]
    vectors = []
    for offset in range(0, len(texts), 20):
        vectors.extend(await embed_texts(texts[offset:offset + 20], settings=settings))
    print(json.dumps({"model": MODEL, "pooling": POOLING, "requests": 2, "embedded_texts": len(vectors)}))
    for number, (area, question, reference, answers) in enumerate(EXAMPLES, 1):
        start = (number - 1) * 5
        print(json.dumps({
            "item": number, "area": area, "question": question,
            "similarity": {label: round(cosine_similarity(vectors[start], vectors[start + i]), 4)
                           for i, label in enumerate(LABELS, 1)},
            "exact_match": {label: normalize_answer(reference) == normalize_answer(answer)
                            for label, answer in zip(LABELS, answers)},
        }))


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except SemanticEvaluationError as exc:
        raise SystemExit(f"Cloudflare experiment failed (status {exc.status}): {exc}") from None
