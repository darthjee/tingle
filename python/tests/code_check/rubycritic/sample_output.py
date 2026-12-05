"""Container output sample (docs/agents/tingle-rubycritic-image.md, RubyCritic JSON contract)."""

from __future__ import annotations

import copy
import json

SAMPLE: dict = {
    "metadata": {"rubycritic": {"version": "5.0.0"}},
    "analysed_modules": [
        {
            "name": "Complex",
            "path": "complex.rb",
            "smells": [
                {
                    "context": "Complex#run",
                    "cost": 0,
                    "locations": [{"path": "complex.rb", "line": 2}],
                    "message": "has a flog score of 72",
                    "score": 72,
                    "status": "new",
                    "type": "VeryHighComplexity",
                },
                {"context": "Complex#run", "type": "TooManyStatements"},
                {"context": "Complex#run", "type": "UncommunicativeVariableName"},
            ],
            "churn": 0,
            "committed_at": None,
            "complexity": 72.25,
            "duplication": 0,
            "methods_count": 1,
            "cost": 2.89,
            "rating": "B",
        },
        {
            "name": "DupA",
            "path": "dup_a.rb",
            "smells": [
                {
                    "context": "Identical code",
                    "cost": 6,
                    "locations": [
                        {"path": "dup_a.rb", "line": 2},
                        {"path": "dup_b.rb", "line": 2},
                    ],
                    "message": "found in 2 nodes",
                    "score": 156,
                    "status": "new",
                    "type": "DuplicateCode",
                },
                {"context": "DupA#a", "type": "HighComplexity"},
                {"context": "DupA#a", "type": "FeatureEnvy"},
            ],
            "churn": 0,
            "committed_at": None,
            "complexity": 15.11,
            "duplication": 39,
            "methods_count": 1,
            "cost": 6.6044,
            "rating": "C",
        },
        {
            "name": "Empty",
            "path": "empty.rb",
            "smells": [],
            "churn": 0,
            "committed_at": None,
            "complexity": 0.0,
            "duplication": 0,
            "methods_count": 0,
            "cost": 0.0,
            "rating": "A",
        },
    ],
    "score": 83.23,
    "parse_errors": [{"path": "broken.rb", "message": "unexpected token tSTRING"}],
    "methods": [
        {"path": "complex.rb", "name": "Complex#run", "line": 2, "score": 72.25},
        {"path": "dup_a.rb", "name": "DupA#a", "line": 2, "score": 15.11},
    ],
}

SENT = ["broken.rb", "complex.rb", "dup_a.rb", "empty.rb"]

FIXTURE_FILES = (
    "complex.rb", "dup_a.rb", "dup_b.rb", "constants_only.rb", "empty.rb", "simple.rb", "broken.rb",
)


def sample(**changes) -> dict:
    """Return a deep copy of SAMPLE with top-level `changes` applied."""
    data = copy.deepcopy(SAMPLE)
    data.update(changes)
    return data


def dumps(data: dict | None = None) -> str:
    """Serialise `data` (default: SAMPLE) as the container would."""
    return json.dumps(SAMPLE if data is None else data)


def module(path, complexity, rating, smells, duplication):
    """Build an analysed module holding `smells` method smells and one DuplicateCode smell."""
    return {"path": path, "complexity": complexity, "rating": rating,
            "smells": [{"type": "TooManyStatements"}] * smells + [{"type": "DuplicateCode"}],
            "duplication": duplication}


FIXTURE_OUTPUT = sample(
    analysed_modules=[
        module("complex.rb", 72.25, "B", 14, 0),
        module("dup_a.rb", 15.11, "C", 11, 39),
        module("dup_b.rb", 15.11, "C", 11, 39),
        module("constants_only.rb", 0.0, "A", 0, 0),
        module("empty.rb", 0.0, "A", 0, 0),
        module("simple.rb", 0.0, "A", 1, 0),
    ],
)
