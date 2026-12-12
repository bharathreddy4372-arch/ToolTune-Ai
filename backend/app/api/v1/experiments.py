"""
Experiments and Optimization REST API endpoints for ToolTune.
Conforms to PRD Section 11.
"""

import asyncio
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from typing import Any, Dict, List, Optional

from backend.app.database import get_db
from backend.app.models.entities import (
    ExperimentModel,
    CandidateModel,
    ToolCollectionVersionModel,
    ToolDefinitionModel
)
from backend.app.schemas.api_schemas import (
    ExperimentCreate,
    ExperimentResponse,
    CandidateResponse
)
from backend.app.services.experiment_service import ExperimentService
from core.models import ToolCollection, ToolDefinition, Candidate, EvaluationMetrics
from core.exporter import ToolTuneExporter

router = APIRouter(prefix="/experiments", tags=["experiments"])


@router.post("", response_model=ExperimentResponse)
async def create_experiment(
    data: ExperimentCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    exp = ExperimentModel(
        project_id=data.projectId,
        name=data.name or "Optimization Experiment",
        tool_collection_version_id=data.toolCollectionVersionId,
        dataset_version_id=data.datasetVersionId,
        target_provider=data.targetModel.provider,
        target_model=data.targetModel.model,
        max_iterations=data.optimizer.maxIterations,
        candidates_per_iteration=data.optimizer.candidatesPerIteration,
        target_accuracy=data.optimizer.targetAccuracy,
        budget_limit=data.budget.maxEstimatedCost,
        status="queued"
    )
    db.add(exp)
    await db.commit()
    await db.refresh(exp)

    # Immediately trigger execution in background task
    background_tasks.add_task(ExperimentService.run_experiment_async, exp.id)
    return exp


@router.get("", response_model=List[ExperimentResponse])
async def list_experiments(project_id: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    query = select(ExperimentModel).order_by(ExperimentModel.created_at.desc())
    if project_id:
        query = query.where(ExperimentModel.project_id == project_id)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{experiment_id}", response_model=ExperimentResponse)
async def get_experiment(experiment_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ExperimentModel).where(ExperimentModel.id == experiment_id))
    exp = result.scalars().first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return exp


@router.post("/{experiment_id}/optimize")
async def trigger_optimize(
    experiment_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(ExperimentModel).where(ExperimentModel.id == experiment_id))
    exp = result.scalars().first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")

    exp.status = "queued"
    await db.commit()
    background_tasks.add_task(ExperimentService.run_experiment_async, exp.id)
    return {"message": "Optimization job queued", "experiment_id": exp.id, "status": "queued"}


@router.get("/{experiment_id}/candidates", response_model=List[CandidateResponse])
async def list_experiment_candidates(experiment_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(CandidateModel)
        .where(CandidateModel.experiment_id == experiment_id)
        .order_by(CandidateModel.iteration.asc(), CandidateModel.created_at.asc())
    )
    return result.scalars().all()


@router.get("/{experiment_id}/metrics")
async def get_experiment_metrics(experiment_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ExperimentModel).where(ExperimentModel.id == experiment_id))
    exp = result.scalars().first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")

    cand_result = await db.execute(
        select(CandidateModel)
        .where(CandidateModel.experiment_id == experiment_id)
        .order_by(CandidateModel.iteration.asc(), CandidateModel.created_at.asc())
    )
    candidates = cand_result.scalars().all()

    # Build progression curve (accuracy by iteration)
    progression = []
    for c in candidates:
        progression.append({
            "candidate_id": c.candidate_identifier,
            "iteration": c.iteration,
            "validation_accuracy": c.validation_accuracy,
            "macro_accuracy": c.validation_macro_accuracy,
            "no_tool_accuracy": c.validation_no_tool_accuracy,
            "status": c.status,
            "avg_tokens": c.validation_avg_tokens,
            "latency_ms": c.validation_avg_latency_ms
        })

    return {
        "experiment_id": exp.id,
        "status": exp.status,
        "stopping_reason": exp.stopping_reason,
        "total_cost": exp.total_cost,
        "summary": exp.summary_metrics,
        "progression": progression
    }


