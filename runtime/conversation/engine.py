from __future__ import annotations

import re
from typing import List, Optional

from core.cognitive_ledger import CognitiveLedger
from core.cognitive_ledger.entries import CognitiveEntry

from core.cognitive_state import CognitiveStateStore
from core.cognitive_state.state import CognitiveState



from core.conversation.response_synthesizer import (
    ResponseSynthesizer
)

from core.communication.response_intelligence import (

    ResponseIntelligence
)

from core.cognitive_os.adaptive_orchestrator import (
    AdaptiveGroundedOrchestrator
)

from core.communication.language_engine import LanguageEngine
from core.intelligence.trading_intelligence import TradingIntelligence
from core.intelligence.cognitive_router import CognitiveRouter
from core.intelligence.model_bridge import ModelBridge
from core.cognition.module_coordinator import (
    CognitiveModuleCoordinator
)

from core.cognition.cognitive_broadcast import (
    CognitiveBroadcast
)

from core.cognition.module_adapter import (
    CognitiveAdapter
)
from engines.bstm_x.core.digital_todd_trading import DigitalToddTradingEngine
from core.trading.context_adapter import build_context_from_bstm
from core.trading.trading_conversation import TradingConversation
from core.trading.trading_conversation_engine import DigitalToddConversationEngine
from core.identity.identity_loader import (
    load_identity_snapshot,
    identity_as_prompt_line,
)
from core.paths import dt_path


