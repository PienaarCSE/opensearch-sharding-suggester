from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.engine import calculate_recommendation
from backend.cat_indices_parser import parse_cat_indices
from backend.instance_types import INSTANCE_TYPES, CATEGORIES, get_instance_types_by_category
from backend.models import (
    RecommendationRequest,
    RecommendationResponse,
    MultiIndexRequest,
    MultiIndexResponse,
)

app = FastAPI(title="OpenSearch Sharding Suggester")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/instance-types")
def list_instance_types():
    """Return available OpenSearch instance types grouped by category, then by family.

    Filters out legacy generations (below m5, r5, c5, i3).
    """
    # Families to exclude (older than m5/r5/c5/i3)
    excluded_families = {
        "r3", "r4", "m3", "m4", "c4", "i2", "t2",
    }

    result = {}
    for name, spec in sorted(INSTANCE_TYPES.items()):
        family = name.split(".")[0]  # e.g., "r7g", "or2"
        if family in excluded_families:
            continue

        category_label = CATEGORIES.get(spec.category, spec.category)

        if category_label not in result:
            result[category_label] = {}

        # Group by family within category
        family_upper = family.upper()  # e.g., "R7G", "OR2"
        if family_upper not in result[category_label]:
            result[category_label][family_upper] = []

        result[category_label][family_upper].append({
            "name": name,
            "memory_gb": spec.memory_gb,
            "vcpus": spec.vcpus,
            "storage_gb": spec.storage_gb,
        })

    return result


@app.post("/api/recommend", response_model=RecommendationResponse)
def recommend(request: RecommendationRequest) -> RecommendationResponse:
    """Accept cluster parameters and return sharding recommendations.

    FastAPI/Pydantic handles 422 for invalid requests automatically.
    Requirements: 10.1, 10.2, 10.3
    """
    return calculate_recommendation(request)


@app.post("/api/recommend-multi", response_model=MultiIndexResponse)
def recommend_multi(request: MultiIndexRequest) -> MultiIndexResponse:
    """Accept cluster config + multiple indices and return per-index + cluster-wide recommendations."""
    from backend.engine import calculate_multi_index_recommendation
    return calculate_multi_index_recommendation(request)


from pydantic import BaseModel


class CatIndicesRequest(BaseModel):
    raw_text: str


@app.post("/api/parse-cat-indices")
def parse_cat_indices_endpoint(request: CatIndicesRequest):
    """Parse raw _cat/indices output and return per-pattern statistics.

    Accepts the text output from: GET _cat/indices?v&s=store.size:desc
    Returns grouped index patterns with average daily ingestion rates.
    """
    import logging
    logger = logging.getLogger("uvicorn")
    text = request.raw_text
    lines = text.strip().splitlines()
    logger.info(f"parse-cat-indices: received {len(lines)} lines, first 3: {lines[:3]}")
    result = parse_cat_indices(text)
    logger.info(f"parse-cat-indices: found {len(result)} patterns")
    return result


class ISMPolicyRequest(BaseModel):
    raw_text: str


@app.post("/api/parse-ism-policy")
def parse_ism_policy_endpoint(request: ISMPolicyRequest):
    """Parse ISM policy JSON and return rollover/retention configurations."""
    from backend.ism_parser import parse_ism_policies
    return parse_ism_policies(request.raw_text)
