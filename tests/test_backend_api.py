"""
Integration test suite for ToolTune FastAPI backend.
Conforms to PRD Section 11 and 15.
"""

import pytest
from httpx import AsyncClient, ASGITransport
from backend.app.main import app
from backend.app.database import init_db, AsyncSessionLocal
from backend.app.services.seed_service import seed_initial_data


@pytest.fixture(autouse=True)
async def setup_test_db():
    await init_db()
    async with AsyncSessionLocal() as session:
        await seed_initial_data(session)


@pytest.mark.asyncio
async def test_health_check():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.get("/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "healthy"
        assert data["service"] == "tooltune-backend"


@pytest.mark.asyncio
async def test_seeded_data_and_project_apis():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Trigger startup lifespan manually or via request
        await ac.get("/health")

        # 1. Projects
        res = await ac.get("/api/v1/projects")
        assert res.status_code == 200
        projects = res.json()
        assert len(projects) >= 1
        project_id = projects[0]["id"]

        # 2. Tool Collections
        res_tools = await ac.get(f"/api/v1/projects/{project_id}/tool-collections")
        assert res_tools.status_code == 200
        collections = res_tools.json()
        assert len(collections) >= 1
        col_ver_id = collections[0]["versions"][0]["id"]

        # 3. Retrieve tool definitions
        res_ver = await ac.get(f"/api/v1/tool-versions/{col_ver_id}")
        assert res_ver.status_code == 200
        tool_data = res_ver.json()
        assert len(tool_data["tools"]) == 10
        tool_names = [t["name"] for t in tool_data["tools"]]
        assert "search_web" in tool_names
        assert "get_stock_price" in tool_names

        # 4. Datasets
        res_ds = await ac.get(f"/api/v1/projects/{project_id}/datasets")
        assert res_ds.status_code == 200
        datasets = res_ds.json()
        assert len(datasets) >= 1
        ds_ver_id = datasets[0]["versions"][0]["id"]

        # 5. Dataset summary (200 test cases)
        res_summary = await ac.get(f"/api/v1/dataset-versions/{ds_ver_id}/summary")
        assert res_summary.status_code == 200
        summary_data = res_summary.json()
        assert summary_data["summary"]["total_cases"] == 200

        # 6. Create experiment
        exp_payload = {
            "projectId": project_id,
            "name": "Integration Test Experiment",
            "toolCollectionVersionId": col_ver_id,
            "datasetVersionId": ds_ver_id,
            "targetModel": {
                "provider": "simulated",
                "model": "simulated-agent-v1",
                "temperature": 0.0
            },
            "optimizer": {
                "maxIterations": 1,
                "candidatesPerIteration": 1,
                "targetAccuracy": 95.0
            },
            "budget": {
                "currency": "USD",
                "maxEstimatedCost": 10.0
            }
        }
        res_exp = await ac.post("/api/v1/experiments", json=exp_payload)
        assert res_exp.status_code == 200
        exp_data = res_exp.json()
        assert "id" in exp_data
        assert exp_data["status"] in ["queued", "running", "completed"]
