"""Recurring complaint intelligence using TF-IDF + cosine similarity.

Detects repeated maintenance issues within the same apartment block inside a
configurable rolling window (default: 7 days) by comparing complaint text
similarity and category alignment—avoiding naive raw counts.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models.complaint import Complaint


def detect_recurring_issues(
    db: Session,
    window_days: int | None = None,
    similarity_threshold: float | None = None,
) -> dict:
    window = window_days if window_days is not None else settings.RECURRING_WINDOW_DAYS
    threshold = (
        similarity_threshold
        if similarity_threshold is not None
        else settings.RECURRING_SIMILARITY_THRESHOLD
    )
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=window)

    recent_complaints: List[Complaint] = (
        db.query(Complaint)
        .options(joinedload(Complaint.block), joinedload(Complaint.resident))
        .filter(Complaint.created_at >= cutoff)
        .order_by(Complaint.created_at.desc())
        .all()
    )

    # Group by apartment block
    by_block: dict[int, List[Complaint]] = defaultdict(list)
    for c in recent_complaints:
        by_block[c.block_id].append(c)

    clusters: List[dict] = []
    cluster_id = 1

    for block_id, items in by_block.items():
        if len(items) < 2:
            continue

        texts = [f"{c.title} {c.description}" for c in items]
        try:
            vectorizer = TfidfVectorizer(
                stop_words="english",
                ngram_range=(1, 2),
                min_df=1,
            )
            tfidf_matrix = vectorizer.fit_transform(texts)
            sim_matrix = cosine_similarity(tfidf_matrix)
        except ValueError:
            continue

        # Connected components clustering where edge exists if:
        #   cosine_sim >= threshold OR (same category AND cosine_sim >= threshold * 0.55)
        n = len(items)
        adj: dict[int, set[int]] = {i: set() for i in range(n)}
        pair_sims: dict[tuple[int, int], float] = {}

        for i in range(n):
            for j in range(i + 1, n):
                sim = float(sim_matrix[i, j])
                same_cat = items[i].final_category == items[j].final_category
                if sim >= threshold or (same_cat and sim >= threshold * 0.55):
                    adj[i].add(j)
                    adj[j].add(i)
                    pair_sims[(i, j)] = sim

        visited: set[int] = set()
        for start in range(n):
            if start in visited or not adj[start]:
                continue
            stack = [start]
            component: List[int] = []
            while stack:
                node = stack.pop()
                if node in visited:
                    continue
                visited.add(node)
                component.append(node)
                for nxt in adj[node]:
                    if nxt not in visited:
                        stack.append(nxt)

            if len(component) < 2:
                continue

            comp_items = [items[idx] for idx in sorted(component)]
            comp_sims = [
                sim
                for (i, j), sim in pair_sims.items()
                if i in component and j in component
            ]
            avg_sim = round(sum(comp_sims) / max(len(comp_sims), 1), 3)

            # Determine dominant category
            cat_counts: dict[str, int] = defaultdict(int)
            for ci in comp_items:
                cat_counts[ci.final_category] += 1
            dominant_category = max(cat_counts.items(), key=lambda kv: kv[1])[0]

            # Severity based on count & urgency
            has_critical = any(ci.urgency.value == "Critical" for ci in comp_items)
            if len(comp_items) >= 4 or has_critical:
                severity = "High"
            elif len(comp_items) >= 3:
                severity = "Medium"
            else:
                severity = "Watch"

            block = comp_items[0].block
            clusters.append(
                {
                    "cluster_id": f"REC-{cluster_id:03d}",
                    "block_id": block.id,
                    "block_name": block.name,
                    "block_code": block.code,
                    "category": dominant_category,
                    "complaint_count": len(comp_items),
                    "affected_units": sorted({ci.unit_number for ci in comp_items}),
                    "avg_similarity": avg_sim,
                    "severity": severity,
                    "summary": (
                        f"{len(comp_items)} similar {dominant_category.lower()} reports "
                        f"in {block.name} over the last {window} days"
                    ),
                    "complaints": [
                        {
                            "id": ci.id,
                            "reference_code": ci.reference_code,
                            "title": ci.title,
                            "unit_number": ci.unit_number,
                            "status": ci.status.value,
                            "urgency": ci.urgency.value,
                            "created_at": ci.created_at.isoformat(),
                        }
                        for ci in comp_items
                    ],
                }
            )
            cluster_id += 1

    clusters.sort(key=lambda c: (-c["complaint_count"], -c["avg_similarity"]))

    # Also provide frequently affected blocks & recurring categories summary
    cat_summary: dict[str, int] = defaultdict(int)
    block_summary: dict[str, int] = defaultdict(int)
    for cl in clusters:
        cat_summary[cl["category"]] += cl["complaint_count"]
        block_summary[cl["block_name"]] += cl["complaint_count"]

    return {
        "window_days": window,
        "similarity_threshold": threshold,
        "total_recent_complaints": len(recent_complaints),
        "total_clusters": len(clusters),
        "clusters": clusters,
        "recurring_by_category": [
            {"category": k, "count": v}
            for k, v in sorted(cat_summary.items(), key=lambda kv: -kv[1])
        ],
        "affected_blocks": [
            {"block_name": k, "count": v}
            for k, v in sorted(block_summary.items(), key=lambda kv: -kv[1])
        ],
    }
