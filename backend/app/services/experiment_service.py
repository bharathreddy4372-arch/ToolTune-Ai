"""
Asynchronous Experiment Execution Service for ToolTune.
Conforms to PRD Section 5.4, 5.7, 5.8, 7, and 11.
"""

import asyncio
import time
from typing import Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from backend.app.database import AsyncSessionLocal
from backend.app.models.entities import (
    ExperimentModel,
    CandidateModel,
    ToolCollectionVersionModel,
    DatasetVersionModel
)
from core.models import ToolCollection, ToolDefinition, TestCase, RegressionPolicy
from core.evaluator import ToolEvaluator
from core.optimizer import OptimizationEngine
from core.exporter import ToolTuneExporter
from core.providers.simulated import SimulatedProvider
from core.providers.openai_provider import OpenAIProvider


class ExperimentService:
    @staticmethod
    def _get_provider(provider_name: str, model_name: str, api_key: Optional[str] = None):
        if provider_name.lower() == "openai":
            return OpenAIProvider(api_key=api_key, model_name=model_name)
        return SimulatedProvider(model_name=model_name)

    @classmethod
    async def run_experiment_async(cls, experiment_id: str):
        """
        Background worker task executing full optimization experiment.
        Updates database state transactionally at every milestone.
        """
        async with AsyncSessionLocal() as session:
            # 1. Load experiment record
            exp_result = await session.execute(
                select(ExperimentModel).where(ExperimentModel.id == experiment_id)
            )
            experiment = exp_result.scalars().first()
            if not experiment:
                return

            experiment.status = "running"
            await session.commit()

            try:
                # 2. Load tool collection version & definitions
                col_ver_res = await session.execute(
                    select(ToolCollectionVersionModel)
                    .options(selectinload(ToolCollectionVersionModel.tools))
                    .where(ToolCollectionVersionModel.id == experiment.tool_collection_version_id)
                )
                col_ver = col_ver_res.scalars().first()

                # 3. Load dataset version & test cases
                ds_ver_res = await session.execute(
                    select(DatasetVersionModel)
                    .options(selectinload(DatasetVersionModel.test_cases))
                    .where(DatasetVersionModel.id == experiment.dataset_version_id)
                )
                ds_ver = ds_ver_res.scalars().first()

                if not col_ver or not ds_ver:
                    experiment.status = "failed"
                    experiment.stopping_reason = "Missing tool collection or dataset snapshot"
                    await session.commit()
                    return

                # Convert to core models
                tools_list = [
                    ToolDefinition(
                        id=t.tool_identifier,
                        name=t.name,
                        description=t.description,
                        parameters=t.schema_json or {},
                        category=t.category,
                        tags=t.tags or []
                    )
                    for t in col_ver.tools
                ]
                initial_tools = ToolCollection(
                    id=col_ver.id,
                    name=f"Collection {col_ver.version_number}",
                    version=col_ver.version_number,
                    tools=tools_list
                )

                test_cases_list = [
                    TestCase(
                        query_id=tc.query_id,
                        query=tc.query,
                        expected_tool_ids=tc.expected_tools or [],
                        expected_behavior=tc.expected_behavior,
                        category=tc.category,
                        difficulty=tc.difficulty,
                        split=tc.split,
                        metadata=tc.metadata_json or {}
                    )
                    for tc in ds_ver.test_cases
                ]

                train_cases = [c for c in test_cases_list if c.split == "train"]
                val_cases = [c for c in test_cases_list if c.split == "validation"]
                test_cases = [c for c in test_cases_list if c.split == "test"]

                provider = cls._get_provider(
                    experiment.target_provider,
                    experiment.target_model
                )

                engine = OptimizationEngine(
                    provider=provider,
                    max_iterations=experiment.max_iterations,
                    candidates_per_iteration=experiment.candidates_per_iteration,
                    target_accuracy=experiment.target_accuracy,
                    max_budget=experiment.budget_limit
                )

                # Run optimization
                result = await engine.run_optimization(
                    initial_tools=initial_tools,
                    train_cases=train_cases,
                    val_cases=val_cases,
                    test_cases=test_cases
                )

                # Save all candidates to DB
                for cand in result["all_candidates"]:
                    vm = cand.validation_metrics
                    tm = cand.test_metrics
                    cand_model = CandidateModel(
                        experiment_id=experiment.id,
                        candidate_identifier=cand.candidate_id,
                        iteration=cand.iteration,
                        parent_candidate_id=cand.parent_candidate_id,
                        descriptions=cand.descriptions,
                        diff_summary=cand.diff_summary,
                        validation_accuracy=vm.accuracy if vm else None,
                        validation_macro_accuracy=vm.macro_accuracy if vm else None,
                        validation_no_tool_accuracy=vm.no_tool_accuracy if vm else None,
                        validation_avg_latency_ms=vm.avg_latency_ms if vm else None,
                        validation_avg_tokens=vm.avg_tokens_per_query if vm else None,
                        test_accuracy=tm.accuracy if tm else None,
                        status=cand.status,
                        rejection_reason=cand.rejection_reason
                    )
                    session.add(cand_model)

                best_c = result["best_candidate"]
                base_c = result["baseline_candidate"]

                # Update experiment summary metrics
                experiment.best_candidate_id = best_c.candidate_id
                experiment.status = "completed"
                experiment.stopping_reason = result["stopping_reason"]
                experiment.total_cost = result["total_cost"]
                experiment.completed_at = time.time()

                summary = {
                    "baseline_val_accuracy": base_c.validation_metrics.accuracy if base_c.validation_metrics else 0.0,
                    "optimized_val_accuracy": best_c.validation_metrics.accuracy if best_c.validation_metrics else 0.0,
                    "val_accuracy_lift": round((best_c.validation_metrics.accuracy - base_c.validation_metrics.accuracy), 2) if (best_c.validation_metrics and base_c.validation_metrics) else 0.0,
                    "baseline_test_accuracy": result["baseline_test"].accuracy if result["baseline_test"] else None,
                    "final_test_accuracy": result["final_test"].accuracy if result["final_test"] else None,
                    "test_accuracy_lift": round(result["final_test"].accuracy - result["baseline_test"].accuracy, 2) if (result["final_test"] and result["baseline_test"]) else 0.0,
                    "total_candidates": len(result["all_candidates"]),
                    "total_iterations": result["total_iterations"],
                    "confusion_matrix": result["final_test"].confusion_matrix if result["final_test"] else (best_c.validation_metrics.confusion_matrix if best_c.validation_metrics else {})
                }
                experiment.summary_metrics = summary
                await session.commit()

            except Exception as e:
                experiment.status = "failed"
                experiment.stopping_reason = str(e)
                experiment.completed_at = time.time()
                await session.commit()