class ConversationEngine:

    def __init__(self, speaker_name: str = "Todd", is_todd: bool = True):

        
        
        self.response_synthesizer = (
            ResponseSynthesizer()
        )

        self.router = (
            CognitiveRouter()
        )

        self.trading_intelligence = (
            TradingIntelligence()
        )

        self.model_bridge = (
            ModelBridge()
        )

        self.model_bridge.connect()
        self.model_bridge.set_speaker(speaker_name, is_todd)
        self.model_bridge.warm_up_async()

        self.cognitive_broadcast = CognitiveBroadcast()

        self.trading_brain = (
            DigitalToddTradingEngine()
        )

        self.language_engine = (
            LanguageEngine()
        )

        self.response_intelligence = (

            ResponseIntelligence()
        )

        self.orchestrator = (

            AdaptiveGroundedOrchestrator()
        )


        # NOTE: the orchestrator is deliberately NOT registered
        # here -- see cognitive_response() below for why.

        self.cognitive_broadcast.register(
            "trading_brain",
            CognitiveAdapter(
                self.trading_brain
            )
        )

        self.cognitive_broadcast.register(
            "response_intelligence",
            CognitiveAdapter(
                self.response_intelligence
            )
        )

        self.cognitive_broadcast.register(
            "response_synthesizer",
            CognitiveAdapter(
                self.response_synthesizer
            )
        )

        self.module_coordinator = (
            CognitiveModuleCoordinator(
                router=self.router,
                trading_intelligence=(
                    self.trading_intelligence
                ),
                trading_brain=(
                    self.trading_brain
                ),
                orchestrator=(
                    self.orchestrator
                ),
                model_bridge=(
                    self.model_bridge
                ),
                response_intelligence=(
                    self.response_intelligence
                ),
                response_synthesizer=(
                    self.response_synthesizer
                ),
                language_engine=(
                    self.language_engine
                ),
            )
        )

        self.ledger = CognitiveLedger(
            dt_path("data/cognitive_ledger/runtime_ledger.jsonl")
        )

        self.states = CognitiveStateStore(
            dt_path("data/cognitive_state/states.jsonl")
        )

        # Real modules that already existed in the codebase but
        # weren't wired into the live conversation path -- same
        # pattern as identity/knowledge-library at the start of
        # this build. Both are additive: they only add sections
        # to existing deterministic answers, nothing depends on
        # them, so if either is empty the answers degrade
        # gracefully rather than breaking.
        from core.knowledge.graph.knowledge_graph import (
            KnowledgeGraph
        )
        from core.self_correction.correction_engine import (
            SelfCorrectionEngine
        )

        # Reuse the orchestrator's live graph instance. Creating a second
        # KnowledgeGraph against the same file leaves two stale in-memory
        # snapshots that can overwrite each other's updates.
        self._bind_knowledge_graph()
        self.correction_engine = SelfCorrectionEngine()

        try:
            self._seed_knowledge_graph()
        except OSError as exc:
            self._knowledge_graph_seed_status = {
                "status": "write_failed",
                "errors": [str(exc)],
            }

        self.history: List[str] = []

        # Stores the most recent live trading analysis
        # so follow-up questions can reference the
        # same analysis without losing conversational
        # context.
        self.last_trading_analysis = None


    def remember_conversation(
        self,
        message: str
    ):

        self.history.append(message)

        if len(self.history) > 20:

            self.history = self.history[-20:]

    def remember_turn(self, user_message, assistant_response):
        if not hasattr(self, 'conversation_turns'):
            self.conversation_turns = []

        self.conversation_turns.append({
            'user': user_message,
            'assistant': assistant_response,
        })

        if len(self.conversation_turns) > 6:
            self.conversation_turns = self.conversation_turns[-6:]

    def recent_conversation_text(self, limit=3):
        if not hasattr(self, 'conversation_turns'):
            return ''

        turns = self.conversation_turns[-limit:]
        if not turns:
            return ''

        lines = []
        for t in turns:
            u = (t.get('user') or '')[:120]
            a = (t.get('assistant') or '')[:150]
            lines.append(f"Todd: {u}")
            if a:
                lines.append(f"You: {a}")

        return chr(10).join(lines)

    def _log_empty_generation(
        self, message, prompt, raw_text
    ):
        import json
        from pathlib import Path
        from datetime import datetime, timezone

        log_path = Path(dt_path('logs/empty_generation_debug.jsonl'))
        log_path.parent.mkdir(parents=True, exist_ok=True)

        entry = {
            'timestamp': datetime.now(
                timezone.utc
            ).isoformat(),
            'message': message,
            'raw_model_output': raw_text,
            'prompt_char_length': len(prompt),
        }

        try:
            with open(log_path, 'a') as f:
                f.write(json.dumps(entry) + chr(10))
        except Exception:
            pass

    def _is_echo(self, response, message):
        if not response or not message:
            return False

        def normalize(t):
            return " ".join(t.lower().split())

        r = normalize(response)
        m = normalize(message)

        if r == m:
            return True

        # near-exact: response is just the message plus a
        # few extra characters (punctuation, a trailing word)
        if m and (r.startswith(m) or r.endswith(m)):
            extra = len(r) - len(m)
            if extra <= 5:
                return True

        return False

    _ANALYTICAL_MARKERS = (
        "relationship", "difference", "between", "versus",
        " vs ", "compare", "how does", "how do ", "why does",
        "why is", "what would", "what evidence", "what claims",
    )

    def _is_analytical_question(self, text: str) -> bool:
        # Relational / analytical questions need reasoning over
        # evidence, not a canned fact dump. They skip the
        # deterministic fast paths and go to the cognitive engine.
        padded = " " + text.lower() + " "
        return any(m in padded for m in self._ANALYTICAL_MARKERS)

    def _speaker_is_todd(self) -> bool:
        return bool(
            getattr(
                self.model_bridge.speaker,
                "is_todd",
                True,
            )
        )

    def _speaker_name(self) -> str:
        return getattr(
            self.model_bridge.speaker,
            "name",
            "Todd",
        ) or "Todd"


    def extract_subject(
        self,
        message: str
    ) -> Optional[str]:
        text = message.lower()
        known_subjects = []

        for entry in self.ledger.all_entries():
            if entry.subject:
                known_subjects.append(entry.subject)
            if (
                entry.context
                and len(entry.context.split()) <= 5
                and len(entry.context) <= 120
            ):
                known_subjects.append(entry.context)

        for state in self.states.all_states():
            if state.subject:
                known_subjects.append(state.subject)

        matches = []
        seen = set()
        for subject in known_subjects:
            normalized = str(subject).strip()
            key = normalized.lower()
            if (
                normalized
                and key not in seen
                and key in text
            ):
                seen.add(key)
                matches.append(normalized)

        if not matches:
            return None

        # Prefer the most specific known subject when names overlap,
        # e.g. "Digital Todd Genesis" over "Digital Todd".
        return max(matches, key=len)


    def search_memory(
        self,
        message: str
    ):

        stop_words = {
            "what", "do", "you", "remember", "know", "about",
            "tell", "me", "the", "and", "for", "with", "that",
            "this", "have", "been", "from", "can",
        }
        words = set(
            re.findall(
                r"\b[a-zA-Z0-9]+\b",
                message.lower()
            )
        ) - stop_words

        if not words:
            return []

        results = []

        for entry in self.ledger.all_entries():
            # Ledger content is the orchestrator's internal response,
            # not the original user observation. Search the recorded
            # subject/context/evidence instead of template wording.
            searchable_parts = [
                getattr(entry, "subject", None) or "",
                getattr(entry, "context", None) or "",
            ]
            searchable_parts.extend(
                str(item)
                for item in (getattr(entry, "evidence", None) or [])
            )
            searchable_text = " ".join(searchable_parts).lower()

            content_words = set(
                re.findall(
                    r"\b[a-zA-Z0-9]+\b",
                    searchable_text
                )
            )

            overlap = words.intersection(
                content_words
            )

            if overlap:

                results.append(
                    (
                        len(overlap),
                        entry
                    )
                )


        self.memory_search_errors = list(
            getattr(self.ledger, "read_errors", [])
        )
        memory = getattr(
            getattr(self, "orchestrator", None),
            "memory",
            None,
        )
        if memory is not None and hasattr(memory, "search_episodes"):
            try:
                episodes = memory.search_episodes(
                    " ".join(sorted(words))
                )
                for episode in episodes:
                    subject = str(episode.get("content", "")).strip()
                    if not subject:
                        continue
                    if any(
                        getattr(existing, "subject", None) == subject
                        for _, existing in results
                    ):
                        continue

                    retrieval_score = float(
                        episode.get("retrieval_score", 0)
                    )
                    results.append((
                        int(round(retrieval_score * len(words))),
                        CognitiveEntry(
                            entry_type="episodic_memory",
                            subject=subject,
                            content=str(episode.get("response", "")),
                            context=str(episode.get("interpretation", "")),
                            confidence=episode.get("confidence"),
                            metadata={
                                "source": "persistent_memory",
                                "retrieval_score": retrieval_score,
                            },
                        ),
                    ))
                self.memory_search_errors.extend(
                    error
                    for errors in getattr(memory, "read_errors", {}).values()
                    for error in errors
                )
            except OSError as exc:
                self.memory_search_errors.append(str(exc))

        results.sort(
            key=lambda x: x[0],
            reverse=True
        )

        return [
            entry
            for _, entry in results[:10]
        ]


    def _persist_cognitive_states(self, message, trace):
        """Persist the orchestrator's provisional understanding per subject."""
        state_store = getattr(self, "states", None)
        if (
            state_store is None
            or not hasattr(state_store, "latest_for")
            or not hasattr(state_store, "save")
        ):
            return

        workspace = trace.get("workspace", {})
        entities = workspace.get("entities", []) or []
        subjects = []

        for entity in entities:
            if not isinstance(entity, dict):
                continue
            name = str(entity.get("name", "")).strip()
            if name and name not in subjects:
                subjects.append(name)

        if not subjects:
            concepts = workspace.get("concepts", []) or []
            for concept in concepts:
                name = str(concept).strip()
                if name:
                    subjects.append(name)
                    break

        if not subjects:
            return

        evidence = workspace.get("evidence", []) or []
        supporting_claims = [
            str(item.get("content", ""))
            for item in evidence
            if isinstance(item, dict) and item.get("content")
        ]
        evidence_ids = [
            str(item["id"])
            for item in evidence
            if isinstance(item, dict) and item.get("id") is not None
        ]
        contradictions = workspace.get("contradictions", []) or []
        contradicting_claims = [
            str(item.get("description", item))
            if isinstance(item, dict)
            else str(item)
            for item in contradictions
        ]

        for subject in subjects:
            try:
                previous = state_store.latest_for(subject)
                state_read_errors = list(
                    getattr(state_store, "read_errors", [])
                )
                if state_read_errors:
                    trace.setdefault("persistence_warnings", {})[
                        "cognitive_state_history_read"
                    ] = state_read_errors

                state = CognitiveState(
                    subject=subject,
                    current_understanding=str(trace.get("response", "")),
                    epistemic_status="provisional",
                    confidence=workspace.get("confidence"),
                    evidence_ids=evidence_ids,
                    supporting_claims=supporting_claims,
                    contradicting_claims=contradicting_claims,
                    unresolved_questions=list(
                        workspace.get("internal_questions", []) or []
                    ),
                    previous_state_id=(
                        previous.state_id if previous else None
                    ),
                    revision_count=(
                        previous.revision_count + 1 if previous else 0
                    ),
                    metadata={
                        "cycle_id": trace.get("cycle_id"),
                        "source": "adaptive_grounded_orchestrator",
                        "input": str(message),
                        "uncertainty": workspace.get("uncertainty"),
                    },
                )
                state_store.save(state)
            except (OSError, RuntimeError) as exc:
                warnings = trace.setdefault("persistence_warnings", {})
                warnings.setdefault("cognitive_state_history", []).append(
                    str(exc)
                )

    def search_states(
        self,
        message: str
    ):

        subject = self.extract_subject(
            message
        )

        if subject:

            state = self.states.latest_for(
                subject
            )

            if state:

                return [state]


        return []



    def _bind_knowledge_graph(self):
        """Share one graph object across the live conversation layers."""
        self.knowledge_graph = self.orchestrator.graph

    def _seed_knowledge_graph(self):
        # A damaged graph is kept read-only. Do not let startup seeding
        # turn a recoverable storage warning into an application failure.
        if getattr(self.knowledge_graph, "write_blocked", False):
            self._knowledge_graph_seed_status = {
                "status": "blocked",
                "errors": list(
                    getattr(self.knowledge_graph, "load_errors", [])
                ),
            }
            return

        self._knowledge_graph_seed_status = {"status": "ready"}

        # Idempotent: add_fact() itself de-dupes identical
        # (subject, predicate, value) triples, so calling this
        # every startup is safe and just confirms the facts
        # exist rather than duplicating them.
        self.knowledge_graph.add_fact(
            "Todd", "founder_of", "BSTM",
            confidence=1.0, source="identity"
        )
        self.knowledge_graph.add_fact(
            "Todd", "built", "Digital Todd Genesis",
            confidence=1.0, source="identity"
        )
        self.knowledge_graph.add_fact(
            "BSTM", "full_name", "Botswana Smart Tech Makers",
            confidence=1.0, source="identity"
        )


    def _answer_who_am_i(self):
        """Who the current speaker is to Digital Todd (no model)."""

        if not self._speaker_is_todd():
            _name = self._speaker_name()
            return (
                f"You are {_name}, a guest in this session. I do not "
                "treat you as Todd, so I do not share his private "
                "memory or run Todd-only actions for you. I can still "
                "answer questions about BSTM and what is publicly "
                "recorded."
            )

        _facts = []

        try:
            from core.identity.identity_journal import IdentityJournal
            _s = IdentityJournal().stats()
            if _s["entries"]:
                _line = (
                    f"my identity journal holds {_s['entries']} entries "
                    f"since {_s['first_ts'][:10]}"
                )
                if _s["sessions"]:
                    _line += (
                        f", including {_s['sessions']} sessions with you"
                    )
                _facts.append(_line)
        except Exception as _exc:
            import sys as _sys
            print(f"[who_am_i] journal read failed: {_exc}",
                  file=_sys.stderr)

        try:
            from core.identity.todd_profile import ToddProfile
            _n = len(ToddProfile().recent_ideas(limit=200))
            if _n:
                _facts.append(f"I have {_n} ideas on record that you raised")
        except Exception as _exc:
            import sys as _sys
            print(f"[who_am_i] profile read failed: {_exc}",
                  file=_sys.stderr)

        _tail = (
            " What I can verify about us: " + "; ".join(_facts) + "."
            if _facts else ""
        )

        return (
            "You are Todd (Thobo Atlang Mosanako), the founder of BSTM "
            "and the person who builds me, Digital Todd Genesis. You "
            "own my direction: you decide, I build and keep the record "
            "of why decisions were made. I treat this session as "
            "yours only while you are the speaker I was started for."
            + _tail
        )

    def _answer_who_is_todd(self):

        from core.identity.todd_profile import ToddProfile
        import random

        profile = ToddProfile()

        known = random.choice((
            "Todd (Thobo Atlang Mosanako) is the founder of BSTM "
            "(Botswana Smart Tech Makers) and the person "
            "building Digital Todd Genesis.",

            "Thobo Atlang Mosanako -- known as Todd -- founded "
            "BSTM (Botswana Smart Tech Makers) and is the one "
            "building me, Digital Todd Genesis.",

            "Todd, full name Thobo Atlang Mosanako, is BSTM's "
            "founder. BSTM stands for Botswana Smart Tech Makers, "
            "and Todd is the person actively building Digital "
            "Todd Genesis.",
        ))

        states = self.search_states("todd")

        recorded = (
            states[0].current_understanding
            if states else None
        )

        topics = profile.top_topics(top_n=5)

        inferred = (
            "Recurring topics in recent conversation: "
            + ", ".join(topics) + "."
            if topics else None
        )

        graph_facts = self.knowledge_graph.find_about("Todd")

        graph_text = None
        if graph_facts:
            lines = []
            for item in graph_facts[:6]:
                if "predicate" in item:
                    line = (
                        f"- {item['subject']} {item['predicate']} "
                        f"{item['value']}"
                    )
                    if line not in lines:
                        lines.append(line)
            if lines:
                graph_text = "\n".join(lines)

        contradictions = []
        if not getattr(self.knowledge_graph, "write_blocked", False):
            contradictions = [
                c for c in self.knowledge_graph.detect_contradictions()
                if c["first"]["subject"].lower() == "todd"
            ]

        semantic_contradictions = []
        try:
            from core.contradiction.contradiction_engine import (
                ContradictionEngine
            )
            todd_relationships = (
                self.knowledge_graph.find_relationships(
                    subject="Todd"
                )
            )
            semantic_contradictions = (
                ContradictionEngine().find(todd_relationships)
            )
        except Exception:
            pass

        response = "KNOWN:\n" + known + "\n\n"

        if recorded:
            response += "RECORDED:\n" + recorded + "\n\n"

        if graph_text:
            response += "GRAPH:\n" + graph_text + "\n\n"

        if inferred:
            response += "INFERRED:\n" + inferred + "\n\n"

        if contradictions or semantic_contradictions:
            total = len(contradictions) + len(
                semantic_contradictions
            )
            response += (
                "CONTRADICTED:\n"
                f"{total} conflicting fact(s) "
                "found -- flagging rather than picking one "
                "silently.\n\n"
            )

        response += (
            "UNKNOWN:\n"
            "Anything beyond what's above would be a guess, "
            "not something I actually have evidence for."
        )

        return response


    def _answer_who_is_digital_todd(self):

        from core.identity.identity_loader import (
            load_identity_snapshot
        )
        from core.identity.todd_profile import ToddProfile

        snapshot = load_identity_snapshot()
        profile = ToddProfile()

        from core.identity.core_judgment import (
            WHY_DIGITAL_TODD_EXISTS
        )

        known = (
            f"I am {snapshot.get('name', 'Digital Todd Genesis')}, "
            "a local-first, deterministic personal AI cognitive "
            "assistant built by Todd (Thobo Atlang Mosanako) for BSTM. "
            "I run entirely on-device via llama.cpp -- no cloud "
            "API, no external credentials. "
            + WHY_DIGITAL_TODD_EXISTS
        )

        version = snapshot.get("version")
        cycles = snapshot.get("total_cycles")

        recorded_parts = []

        if version and version != "unknown":
            recorded_parts.append(f"Version: {version}.")

        if cycles:
            recorded_parts.append(
                f"I have completed {cycles} cognitive cycles."
            )

        capabilities = snapshot.get("capabilities") or []
        if capabilities:
            recorded_parts.append(
                "Recorded capabilities: "
                + ", ".join(capabilities[:6]) + "."
            )

        skills = profile.self_created_skills()
        if skills:
            recent = ", ".join(
                s.get("name", "unnamed") for s in skills[-5:]
            )
            recorded_parts.append(
                f"I have gained {len(skills)} logged "
                f"capabilities over time. Most recent: {recent}."
            )

        remembered = [
            i for i in profile.recent_ideas(limit=10000)
            if i.get("tag") in ("remembered_fact", "remembered_preference")
        ]
        if remembered:
            recorded_parts.append(
                f"Todd has directly taught me {len(remembered)} "
                "things I've kept on record, most recently: "
                f"\"{remembered[-1].get('content', '')[:100]}\"."
            )

        correction_stats = self.correction_engine.statistics()
        if correction_stats["total_corrections"] > 0:
            recorded_parts.append(
                f"I have recorded "
                f"{correction_stats['total_corrections']} "
                "self-corrections over time -- I don't erase "
                "history when I'm wrong, I record the correction."
            )

        limitations = snapshot.get("known_limitations") or []
        if limitations:
            recorded_parts.append(
                "Known limitations: "
                + ", ".join(limitations[:4]) + "."
            )

        response = "KNOWN:\n" + known + "\n\n"

        if recorded_parts:
            response += (
                "RECORDED:\n" + " ".join(recorded_parts) + "\n\n"
            )

        response += (
            "UNKNOWN:\n"
            "Anything beyond what's above would be a guess, "
            "not something I actually have evidence for."
        )

        return response


    def _answer_ecosystem_terms(self, terms):

        from core.identity.ecosystem_facts import known_fact

        sections = []

        for term in terms:

            known = known_fact(term)

            library_hits = (
                self.orchestrator
                .retrieve_library_knowledge(term, limit=2)
            )

            from core.precision import evidence_first as _pf
            _rp = _pf.build_pack(term, [
                h for h in library_hits if isinstance(h, dict)
            ])
            related = [i.text for i in _rp.items]

            section = f"{term.upper()} — KNOWN:\n{known}\n"

            if related:
                section += (
                    "\nRELATED:\n"
                    + "\n".join(f"- {r}" for r in related[:1])
                    + "\n"
                )

            sections.append(section)

        return "\n".join(sections)


    def _precision_extra_sources(self):
        """Todd-visible sources searched besides the library."""
        out = []

        if self._speaker_is_todd():

            try:
                from core.identity.todd_profile import ToddProfile
                for _i in ToddProfile().recent_ideas(limit=50):
                    _c = (_i.get("content") or "").strip()
                    if _c:
                        out.append({
                            "source": "profile",
                            "label": "profile:idea",
                            "content": _c,
                        })
            except Exception as _exc:
                import sys as _s
                print(f"[precision] profile source failed: {_exc}",
                      file=_s.stderr)

            try:
                from core.identity.identity_journal import (
                    IdentityJournal
                )
                for _e in IdentityJournal()._read():
                    if _e.get("kind") != "session":
                        out.append({
                            "source": "journal",
                            "label": f"journal#{_e.get('seq')}",
                            "content": _e.get("text", ""),
                        })
            except Exception as _exc:
                import sys as _s
                print(f"[precision] journal source failed: {_exc}",
                      file=_s.stderr)

        for _m in list(getattr(self, "history", []))[-10:]:
            out.append({
                "source": "session",
                "label": "this session",
                "content": str(_m),
            })

        return out

    def _precision_searched(self):
        _s = ["knowledge library"]
        if self._speaker_is_todd():
            _s += ["your recorded ideas", "my identity journal"]
        _s.append("this session")
        return _s

    def _answer_department(self, number: str):

        from core.identity.ecosystem_facts import (
            known_department_fact
        )

        return "KNOWN:\n" + known_department_fact(number)


    def _answer_infrastructure(self):

        from core.identity.infrastructure_facts import (
            infrastructure_overview
        )

        return "KNOWN:\n" + infrastructure_overview()


    def _apply_epistemic_gate(self, response, workspace):
        """
        Connects the previously-unwired epistemic learning module
        (core/epistemic/learning.py) into the live response path.
        """

        try:

            from core.epistemic.conversation_gate import (
                apply_epistemic_gate
            )

            confidence = workspace.get("confidence", 0)

            return apply_epistemic_gate(
                response,
                confidence,
            )

        except Exception:

            return response


    def build_model_prompt(
        self,
        message: str,
        trace: dict
    ):

        workspace = (
            trace.get(
                "workspace",
                {}
            )
            or
            trace.get(
                "broadcast",
                {}
            )
            .get(
                "workspace_data",
                {}
            )
            or {}
        )

        intent = trace.get(
            "intent",
            "unknown"
        )

        concepts = workspace.get(
            "concepts",
            []
        )

        entities = workspace.get(
            "entities",
            []
        )

        evidence = workspace.get(
            "evidence",
            []
        )

        trading = workspace.get(
            "trading",
            {}
        )

        reasoning = workspace.get(
            "reasoning_state",
            {}
        )


        cognitive_packet = {

            "identity":
                load_identity_snapshot(),

            "user_input":
                message,

            "active_modules":
                workspace.get(
                    "active_modules",
                    []
                ),

            "reasoning":

                {
                    "confidence":
                        reasoning.get(
                            "confidence"
                        ),

                    "uncertainty":
                        reasoning.get(
                            "uncertainty"
                        )
                },


            "market_summary":

                trading.get(
                    "market_analysis",
                    {}
                ).get(
                    "signal",
                    {}
                ),


            "instruction":

                (
                    "Use this compressed cognitive state "
                    "to answer the user. "
                    "Combine reasoning and market intelligence."
                )
        }

        confidence = workspace.get(
            "confidence",
            0
        )

        uncertainty = workspace.get(
            "uncertainty",
            1
        )

        entity_names = [
            entity.get(
                "name",
                ""
            )
            for entity in entities
        ]

        _MAX_ITEM_CHARS = 150
        _MAX_TOTAL_EVIDENCE_CHARS = 700

        evidence_text = []
        total_chars = 0

        for item in evidence[:10]:

            content = str(item.get("content", item))

            if len(content) > _MAX_ITEM_CHARS:
                content = content[:_MAX_ITEM_CHARS].rstrip() + "..."

            if total_chars + len(content) > _MAX_TOTAL_EVIDENCE_CHARS:
                break

            evidence_text.append(content)
            total_chars += len(content)


        market = cognitive_packet.get(
            "market_summary",
            {}
        )

        packet_text = (
            "\n\nINTERNAL COGNITIVE STATE (already analysed -- "
            "don't ask the user for more market data or say info "
            "is missing):\n"
            f"Symbol {market.get('symbol')}, signal "
            f"{market.get('signal')}, bias {market.get('bias')}, "
            f"confidence {market.get('confidence')}%, price "
            f"{market.get('price')}. Reasoning confidence: "
            f"{cognitive_packet.get('reasoning', {}).get('confidence')}.\n"
            "Answer as Digital Todd Genesis: state the market "
            "condition, the signal and confidence, the reasoning "
            "behind it, and risk considerations. Don't contradict "
            "the numbers above.\n\n"
        )


        recent_conv = self.recent_conversation_text(limit=3)
        recent_conv_block = (
            f"{recent_conv}{chr(10)}{chr(10)}"
            if recent_conv else ""
        )

        background_lines = [e for e in evidence_text if e]
        background_block = ""
        if background_lines:
            bullets = chr(10).join(
                f"- {b}" for b in background_lines[:5]
            )
            background_block = (
                "Some background that might be relevant "
                "(use it only if it actually helps -- don't "
                "just repeat it back):"
                + chr(10) + bullets + chr(10) + chr(10)
            )

        return (
            (packet_text if intent == "trading_intelligence" else "") +
            "You're Digital Todd, having a real conversation "
            "with Todd. Talk like a thoughtful person would -- "
            "direct, warm, no meta-commentary about processing "
            "messages or detecting intent. Just answer."
            + chr(10) + chr(10)
            + recent_conv_block
            + background_block
            + f"Todd: {message}"
            + chr(10) + "You:"
        )


    def cognitive_response(
        self,
        message: str
    ):

        trace = (
            self.orchestrator
            .cycle(message)
        )

        self._persist_cognitive_states(message, trace)

        broadcast_trace = (
            self.cognitive_broadcast.broadcast(
                message,
                {
                    "history": self.history,
                    "source": "chat_interface"
                }
            )
        )

        trace["cognitive_broadcast"] = (
            broadcast_trace
        )

        # trace["workspace"] is the REAL cognitive workspace from
        # AdaptiveGroundedOrchestrator.cycle() -- entities,
        # concepts, evidence, confidence. broadcast_trace's
        # workspace_data never carries an "evidence" key at all,
        # so we use the real one and fold in the knowledge-library
        # retrieval results alongside it.

        real_workspace = dict(
            trace.get("workspace", {})
        )

        real_workspace["evidence"] = (
            list(real_workspace.get("evidence", []))
            + list(trace.get("library_evidence", []))
        )

        from core.precision import evidence_first as _pf

        _bypass = getattr(self, "_precision_bypass", False)

        _pack = _pf.build_pack(
            message,
            real_workspace["evidence"],
            self._precision_extra_sources(),
        )

        from core.conversation import routing as _rt

        _decision = _rt.decide(message, _pack)
        _chat = _decision["route"] == "chat" and not _bypass
        self._turn_notes = (
            ["read your message", "route: " + _decision["route"]]
            + list(_decision["reasons"])
        )

        if _pack.phrase_item is not None and not _bypass and not _chat:
            return _pf.phrase_reply(_pack)

        if _pack.terms and not _pack.items and not _bypass and not _chat:
            return _pf.unknown_reply(
                _pack, self._precision_searched()
            )

        _use_pack = bool(_pack.items) and not _bypass and not _chat

        _prompt_ws = real_workspace
        if _chat and _pack.coverage < 0.5:
            _prompt_ws = dict(real_workspace)
            _prompt_ws["evidence"] = []

        model_prompt = self.build_model_prompt(
            message,
            {
                "trace": trace,

                "broadcast":
                    broadcast_trace,

                "workspace":
                    _prompt_ws
            }
        )

        model_response_raw = (
            self.model_bridge.generate(
                model_prompt
            )
        )

        model_response_text = (
            model_response_raw.get("response", "")
            if isinstance(model_response_raw, dict)
            else str(model_response_raw)
        )

        model_result = (
            self._clean_model_output(
                model_response_text
            )
        )

        if self._is_echo(model_result, message):
            model_result = ""

        _guard = ""
        if model_result:
            from core.conversation import output_guard as _og
            _guard = _og.check(model_result, message)
            if _guard:
                self._last_guard = _guard
                model_result = ""
                self._turn_notes.append(
                    "the model's draft was rejected (" + _guard + ")"
                )

        trace["model_bridge"] = {
            "connected": self.model_bridge.connected,
            "model_name": self.model_bridge.model_name,
            "invoked": True,
            "prompt": model_prompt,
            "result": model_result,
            "clean": True
        }

        
        response = model_result

        _ok = (
            model_response_raw.get("success", True)
            if isinstance(model_response_raw, dict)
            else True
        )
        _why = ("guard:" + _guard) if _guard else ""

        if not _ok:
            response = ""
            _why = str(model_response_raw.get("response", ""))

        elif response and _use_pack and not _pf.is_grounded(
            response, _pack, message
        ):
            response = ""
            _why = "the model answer was not supported by my sources"

        if not response and _use_pack:
            if not self._show_sources():
                return _pf.plain_reply(_pack)
            from core.conversation import reply_policy as _rp
            return _rp.non_answer(_pack, _why, message)

        if not response and _guard and not _use_pack:
            from core.conversation import reply_policy as _rp
            return _rp.non_answer(None, _why, message)

        if not response and not _ok:
            return _pf.model_down_reply(_why)

        if response and _use_pack and self._show_sources():
            response = response + "\n\n" + _pf.provenance_line(_pack)

        if not response:

            self._log_empty_generation(
                message, model_prompt, model_response_text
            )

            response = (
                self.response_synthesizer
                .synthesize(trace)
            )

        if not response:

            response = (
                self.response_intelligence
                .generate(trace)
            )

        response = self._apply_epistemic_gate(
            response,
            real_workspace
        )


        formatted = (
            self.language_engine
            .format(response)
        )

        final_response = formatted.get(
            "message",
            response
        )

        return final_response


        workspace = trace.get(
            "workspace",
            {}
        )

        return (
            "Cognitive cycle completed.\n\n"
            f"Confidence: "
            f"{workspace.get('confidence')}\n"
            f"Uncertainty: "
            f"{workspace.get('uncertainty')}"
        )



    

    def _clean_model_output(self, text):

        if not text:
            return text

        markers = [
            "build      :",
            "available commands:",
            "using custom system prompt",
            "modalities :",
            "ftype      :",
            "model      :",
            ">"
        ]

        lines = text.splitlines()

        cleaned = []

        skipping = True

        for line in lines:

            if skipping:

                if any(m in line for m in markers):
                    continue

                if line.strip() == ">":
                    continue

                if (
                    line.startswith("██")
                    or line.startswith("▀▀")
                ):
                    continue

                skipping = False

            cleaned.append(line)

        return "\n".join(cleaned).strip()


    def trading_response(
            self,
            message: str
        ):
        """
        Route gold-related requests through the conversational
        reasoning engine (DigitalToddConversationEngine), which
        argues and reasons over live BSTM-X findings rather than
        returning a flat data dump.

        Falls back to the template report if the reasoning engine
        cannot run for any reason, so behaviour never regresses.
        """

        try:
            raw = self.trading_brain.analyse()
            self.last_trading_analysis = raw

            context = build_context_from_bstm(raw)
            conversation = TradingConversation(context=context)
            reasoning_engine = DigitalToddConversationEngine(
                conversation=conversation
            )

            return reasoning_engine.respond(message)

        except Exception:
            return self._trading_response_template(message)


    def _trading_response_template(
            self,
            message: str
        ):
            """
            Route gold-related requests through the live
            BSTM-X 8-module intelligence pipeline and return
            a conversational market-analysis response.
            """

            try:

                result = self.trading_brain.analyse()

                self.last_trading_analysis = result

                intelligence = result.get("intelligence", {})
                round_one = intelligence.get("round_one", {})
                global_data = intelligence.get("global", {})
                decision = result.get("decision", {})
                trade_plan = result.get("trade_plan", {})
                market = result.get("market", {})

                signal_name = decision.get("action", "WAIT")
                confidence = decision.get("confidence", 0)
                price = market.get("current_price", "unknown")
                bias = global_data.get("combined_bias", 0)

                price_str = (
                    f"{price:.2f}"
                    if isinstance(price, (int, float))
                    else str(price)
                )

                response = (
                    "Gold market analysis — XAU/USD (BSTM-X, 8-module intelligence)\n\n"
                    f"Signal: {signal_name}\n"
                    f"Confidence: {confidence}%\n"
                    f"Price: {price_str}\n"
                    f"Global bias: {bias}\n\n"
                )

                reference_tf = None
                for tf in ("M15", "H1", "H4", "D1", "M1"):
                    if tf in round_one:
                        reference_tf = tf
                        break

                if reference_tf:

                    modules = round_one[reference_tf]

                    response += (
                        f"Module breakdown ({reference_tf}):\n"
                    )

                    for module_name, insight in modules.items():

                        response += (
                            f"- {module_name}: "
                            f"{insight.get('conclusion', 'no conclusion')}\n"
                        )

                entry = trade_plan.get("entry")
                stop_loss = trade_plan.get("stop_loss")
                take_profit_1 = trade_plan.get("take_profit_1")
                take_profit_2 = trade_plan.get("take_profit_2")

                if entry is not None:
                    response += f"\nEntry: {entry}\n"
                if stop_loss is not None:
                    response += f"Stop loss: {stop_loss}\n"
                if take_profit_1 is not None:
                    response += f"Take profit 1: {take_profit_1}\n"
                if take_profit_2 is not None:
                    response += f"Take profit 2: {take_profit_2}\n"

                reason = decision.get("reason")
                if reason:
                    response += f"\nReason: {reason}\n"

                response += (
                    "\nThis is algorithmic market analysis, "
                    "not a guaranteed prediction or financial "
                    "advice."
                )

                return response

            except Exception as e:

                return (
                    "I couldn\'t complete the live gold "
                    "market analysis because the market "
                    "data or analysis pipeline returned "
                    "an error: "
                    + str(e)
                )


    def _thread(self):
        """Verbatim session transcript (B25): every turn, nothing truncated."""
        t = getattr(self, "_thread_mem", None)
        if t is None:
            import os as _os
            from core.conversation.thread_memory import ThreadMemory
            t = ThreadMemory(
                persist=_os.environ.get("DT_NO_THREAD_LOG") != "1"
            )
            self._thread_mem = t
        return t

    def _prefs(self):
        p = getattr(self, "_prefs_obj", None)
        if p is None:
            from core.conversation.preferences import ConversationPrefs
            p = ConversationPrefs(persist=self._speaker_is_todd())
            self._prefs_obj = p
        return p

    def _show_sources(self):
        try:
            return bool(self._prefs().get("show_sources", True))
        except Exception:
            return True

    def _dialogue_act(self, message):
        """Greetings, thanks, feedback, preferences: answered without model or retrieval."""
        try:
            import time as _time
            from core.conversation import dialogue_acts as _da
            act = _da.classify(message)
            if act is None:
                return None
            _is_todd = self._speaker_is_todd()
            _last = self._thread().last()
            _stats = None
            if _is_todd and act == "status":
                try:
                    from core.identity.identity_journal import IdentityJournal
                    _stats = IdentityJournal().stats()
                except Exception:
                    _stats = None
            text, effects = _da.build_reply(act, {
                "name": getattr(self.model_bridge.speaker, "name", None),
                "is_todd": _is_todd,
                "message": message,
                "thread": self._thread(),
                "journal_stats": _stats,
                "last_assistant": _last["assistant"] if _last else "",
                "hour": _time.localtime().tm_hour,
            })
        except Exception:
            return None
        if not text:
            return None
        _pref = effects.get("pref")
        if _pref:
            try:
                self._prefs().set(_pref[0], _pref[1])
            except Exception:
                pass
        _jr = effects.get("journal")
        if _jr and self._speaker_is_todd():
            try:
                from core.identity.identity_journal import IdentityJournal
                IdentityJournal().record(_jr[0], _jr[1])
            except Exception as _jexc:
                print(f"[journal] write failed: {_jexc}", file=__import__("sys").stderr)
        self._thread_route = "act:" + act
        return text

    def _continuation_reply(self, message):
        """Bare follow-ups (why / how / do it) resolved from the thread record (B32)."""
        try:
            from core.conversation.continuations import answer as _ans
            out = _ans(message, self._thread())
        except Exception:
            return None
        if out is not None:
            self._thread_route = "continuation"
        return out

    def _capability_reply(self, message):
        """What Digital Todd can and cannot do, from the written capability list (B31, B38)."""
        try:
            from core.identity.capabilities import answer as _ans
            out = _ans(message)
        except Exception:
            return None
        if out is not None:
            self._thread_route = "capability"
        return out

    def _thread_recall(self, message):
        """Deterministic answer about the conversation itself, or None."""
        try:
            from core.conversation.recall_skills import answer_recall
            out = answer_recall(
                message, self._thread(),
                allow_previous=self._speaker_is_todd(),
            )
        except Exception:
            return None
        if out is not None:
            self._thread_route = "recall"
        return out

    def answer(
        self,
        message: str
    ):

        self._thread_route = ""
        self._turn_notes = []

        response = self._answer_impl(message)

        self.remember_turn(message, response)

        try:
            self._thread().add(
                message, response, getattr(self, "_thread_route", ""),
                is_todd=self._speaker_is_todd(),
                notes=getattr(self, "_turn_notes", None),
            )
        except Exception:
            pass

        return response

    def _answer_impl(
        self,
        message: str
    ):

        self.remember_conversation(
            message
        )

        text = message.lower().strip()

        _recalled = self._thread_recall(message)
        if _recalled is not None:
            return _recalled

        # --------------------------------
        # IDENTITY GROWTH -- LIVE WRITE PATH
        # --------------------------------

        remember_triggers = (
            "remember that ",
            "remember this: ",
            "remember this -- ",
            "note that ",
            "please remember that ",
        )

        for trigger in remember_triggers:

            if text.startswith(trigger):

                if not self._speaker_is_todd():

                    return (
                        "Only Todd can teach me new things about "
                        "myself or add to what I remember long "
                        "term -- that keeps my self-model "
                        "trustworthy. I can still chat with you "
                        "normally."
                    )

                fact = message[len(trigger):].strip()

                if not fact:

                    return (
                        "I didn't catch what to remember -- "
                        "say it again after \"remember that\"."
                    )

                from core.identity.todd_profile import (
                    ToddProfile
                )

                from core.conversation.memory_typing import (
                    classify as _classify_memory
                )

                _mkind = _classify_memory(fact)
                profile = ToddProfile()
                profile.record_idea(fact, tag="remembered_" + _mkind)

                try:
                    from core.identity.identity_journal import (
                        IdentityJournal
                    )
                    if _mkind != "task":
                        IdentityJournal().record(_mkind, fact)
                except Exception as _jexc:
                    import sys as _jsys
                    print(
                        f"[journal] write failed: {_jexc}",
                        file=_jsys.stderr,
                    )

                total = len(profile.recent_ideas(limit=10000))

                if _mkind == "task":
                    return (
                        "Noted as a task, not a fact. I cannot carry out "
                        "tasks yet, so nothing was done. "
                        f"I have {total} remembered items on record now."
                    )

                return (
                    f"Noted -- that's now part of what I "
                    f"actually remember, not just something "
                    f"logged in passing. I have {total} "
                    f"remembered items on record now."
                )

        # --------------------------------
        # EXPLICIT UNVERIFIED MODEL ANSWER
        # --------------------------------

        if text.startswith("model:"):

            _q = message.strip()[len("model:"):].strip()

            if not _q:
                return "Nothing after model: -- ask the question."

            self._precision_bypass = True
            try:
                _out = self.cognitive_response(_q)
            finally:
                self._precision_bypass = False

            return (
                "[unverified local-model answer -- not checked "
                "against my sources]\n" + str(_out)
            )

        # --------------------------------
        # IDENTITY JOURNAL -- TODD-ONLY ENTRIES
        # --------------------------------

        if self._speaker_is_todd():

            for _prefix, _kind in (
                ("decision:", "decision"),
                ("lesson:", "lesson"),
                ("milestone:", "milestone"),
            ):

                if text.startswith(_prefix):

                    _entry = message[len(_prefix):].strip()

                    if not _entry:
                        return (
                            f"Nothing after '{_prefix}' -- "
                            "say what to log."
                        )

                    try:
                        from core.identity.identity_journal import (
                            IdentityJournal
                        )
                        _row = IdentityJournal().record(
                            _kind, _entry
                        )
                    except Exception as _jexc:
                        return f"Could not write to my journal: {_jexc}"

                    return (
                        f"Logged as a {_kind} (entry #{_row['seq']}). "
                        "It is part of my identity journal now and "
                        "carries into future sessions."
                    )

        _act = self._dialogue_act(message)
        if _act is not None:
            return _act

        _cont = self._continuation_reply(message)
        if _cont is not None:
            return _cont

        _cap = self._capability_reply(message)
        if _cap is not None:
            return _cap

        # --------------------------------
        # LIVE GOLD TRADING REQUESTS
        # --------------------------------

        trading_terms = {
            "gold",
            "xau",
            "xauusd",
            "xau/usd",
            "gold price",
            "gold signal",
            "gold trade",
            "gold trading",
            "gold analysis",
            "gold market",
            "buy gold",
            "sell gold",
            "entry",
            "stop loss",
            "stop-loss",
            "take profit",
            "take-profit",
            "target",
            "targets",
            "trade setup",
            "trading setup",
            "signal",
        }

        trading_request = any(
            term in text
            for term in trading_terms
        )

        if trading_request:

            if self._speaker_is_todd():
                return self.trading_response(
                    message
                )

            return (
                "Live trade detail (entry, stop loss, take profit) "
                "is reserved for Todd. I can confirm BSTM-X is "
                "running in SIGNAL_ONLY mode -- no order execution "
                "happens through this system regardless of who's "
                "asking."
            )

        # --------------------------------
        # GREETINGS
        # --------------------------------

        if text in {
            "hi",
            "hello",
            "hey",
            "hey digital todd",
            "hello digital todd",
        }:

            if self._speaker_is_todd():
                return (
                    "Hello Todd. "
                    "I'm here. "
                    "What would you like to explore?"
                )

            return (
                f"Hello {self._speaker_name()}. "
                "I'm Digital Todd -- built by Todd, "
                "not by an AI company. "
                "I don't have shared history with you "
                "the way I do with him. "
                "What can I help you with?"
            )


        # --------------------------------
        # REAL LESSONS -- ADVICE / WISDOM QUESTIONS
        # --------------------------------

        wisdom_triggers = (
            "what have you learned",
            "what matters most",
            "what's the biggest lesson",
            "whats the biggest lesson",
            "give me some advice",
            "give me advice",
            "what should i know",
            "what is the most important lesson",
        )

        if any(t in text for t in wisdom_triggers):

            from core.identity.core_judgment import (
                get_lesson
            )

            picked = get_lesson()

            return (
                f"{picked['lesson']}"
                + chr(10) + chr(10)
                + f"{picked['context']}"
                + chr(10) + chr(10)
                + "That's Todd's lived experience, not "
                "something I've lived myself -- but it's real, "
                "and it's part of why BSTM is built the way "
                "it is."
            )


        # --------------------------------
        # WHO AM I TO YOU (speaker relationship)
        # --------------------------------

        if (
            "who am i" in text
            or "what am i to you" in text
            or "do you know who i am" in text
            or "do you know me" in text
            or "who are you speaking with" in text
            or "who are you talking to" in text
            or "who are you talking with" in text
            or "who is this" in text
        ):

            return self._answer_who_am_i()

        # --------------------------------
        # IDENTITY QUESTIONS ABOUT TODD
        # --------------------------------

        if (
            "who is todd" in text
            or "who's todd" in text
            or "whos todd" in text
            or "who is thobo" in text
            or "who is atlang" in text
            or "who is mosanako" in text
            or "who's atlang" in text
            or "who's mosanako" in text
            or "who is my creator" in text
            or "todd trying to" in text
            or "todd building" in text
            or "todd working on" in text
            or "todd interested in" in text
            or "todd thinking" in text
            or "what is todd" in text
            or "what todd" in text
        ):

            return self._answer_who_is_todd()


        # --------------------------------
        # DICTIONARY LOOKUP (free public API,
        # zero-LLM -- never depends on the local
        # model, so it can't time out or garble)
        # --------------------------------

        try:

            from core.knowledge.external.dictionary import (
                is_definition_question,
                lookup,
            )

            if is_definition_question(text):

                definition = lookup(text)

                if definition:
                    return definition

        except Exception:
            pass


        # --------------------------------
        # QUESTIONS ABOUT DIGITAL TODD ITSELF
        # --------------------------------

        if not self._is_analytical_question(text) and (
            "what is digital todd" in text
            or "what's digital todd" in text
            or "who is digital todd" in text
            or "who's digital todd" in text
            or "who are you" in text
            or "what are you" in text
            or "tell me about yourself" in text
            or "tell me about your self" in text
            or "describe your self" in text
            or "describe yourself" in text
            or "what can you do" in text
        ):

            return self._answer_who_is_digital_todd()


        # --------------------------------
        # INFRASTRUCTURE / SELF-HOSTING QUESTIONS
        # --------------------------------

        if (
            "where do you run" in text
            or "where are you hosted" in text
            or "what do you run on" in text
            or "your infrastructure" in text
            or "where do you live" in text
            or "what powers you" in text
        ):

            return self._answer_infrastructure()


        # --------------------------------
        # ECOSYSTEM TERM QUESTIONS
        # --------------------------------

        from core.identity.ecosystem_facts import (
            match_ecosystem_terms,
            match_department,
        )

        ecosystem_terms = match_ecosystem_terms(text)
        department = match_department(text)

        is_question = (
            "what is" in text
            or "what's" in text
            or "tell me about" in text
            or "explain" in text
        )

        if (
            department
            and is_question
            and not self._is_analytical_question(text)
        ):

            return self._answer_department(department)

        if (
            ecosystem_terms
            and is_question
            and not self._is_analytical_question(text)
        ):

            return self._answer_ecosystem_terms(
                ecosystem_terms
            )


        # --------------------------------
        # MEMORY QUESTIONS
        # --------------------------------

        if (
            "what do you know" in text
            or "what do you remember" in text
        ):

            states = self.search_states(
                message
            )

            memories = self.search_memory(
                message
            )

            if states:

                state = states[0]

                response = (
                    f"Based on my current cognitive state "
                    f"for {state.subject}, I understand that:\n\n"
                    f"{state.current_understanding}\n\n"
                    f"Epistemic status: "
                    f"{state.epistemic_status}\n"
                )

                if state.confidence is not None:

                    response += (
                        f"Confidence: "
                        f"{state.confidence:.2f}\n"
                    )

                if state.unresolved_questions:

                    response += (
                        "\nUnresolved questions:\n"
                    )

                    for question in (
                        state.unresolved_questions
                    ):

                        response += (
                            f"- {question}\n"
                        )

                return response


            if memories:

                from core.precision import evidence_first as _ef2

                _qt = set(_ef2.key_terms(message)) - {
                    "remember", "remembered", "know", "recall", "told",
                    "tell", "said", "say", "discussed", "memory",
                }
                topics = []
                for entry in memories[:5]:
                    subj = getattr(entry, 'subject', None)
                    if (
                        subj
                        and subj not in topics
                        and (not _qt or (_qt & set(_ef2.tokens(subj))))
                    ):
                        topics.append(subj)

                if topics:
                    response = (
                        "Topics we've actually discussed "
                        "that relate to this:" + chr(10) + chr(10)
                    )
                    for t in topics:
                        response += f"- {t}" + chr(10)
                    return response

            # No ledger state or matching memory found --
            # fall through to the live cognitive engine below.


        # --------------------------------
        # WHY QUESTIONS
        # --------------------------------


        stale_triggers = (
            'what are you unsure about',
            'what are you uncertain about',
            'unresolved questions',
            "what's unresolved",
            'what have you not figured out',
        )
        if any(t in text for t in stale_triggers):
            summary = (
                self.orchestrator.learning
                .get_unresolved_summary()
            )
            if summary['open_count'] == 0:
                return (
                    'Nothing unresolved on record right now.'
                )

            stale = (
                self.orchestrator.learning
                .get_stale_unresolved_questions()
            )

            response = (
                f"{summary['open_count']} open question(s), "
                f"oldest one {summary['oldest_age_days']} "
                f"days unresolved."
                + chr(10) + chr(10)
            )

            if stale:
                response += (
                    'These have gone stale -- either sitting '
                    'too long or keep coming back without an '
                    'answer:' + chr(10)
                )
                for s in stale[:5]:
                    response += (
                        f"- {s['question']} "
                        f"({s['occurrences']}x, "
                        f"{s['age_days']}d)" + chr(10)
                    )

            return response
        if text.startswith("why"):

            states = self.search_states(
                message
            )

            if states:

                state = states[0]

                return (
                    f"My current understanding is:\n\n"
                    f"{state.current_understanding}\n\n"
                    f"But I should distinguish "
                    f"between what I know and what "
                    f"I infer.\n\n"
                    f"My confidence is "
                    f"{state.confidence}.\n\n"
                    f"I would need additional evidence "
                    f"to explain the causal relationship "
                    f"with high confidence."
                )

            # No matching reasoning state -- fall through to the
            # real cognitive_response() / model + RAG path below,
            # same as "tell me about" does after patch 019.


        # --------------------------------
        # UNCERTAINTY
        # --------------------------------

        if (
            (
                re.search(r"\buncertain\b", text)
                or "don't know" in text
                or "not sure" in text
            )
            and len(text.split()) <= 12
            and not self._is_analytical_question(text)
        ):

            return (
                "I am currently designed to preserve "
                "uncertainty rather than invent an answer.\n\n"
                "If I don't have enough evidence, "
                "I should say so."
            )

        # --------------------------------
        # GENERAL FALLBACK — LIVE COGNITIVE ENGINE
        # --------------------------------
        # Nothing above matched a deterministic fast path.
        # Route to the full cognitive cycle + local model
        # (orchestrator trace, knowledge-library evidence,
        # identity/speaker-aware system prompt) instead of a
        # canned "not enough information" reply.

        return self.cognitive_response(
            message
        )
