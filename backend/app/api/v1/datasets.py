"""
Benchmark Datasets REST API endpoints for ToolTune.
Conforms to PRD Section 11.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from typing import Any, Dict, List

from backend.app.database import get_db
from backend.app.models.entities import (
    DatasetModel,
    DatasetVersionModel,
    TestCaseModel
)
from backend.app.schemas.api_schemas import DatasetCreate
from core.dataset import DatasetManager
from core.models import TestCase

router = APIRouter(tags=["datasets"])


@router.post("/projects/{project_id}/datasets")
async def create_dataset(
    project_id: str,
    data: DatasetCreate,
    db: AsyncSession = Depends(get_db)
):
    dataset = DatasetModel(
        project_id=project_id,
        name=data.name
    )
    db.add(dataset)
    await db.flush()

    ds_ver = DatasetVersionModel(
        dataset_id=dataset.id,
        version_number="1.0.0"
    )
    db.add(ds_ver)
    await db.flush()

    if data.test_cases:
        for tc in data.test_cases:
            tc_model = TestCaseModel(
                dataset_version_id=ds_ver.id,
                query_id=tc.query_id,
                query=tc.query,
                expected_tools=tc.expected_tools,
                expected_behavior=tc.expected_behavior,
                category=tc.category,
                difficulty=tc.difficulty,
                split=tc.split,
                metadata_json=tc.metadata_json or {}
            )
            db.add(tc_model)

    await db.commit()
    return {
        "dataset_id": dataset.id,
        "version_id": ds_ver.id,
        "name": dataset.name,
        "version": ds_ver.version_number
    }


@router.get("/projects/{project_id}/datasets")
async def list_datasets(project_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(DatasetModel)
        .options(selectinload(DatasetModel.versions))
        .where(DatasetModel.project_id == project_id)
    )
    datasets = result.scalars().all()
    return [
        {
            "id": d.id,
            "name": d.name,
            "created_at": d.created_at,
            "versions": [{"id": v.id, "version_number": v.version_number} for v in d.versions]
        }
        for d in datasets
    ]


@router.get("/dataset-versions/{version_id}/cases")
async def list_dataset_cases(
    version_id: str,
    split: str = None,
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    query = select(TestCaseModel).where(TestCaseModel.dataset_version_id == version_id)
    if split:
        query = query.where(TestCaseModel.split == split)
    query = query.offset(offset).limit(limit)

    result = await db.execute(query)
    cases = result.scalars().all()
    return [
        {
            "id": c.id,
            "query_id": c.query_id,
            "query": c.query,
            "expected_tools": c.expected_tools,
            "expected_behavior": c.expected_behavior,
            "category": c.category,
            "difficulty": c.difficulty,
            "split": c.split
        }
        for c in cases
    ]


@router.get("/dataset-versions/{version_id}/summary")
async def get_dataset_summary(version_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(TestCaseModel).where(TestCaseModel.dataset_version_id == version_id)
    )
    cases = result.scalars().all()
    if not cases:
        raise HTTPException(status_code=404, detail="Dataset version not found or has no cases")

    test_cases = [
        TestCase(
            query_id=c.query_id,
            query=c.query,
            expected_tool_ids=c.expected_tools or [],
            expected_behavior=c.expected_behavior,
            category=c.category,
            difficulty=c.difficulty,
            split=c.split,
            metadata=c.metadata_json or {}
        )
        for c in cases
    ]
    dm = DatasetManager(test_cases)
    return {
        "validation_status": dm.validate_splits(),
        "summary": dm.summary()
    }
