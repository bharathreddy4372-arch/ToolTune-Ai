"""
Dataset manager and benchmark validator for ToolTune.
Conforms to PRD Section 5.3, 6.1, and 6.2.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Set
from core.models import TestCase


class DatasetManager:
    """Manages labeled benchmark test cases, split partitioning, and leakage detection."""

    def __init__(self, test_cases: List[TestCase]):
        self.test_cases = test_cases

    @classmethod
    def from_file(cls, path_or_str: str) -> "DatasetManager":
        path = Path(path_or_str)
        if not path.exists():
            raise FileNotFoundError(f"Dataset file not found: {path}")

        with open(path, "r", encoding="utf-8") as f:
            raw_data = json.load(f)

        cases = []
        for item in raw_data:
            cases.append(TestCase(**item))
        return cls(cases)

    @classmethod
    def from_dicts(cls, items: List[Dict]) -> "DatasetManager":
        return cls([TestCase(**item) for item in items])

    def get_split(self, split: str) -> List[TestCase]:
        """Retrieve test cases for a specific split: 'train', 'validation', or 'test'."""
        return [c for c in self.test_cases if c.split.lower() == split.lower()]

    def validate_splits(self) -> Dict[str, any]:
        """
        Validate split integrity and check for query leakage between train, val, and test.
        """
        train_queries = {c.query.strip().lower() for c in self.get_split("train")}
        val_queries = {c.query.strip().lower() for c in self.get_split("validation")}
        test_queries = {c.query.strip().lower() for c in self.get_split("test")}

        leakage_train_val = train_queries & val_queries
        leakage_train_test = train_queries & test_queries
        leakage_val_test = val_queries & test_queries

        is_valid = len(leakage_train_val) == 0 and len(leakage_train_test) == 0 and len(leakage_val_test) == 0

        return {
            "is_valid": is_valid,
            "train_count": len(train_queries),
            "val_count": len(val_queries),
            "test_count": len(test_queries),
            "total_count": len(self.test_cases),
            "leakage_train_val_count": len(leakage_train_val),
            "leakage_train_test_count": len(leakage_train_test),
            "leakage_val_test_count": len(leakage_val_test),
        }

    def summary(self) -> Dict[str, any]:
        """Aggregate statistical distribution of dataset."""
        splits = {}
        categories = {}
        difficulties = {}
        tool_counts = {}

        for c in self.test_cases:
            splits[c.split] = splits.get(c.split, 0) + 1
            categories[c.category] = categories.get(c.category, 0) + 1
            difficulties[c.difficulty] = difficulties.get(c.difficulty, 0) + 1

            if not c.expected_tool_ids:
                tool_counts["NO_TOOL"] = tool_counts.get("NO_TOOL", 0) + 1
            else:
                for t in c.expected_tool_ids:
                    tool_counts[t] = tool_counts.get(t, 0) + 1

        return {
            "total_cases": len(self.test_cases),
            "splits": splits,
            "categories": categories,
            "difficulties": difficulties,
            "tool_distribution": tool_counts
        }