@router.get("/{experiment_id}/confusion")
async def get_experiment_confusion(experiment_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ExperimentModel).where(ExperimentModel.id == experiment_id))
    exp = result.scalars().first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")

    confusion_matrix = exp.summary_metrics.get("confusion_matrix", {})
    return {
        "experiment_id": exp.id,
        "confusion_matrix": confusion_matrix
    }


@router.get("/{experiment_id}/report")
async def get_experiment_report(experiment_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ExperimentModel).where(ExperimentModel.id == experiment_id))
    exp = result.scalars().first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")

    cand_result = await db.execute(
        select(CandidateModel)
        .where(CandidateModel.experiment_id == experiment_id)
        .order_by(CandidateModel.iteration.asc())
    )
    candidates = cand_result.scalars().all()

    best_cand = next((c for c in candidates if c.candidate_identifier == exp.best_candidate_id), None)
    base_cand = next((c for c in candidates if c.iteration == 0), None)

    # Fetch initial tools
    col_ver_res = await db.execute(
        select(ToolCollectionVersionModel)
        .options(selectinload(ToolCollectionVersionModel.tools))
        .where(ToolCollectionVersionModel.id == exp.tool_collection_version_id)
    )
    col_ver = col_ver_res.scalars().first()
    tools = [
        ToolDefinition(id=t.tool_identifier, name=t.name, description=t.description)
        for t in (col_ver.tools if col_ver else [])
    ]
    initial_col = ToolCollection(id=col_ver.id if col_ver else "col", name="Initial Tools", tools=tools)

    optimized_col = initial_col.with_descriptions(best_cand.descriptions if best_cand else {})

    # Generate Markdown Report
    summary = exp.summary_metrics or {}
    report_md = f"""# ToolTune Optimization & Evaluation Report
**Experiment Target:** `{exp.name}`
**Status:** `{exp.status}` | **Stopping Reason:** `{exp.stopping_reason or 'N/A'}` | **Total Cost:** `${exp.total_cost:.4f}`

## 1. Metric Performance Progression
- **Validation Accuracy:** Baseline {summary.get('baseline_val_accuracy', 0)}% -> Optimized {summary.get('optimized_val_accuracy', 0)}% ({summary.get('val_accuracy_lift', 0):+0.1f} pp)
- **Held-Out Test Accuracy:** Baseline {summary.get('baseline_test_accuracy', 0)}% -> Optimized {summary.get('final_test_accuracy', 0)}% ({summary.get('test_accuracy_lift', 0):+0.1f} pp)
- **Total Candidates Evaluated:** {summary.get('total_candidates', len(candidates))}

## 2. Best Optimized Descriptions (Candidate `{exp.best_candidate_id}`)
"""
    if best_cand:
        for t_id, desc in best_cand.descriptions.items():
            report_md += f"\n### `{t_id}`\n{desc}\n"

    return {"experiment_id": exp.id, "report_markdown": report_md}


@router.get("/{experiment_id}/export")
async def export_experiment_artifacts(
    experiment_id: str,
    format_type: str = "openai",
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(ExperimentModel).where(ExperimentModel.id == experiment_id))
    exp = result.scalars().first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")

    cand_result = await db.execute(
        select(CandidateModel)
        .where(CandidateModel.experiment_id == experiment_id)
        .where(CandidateModel.candidate_identifier == exp.best_candidate_id)
    )
    best_cand = cand_result.scalars().first()

    col_ver_res = await db.execute(
        select(ToolCollectionVersionModel)
        .options(selectinload(ToolCollectionVersionModel.tools))
        .where(ToolCollectionVersionModel.id == exp.tool_collection_version_id)
    )
    col_ver = col_ver_res.scalars().first()

    tools = []
    if col_ver:
        for t in col_ver.tools:
            opt_desc = best_cand.descriptions.get(t.tool_identifier, t.description) if best_cand else t.description
            tools.append(ToolDefinition(
                id=t.tool_identifier,
                name=t.name,
                description=opt_desc,
                parameters=t.schema_json or {},
                category=t.category,
                tags=t.tags or []
            ))

    col = ToolCollection(
        id=col_ver.id if col_ver else "opt_col",
        name=f"Optimized Collection ({exp.best_candidate_id})",
        version="2.0.0",
        tools=tools
    )

    if format_type == "openai":
        return ToolTuneExporter.to_openai_tools(col)
    return col.model_dump()
