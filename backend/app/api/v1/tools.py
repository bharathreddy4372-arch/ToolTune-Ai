"""
Tool Collections and Definitions REST API endpoints for ToolTune.
Conforms to PRD Section 11.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from typing import Any, Dict, List

from backend.app.database import get_db
from backend.app.models.entities import (
    ToolCollectionModel,
    ToolCollectionVersionModel,
    ToolDefinitionModel
)
from backend.app.schemas.api_schemas import (
    ToolCollectionCreate,
    ToolCollectionVersionResponse
)
from core.models import ToolCollection, ToolDefinition
from core.exporter import ToolTuneExporter

router = APIRouter(tags=["tools"])


@router.post("/projects/{project_id}/tool-collections")
async def create_tool_collection(
    project_id: str,
    data: ToolCollectionCreate,
    db: AsyncSession = Depends(get_db)
):
    collection = ToolCollectionModel(
        project_id=project_id,
        name=data.name
    )
    db.add(collection)
    await db.flush()

    col_ver = ToolCollectionVersionModel(
        collection_id=collection.id,
        version_number="1.0.0"
    )
    db.add(col_ver)
    await db.flush()

    if data.tools:
        for t in data.tools:
            t_def = ToolDefinitionModel(
                collection_version_id=col_ver.id,
                tool_identifier=t.tool_identifier,
                name=t.name,
                description=t.description,
                schema_json=t.schema_json or {},
                category=t.category or "general",
                tags=t.tags or []
            )
            db.add(t_def)

    await db.commit()
    return {
        "collection_id": collection.id,
        "version_id": col_ver.id,
        "name": collection.name,
        "version": col_ver.version_number
    }


@router.get("/projects/{project_id}/tool-collections")
async def list_tool_collections(project_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ToolCollectionModel)
        .options(selectinload(ToolCollectionModel.versions))
        .where(ToolCollectionModel.project_id == project_id)
    )
    collections = result.scalars().all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "created_at": c.created_at,
            "versions": [{"id": v.id, "version_number": v.version_number} for v in c.versions]
        }
        for c in collections
    ]


@router.get("/tool-versions/{version_id}")
async def get_tool_version(version_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ToolCollectionVersionModel)
        .options(selectinload(ToolCollectionVersionModel.tools))
        .where(ToolCollectionVersionModel.id == version_id)
    )
    ver = result.scalars().first()
    if not ver:
        raise HTTPException(status_code=404, detail="Tool version not found")

    return {
        "id": ver.id,
        "collection_id": ver.collection_id,
        "version_number": ver.version_number,
        "created_at": ver.created_at,
        "tools": [
            {
                "id": t.id,
                "tool_identifier": t.tool_identifier,
                "name": t.name,
                "description": t.description,
                "parameters": t.schema_json,
                "category": t.category,
                "tags": t.tags
            }
            for t in ver.tools
        ]
    }


@router.post("/tool-versions/{version_id}/export")
async def export_tool_version(
    version_id: str,
    format_type: str = "openai",
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(ToolCollectionVersionModel)
        .options(selectinload(ToolCollectionVersionModel.tools))
        .where(ToolCollectionVersionModel.id == version_id)
    )
    ver = result.scalars().first()
    if not ver:
        raise HTTPException(status_code=404, detail="Tool version not found")

    tools = [
        ToolDefinition(
            id=t.tool_identifier,
            name=t.name,
            description=t.description,
            parameters=t.schema_json or {},
            category=t.category,
            tags=t.tags or []
        )
        for t in ver.tools
    ]
    col = ToolCollection(id=ver.id, name=f"Tools {ver.version_number}", tools=tools)

    if format_type == "openai":
        return ToolTuneExporter.to_openai_tools(col)
    return col.model_dump()
