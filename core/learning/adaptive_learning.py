"""
Digital Todd Adaptive Learning Engine v1.0

Responsible for:

- learning from cognitive cycles
- updating concept confidence
- tracking repeated evidence
- tracking unresolved questions
- recording successful and failed predictions
- detecting knowledge improvement
- preserving learning history

The engine does not blindly trust repetition.
Evidence quality and source reliability are tracked separately.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
from core.paths import dt_path


class AdaptiveLearningEngine:

    def __init__(
        self,
        path: str = dt_path("data/learning/learning_state.json")
    ):

        self.path = Path(path)

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.state = self._load()

    def _timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def _default(self):

        return {

            "learning_cycles": 0,

            "successful_predictions": 0,

            "failed_predictions": 0,

            "concept_updates": 0,

            "question_updates": 0,

            "correction_events": 0,

            "learning_history": [],

            "unresolved_questions": {},

            "prediction_history": {},

            "concept_learning": {}
        }

    def _load(self):
        self.load_errors = []
        self.write_blocked = False

        if not self.path.exists():
            return self._default()

        try:
            with self.path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (json.JSONDecodeError, OSError, UnicodeDecodeError) as exc:
            self.load_errors.append(str(exc))
            self.write_blocked = True
            return self._default()

        if not isinstance(data, dict):
            self.load_errors.append("Learning state root must be a JSON object")
            self.write_blocked = True
            return self._default()

        default = self._default()
        for key, default_value in default.items():
            if key not in data:
                continue
            value = data[key]
            if isinstance(default_value, int):
                valid = isinstance(value, int) and not isinstance(value, bool)
            else:
                valid = isinstance(value, type(default_value))
            if not valid:
                self.load_errors.append(
                    f"Learning state field '{key}' has an invalid type"
                )
                self.write_blocked = True

        if self.write_blocked:
            return default

        default.update(data)
        return default

    def _ensure_writable(self):
        if self.write_blocked:
            raise RuntimeError(
                "Adaptive learning writes are blocked because the existing "
                "learning state could not be loaded safely. Original data was preserved."
            )

    def save(self):
        self._ensure_writable()

        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(
                self.state,
                file,
                indent=2,
                ensure_ascii=False
            )
            file.flush()

        temporary.replace(self.path)

    def record_learning_cycle(
        self,
        cycle_id: str,
        concepts: List[str],
        confidence: float,
        uncertainty: float
    ):
        self._ensure_writable()

        self.state[
            "learning_cycles"
        ] += 1

        history = {

            "cycle_id":
                cycle_id,

            "timestamp":
                self._timestamp(),

            "concepts":
                concepts,

            "confidence":
                confidence,

            "uncertainty":
                uncertainty
        }

        self.state[
            "learning_history"
        ].append(
            history
        )

        # Keep the persistent history bounded
        # while preserving the latest 1000 cycles.

        self.state[
            "learning_history"
        ] = self.state[
            "learning_history"
        ][-1000:]

        for concept in concepts:

            self.update_concept(
                concept,
                confidence
            )

        self.save()

        return history

    def update_concept(
        self,
        concept: str,
        confidence: float
    ):
        self._ensure_writable()

        key = (
            concept
            .lower()
            .strip()
        )

        if not key:

            return None

        concepts = (
            self.state[
                "concept_learning"
            ]
        )

        if key not in concepts:

            concepts[key] = {

                "observations":
                    0,

                "confidence":
                    0.0,

                "first_seen":
                    self._timestamp(),

                "last_seen":
                    self._timestamp()
            }

        record = concepts[key]

        old_confidence = (
            record[
                "confidence"
            ]
        )

        observations = (
            record[
                "observations"
            ]
        )

        # Incremental confidence update.
        # This avoids confidence jumping instantly
        # to 100% from one observation.

        new_confidence = (

            (
                old_confidence
                * observations
            )
            + confidence

        ) / (

            observations
            + 1

        )

        record[
            "observations"
        ] += 1

        record[
            "confidence"
        ] = round(
            new_confidence,
            4
        )

        record[
            "last_seen"
        ] = self._timestamp()

        self.state[
            "concept_updates"
        ] += 1

        self.save()

        return record

    def add_unresolved_question(
        self,
        question: str,
        cycle_id: str
    ):
        self._ensure_writable()

        key = (
            question
            .lower()
            .strip()
        )

        if not key:

            return

        questions = (
            self.state[
                "unresolved_questions"
            ]
        )

        if key not in questions:

            questions[key] = {

                "question":
                    question,

                "first_seen":
                    self._timestamp(),

                "last_seen":
                    self._timestamp(),

                "occurrences":
                    0,

                "resolved":
                    False,

                "resolution":
                    None
            }

        questions[key][
            "occurrences"
        ] += 1

        questions[key][
            "last_seen"
        ] = self._timestamp()

        questions[key][
            "last_cycle_id"
        ] = cycle_id

        self.state[
            "question_updates"
        ] += 1

        self.save()

    def resolve_question(
        self,
        question: str,
        resolution: str,
        confidence: float
    ):
        self._ensure_writable()

        key = (
            question
            .lower()
            .strip()
        )

        question_record = (
            self.state[
                "unresolved_questions"
            ].get(
                key
            )
        )

        if not question_record:

            return False

        question_record[
            "resolved"
        ] = True

        question_record[
            "resolution"
        ] = resolution

        question_record[
            "resolution_confidence"
        ] = confidence

        question_record[
            "resolved_at"
        ] = self._timestamp()

        self.save()

        return True

    def record_prediction(
        self,
        prediction_id: str,
        prediction: str,
        confidence: float
    ):
        self._ensure_writable()

        self.state[
            "prediction_history"
        ][
            prediction_id
        ] = {

            "prediction":
                prediction,

            "confidence":
                confidence,

            "status":
                "pending",

            "created_at":
                self._timestamp()
        }

        self.save()

    def evaluate_prediction(
        self,
        prediction_id: str,
        correct: bool,
        evidence: str = ""
    ):
        self._ensure_writable()

        prediction = (
            self.state[
                "prediction_history"
            ].get(
                prediction_id
            )
        )

        if not prediction:

            return False

        if correct:

            prediction[
                "status"
            ] = "correct"

            self.state[
                "successful_predictions"
            ] += 1

        else:

            prediction[
                "status"
            ] = "incorrect"

            self.state[
                "failed_predictions"
            ] += 1

        prediction[
            "evaluation_evidence"
        ] = evidence

        prediction[
            "evaluated_at"
        ] = self._timestamp()

        self.save()

        return True

    def get_learning_accuracy(self):

        successful = (
            self.state[
                "successful_predictions"
            ]
        )

        failed = (
            self.state[
                "failed_predictions"
            ]
        )

        total = (
            successful
            + failed
        )

        if total == 0:

            return None

        return round(
            successful / total,
            3
        )


    def get_unresolved_summary(self):
        from datetime import datetime, timezone

        questions = self.state['unresolved_questions']
        open_qs = [
            q for q in questions.values()
            if not q.get('resolved')
        ]

        if not open_qs:
            return {'open_count': 0, 'oldest_age_days': 0}

        now = datetime.now(timezone.utc)
        ages = []
        for q in open_qs:
            try:
                first = datetime.fromisoformat(q['first_seen'])
                ages.append((now - first).days)
            except (KeyError, ValueError):
                continue

        return {
            'open_count': len(open_qs),
            'oldest_age_days': max(ages) if ages else 0,
        }

    def get_stale_unresolved_questions(
        self, min_age_days=7, min_occurrences=3
    ):
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        stale = []

        for q in self.state['unresolved_questions'].values():
            if q.get('resolved'):
                continue

            age_days = 0
            try:
                first = datetime.fromisoformat(q['first_seen'])
                age_days = (now - first).days
            except (KeyError, ValueError):
                pass

            occurrences = q.get('occurrences', 0)

            if (
                age_days >= min_age_days
                or occurrences >= min_occurrences
            ):
                stale.append({
                    'question': q.get('question', ''),
                    'age_days': age_days,
                    'occurrences': occurrences,
                })

        stale.sort(
            key=lambda s: (s['occurrences'], s['age_days']),
            reverse=True,
        )
        return stale

    def statistics(self):

        return {

            "learning_cycles":
                self.state[
                    "learning_cycles"
                ],

            "concept_updates":
                self.state[
                    "concept_updates"
                ],

            "question_updates":
                self.state[
                    "question_updates"
                ],

            "correction_events":
                self.state[
                    "correction_events"
                ],

            "successful_predictions":
                self.state[
                    "successful_predictions"
                ],

            "failed_predictions":
                self.state[
                    "failed_predictions"
                ],

            "prediction_accuracy":
                self.get_learning_accuracy(),

            "unresolved_questions":
                len([

                    question

                    for question
                    in self.state[
                        "unresolved_questions"
                    ].values()

                    if not question[
                        "resolved"
                    ]

                ]),

            "learned_concepts":
                len(
                    self.state[
                        "concept_learning"
                    ]
                ),

            "write_blocked":
                self.write_blocked,

            "load_errors":
                list(self.load_errors)
        }
