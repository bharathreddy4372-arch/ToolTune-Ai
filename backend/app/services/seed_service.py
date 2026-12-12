"""
Pre-seeding service for ToolTune.
Populates default workspace, initial 10-tool collection, and 200 benchmark test cases.
"""

import json
from pathlib import Path
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.models.entities import (
    Workspace,
    Project,
    ToolCollectionModel,
    ToolCollectionVersionModel,
    ToolDefinitionModel,
    DatasetModel,
    DatasetVersionModel,
    TestCaseModel
)


async def seed_initial_data(session: AsyncSession):
    # Check if default workspace already exists
    ws_result = await session.execute(select(Workspace).where(Workspace.id == "ws_default"))
    ws = ws_result.scalars().first()
    if not ws:
        ws = Workspace(id="ws_default", name="Primary Engineering Workspace", owner_id="default_user")
        session.add(ws)
        await session.flush()

    # Check default project
    proj_result = await session.execute(select(Project).where(Project.name == "Agent Reliability Project"))
    project = proj_result.scalars().first()
    if not project:
        project = Project(
            id="proj_default",
            workspace_id="ws_default",
            name="Agent Reliability Project",
            description="Production benchmark and tool description optimization for agent tool routing."
        )
        session.add(project)
        await session.flush()

    # Seed 10 tools from benchmark_data/tools_v1.json
    tools_file = Path("benchmark_data/tools_v1.json")
    if tools_file.exists():
        col_result = await session.execute(select(ToolCollectionModel).where(ToolCollectionModel.project_id == project.id))
        collection = col_result.scalars().first()
        if not collection:
            with open(tools_file, "r", encoding="utf-8") as f:
                tools_data = json.load(f)

            collection = ToolCollectionModel(
                id="col_default",
                project_id=project.id,
                name=tools_data.get("name", "Standard Agent Toolset")
            )
            session.add(collection)
            await session.flush()

            col_ver = ToolCollectionVersionModel(
                id="col_ver_default",
                collection_id=collection.id,
                version_number="1.0.0",
                content_hash="v1_baseline"
            )
            session.add(col_ver)
            await session.flush()

            for t in tools_data.get("tools", []):
                t_def = ToolDefinitionModel(
                    collection_version_id=col_ver.id,
                    tool_identifier=t["id"],
                    name=t["name"],
                    description=t["description"],
                    schema_json=t.get("parameters", {}),
                    category=t.get("category", "general"),
                    tags=t.get("tags", [])
                )
                session.add(t_def)
            await session.flush()

    # Seed 200 benchmark test cases from benchmark_data/benchmark_queries.json
    queries_file = Path("benchmark_data/benchmark_queries.json")
    if queries_file.exists():
        ds_result = await session.execute(select(DatasetModel).where(DatasetModel.project_id == project.id))
        dataset = ds_result.scalars().first()
        if not dataset:
            with open(queries_file, "r", encoding="utf-8") as f:
                queries_data = json.load(f)

            dataset = DatasetModel(
                id="ds_default",
                project_id=project.id,
                name="Standard Agent Benchmark"
            )
            session.add(dataset)
            await session.flush()

            ds_ver = DatasetVersionModel(
                id="ds_ver_default",
                dataset_id=dataset.id,
                version_number="1.0.0",
                content_hash="v1_200_queries"
            )
            session.add(ds_ver)
            await session.flush()

            for q in queries_data:
                tc = TestCaseModel(
                    dataset_version_id=ds_ver.id,
                    query_id=q["query_id"],
                    query=q["query"],
                    expected_tools=q.get("expected_tool_ids", []),
                    expected_behavior=q.get("expected_behavior", "TOOL_CALL"),
                    category=q.get("category", "general"),
                    difficulty=q.get("difficulty", "medium"),
                    split=q.get("split", "train"),
                    metadata_json=q.get("metadata", {})
                )
                session.add(tc)
            await session.flush()

    await session.commit()
