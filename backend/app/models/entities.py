"""
SQLAlchemy ORM models conforming strictly to PRD Section 10 Core Tables.
"""

import time
import uuid
from typing import Optional
from sqlalchemy import (
    Column,
    String,
    Text,
    Float,
    Integer,
    Boolean,
    ForeignKey,
    JSON,
    DateTime
)
from sqlalchemy.orm import relationship
from backend.app.database import Base


def gen_uuid(prefix: str = "") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}" if prefix else uuid.uuid4().hex[:16]


class Workspace(Base):
    __tablename__ = "workspaces"

    id = Column(String(50), primary_key=True, default=lambda: gen_uuid("ws"))
    name = Column(String(100), nullable=False)
    owner_id = Column(String(50), default="default_user")
    created_at = Column(Float, default=time.time)

    projects = relationship("Project", back_populates="workspace", cascade="all, delete-orphan")


class Project(Base):
    __tablename__ = "projects"

    id = Column(String(50), primary_key=True, default=lambda: gen_uuid("proj"))
    workspace_id = Column(String(50), ForeignKey("workspaces.id"), nullable=False, default="ws_default")
    name = Column(String(100), nullable=False)
    description = Column(Text, default="")
    created_at = Column(Float, default=time.time)

    workspace = relationship("Workspace", back_populates="projects")
    tool_collections = relationship("ToolCollectionModel", back_populates="project", cascade="all, delete-orphan")
    datasets = relationship("DatasetModel", back_populates="project", cascade="all, delete-orphan")
    experiments = relationship("ExperimentModel", back_populates="project", cascade="all, delete-orphan")


class ToolCollectionModel(Base):
    __tablename__ = "tool_collections"

    id = Column(String(50), primary_key=True, default=lambda: gen_uuid("col"))
    project_id = Column(String(50), ForeignKey("projects.id"), nullable=False)
    name = Column(String(100), nullable=False)
    created_at = Column(Float, default=time.time)

    project = relationship("Project", back_populates="tool_collections")
    versions = relationship("ToolCollectionVersionModel", back_populates="collection", cascade="all, delete-orphan")


class ToolCollectionVersionModel(Base):
    __tablename__ = "tool_collection_versions"

    id = Column(String(50), primary_key=True, default=lambda: gen_uuid("col_ver"))
    collection_id = Column(String(50), ForeignKey("tool_collections.id"), nullable=False)
    version_number = Column(String(20), nullable=False, default="1.0.0")
    content_hash = Column(String(64), default="")
    created_at = Column(Float, default=time.time)

    collection = relationship("ToolCollectionModel", back_populates="versions")
    tools = relationship("ToolDefinitionModel", back_populates="collection_version", cascade="all, delete-orphan")


class ToolDefinitionModel(Base):
    __tablename__ = "tool_definitions"

    id = Column(String(50), primary_key=True, default=lambda: gen_uuid("tool"))
    collection_version_id = Column(String(50), ForeignKey("tool_collection_versions.id"), nullable=False)
    tool_identifier = Column(String(100), nullable=False)  # e.g. search_documents
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    schema_json = Column(JSON, default=dict)
    category = Column(String(50), default="general")
    tags = Column(JSON, default=list)

    collection_version = relationship("ToolCollectionVersionModel", back_populates="tools")


class DatasetModel(Base):
    __tablename__ = "datasets"

    id = Column(String(50), primary_key=True, default=lambda: gen_uuid("ds"))
    project_id = Column(String(50), ForeignKey("projects.id"), nullable=False)
    name = Column(String(100), nullable=False)
    created_at = Column(Float, default=time.time)

    project = relationship("Project", back_populates="datasets")
    versions = relationship("DatasetVersionModel", back_populates="dataset", cascade="all, delete-orphan")


class DatasetVersionModel(Base):
    __tablename__ = "dataset_versions"

    id = Column(String(50), primary_key=True, default=lambda: gen_uuid("ds_ver"))
    dataset_id = Column(String(50), ForeignKey("datasets.id"), nullable=False)
    version_number = Column(String(20), nullable=False, default="1.0.0")
    content_hash = Column(String(64), default="")
    created_at = Column(Float, default=time.time)

    dataset = relationship("DatasetModel", back_populates="versions")
    test_cases = relationship("TestCaseModel", back_populates="dataset_version", cascade="all, delete-orphan")


class TestCaseModel(Base):
    __tablename__ = "test_cases"

    id = Column(String(50), primary_key=True, default=lambda: gen_uuid("tc"))
    dataset_version_id = Column(String(50), ForeignKey("dataset_versions.id"), nullable=False)
    query_id = Column(String(50), nullable=False)
    query = Column(Text, nullable=False)
    expected_tools = Column(JSON, default=list)
    expected_behavior = Column(String(20), default="TOOL_CALL")
    category = Column(String(50), default="general")
    difficulty = Column(String(20), default="medium")
    split = Column(String(20), default="train")  # train, validation, test
    metadata_json = Column(JSON, default=dict)

    dataset_version = relationship("DatasetVersionModel", back_populates="test_cases")


class ExperimentModel(Base):
    __tablename__ = "experiments"

    id = Column(String(50), primary_key=True, default=lambda: gen_uuid("exp"))
    project_id = Column(String(50), ForeignKey("projects.id"), nullable=False)
    name = Column(String(100), default="Optimization Experiment")
    tool_collection_version_id = Column(String(50), nullable=False)
    dataset_version_id = Column(String(50), nullable=False)
    target_provider = Column(String(50), default="simulated")
    target_model = Column(String(100), default="simulated-agent-v1")
    status = Column(String(20), default="queued")  # queued, running, completed, failed, cancelled
    stopping_reason = Column(String(255), nullable=True)
    max_iterations = Column(Integer, default=3)
    candidates_per_iteration = Column(Integer, default=3)
    target_accuracy = Column(Float, default=95.0)
    budget_limit = Column(Float, default=15.0)
    total_cost = Column(Float, default=0.0)
    best_candidate_id = Column(String(50), nullable=True)
    summary_metrics = Column(JSON, default=dict)
    created_at = Column(Float, default=time.time)
    completed_at = Column(Float, nullable=True)

    project = relationship("Project", back_populates="experiments")
    candidates = relationship("CandidateModel", back_populates="experiment", cascade="all, delete-orphan")


class CandidateModel(Base):
    __tablename__ = "candidates"

    id = Column(String(50), primary_key=True, default=lambda: gen_uuid("cand"))
    experiment_id = Column(String(50), ForeignKey("experiments.id"), nullable=False)
    candidate_identifier = Column(String(50), nullable=False)
    iteration = Column(Integer, default=0)
    parent_candidate_id = Column(String(50), nullable=True)
    descriptions = Column(JSON, nullable=False)  # dict: tool_id -> revised description
    diff_summary = Column(JSON, default=dict)
    validation_accuracy = Column(Float, nullable=True)
    validation_macro_accuracy = Column(Float, nullable=True)
    validation_no_tool_accuracy = Column(Float, nullable=True)
    validation_avg_latency_ms = Column(Float, nullable=True)
    validation_avg_tokens = Column(Float, nullable=True)
    test_accuracy = Column(Float, nullable=True)
    status = Column(String(20), default="evaluated")  # baseline, evaluated, rejected, promoted
    rejection_reason = Column(Text, nullable=True)
    created_at = Column(Float, default=time.time)

    experiment = relationship("ExperimentModel", back_populates="candidates")
