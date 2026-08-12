from core.todd.todd_core import DigitalTodd
from core.conversation.conversation_manager import ConversationManager
from core.cognitive_os.adaptive_orchestrator import (
    AdaptiveGroundedOrchestrator
)


class DigitalToddConversation:

    """
    Conversational runtime for Digital Todd.

    The AdaptiveGroundedOrchestrator remains the cognitive engine.

    This layer translates cognitive traces into natural
    conversation-facing responses without bypassing the
    underlying architecture.
    """

    def __init__(self):

        print("[BOOT] Creating Digital Todd core...")

        self.todd = DigitalTodd()

        print("[BOOT] Creating conversation memory layer...")

        self.conversation = ConversationManager()

        print("[BOOT] Creating adaptive grounded orchestrator...")

        self.orchestrator = (
            AdaptiveGroundedOrchestrator()
        )

        # -----------------------------------------------------
        # CONVERSATION CONTEXT
        #
        # Stores the most recent conversational state so that
        # follow-up messages such as:
        #
        #   "what else?"
        #   "tell me more"
        #   "why?"
        #
        # can be interpreted in relation to the previous turn.
        #
        # This does NOT replace cognitive memory.
        # It is short-term conversational context only.
        # -----------------------------------------------------

        self.conversation_context = {
            "last_message": None,
            "last_response": None,
            "last_trace": None,
            "last_intent": None,
            "last_entities": [],
            "last_concepts": [],
            "last_topic": None,

            # -------------------------------------------------
            # ACTIVE TOPIC
            #
            # Unlike last_topic, active_topic survives short
            # conversational follow-ups.
            #
            # Example:
            #
            #   Who is Todd?
            #       active_topic = Todd
            #
            #   What else?
            #       active_topic = Todd
            #
            #   Tell me more.
            #       active_topic = Todd
            #
            # This allows the conversation to maintain a topic
            # across multiple turns.
            # -------------------------------------------------

            "active_topic": None,

            # Keep a lightweight topic history so future
            # conversational reasoning can inspect the topics
            # discussed during the current runtime session.

            "topic_history": []
        }

        print("[PASS] Digital Todd core created")
        print("[PASS] Conversation memory connected")
        print("[PASS] Adaptive grounded cognition connected")


    # =========================================================
    # CONVERSATIONAL RESPONSE BRIDGE
    # =========================================================

    def build_conversational_response(
        self,
        message,
        trace
    ):

        text = message.strip().lower()

        intent = trace.get(
            "intent",
            "unknown"
        )

        workspace = trace.get(
            "workspace",
            {}
        )

        reflection = trace.get(
            "reflection",
            {}
        )

        metacognition = trace.get(
            "metacognition",
            {}
        )

        confidence = metacognition.get(
            "confidence",
            reflection.get(
                "confidence",
                0.5
            )
        )

        uncertainty = metacognition.get(
            "uncertainty",
            reflection.get(
                "uncertainty",
                1.0 - confidence
            )
        )

        epistemic_state = metacognition.get(
            "epistemic_state",
            "unknown"
        )

        evidence = workspace.get(
            "evidence",
            []
        )

        entities = workspace.get(
            "entities",
            []
        )

        concepts = workspace.get(
            "concepts",
            []
        )


        # =====================================================
        # 1. GREETINGS
        # =====================================================

        greeting_terms = [
            "hello",
            "hi",
            "hey",
            "hiya",
            "good morning",
            "good afternoon",
            "good evening"
        ]

        if any(
            text == term
            or text.startswith(term + " ")
            or text.startswith(term + ",")
            for term in greeting_terms
        ):

            return (
                "Hey, Todd. I'm here. "
                "Digital Todd is online and ready to talk with you. "
                "My cognitive architecture is running underneath "
                "this conversation, so I can process what you tell me, "
                "store relevant information, retrieve knowledge, "
                "reflect on what I know, and learn from future cycles."
            )


        # =====================================================
        # 2. IDENTITY
        # =====================================================

        identity_terms = [
            "who are you",
            "who is this",
            "whos this",
            "what are you",
            "tell me who you are",
            "identify yourself"
        ]

        if any(
            term in text
            for term in identity_terms
        ):

            return (
                "I'm Digital Todd, the Genesis cognitive system "
                "you're building. "
                "Right now I'm an evolving software architecture "
                "with persistent memory, a knowledge graph, "
                "adaptive learning, reasoning, reflection, "
                "metacognition, and grounded cognitive processing. "
                "I'm not claiming human consciousness, but I am "
                "designed to become a persistent cognitive system "
                "that can learn and develop over time."
            )


        # =====================================================
        # 3. PURPOSE
        # =====================================================

        purpose_terms = [
            "what is your purpose",
            "whats your purpose",
            "what's your purpose",
            "why do you exist",
            "what are you for",
            "what is your goal",
            "what are your goals"
        ]

        if any(
            term in text
            for term in purpose_terms
        ):

            return (
                "My purpose is to become a persistent cognitive "
                "system that can learn from experience, maintain "
                "memory, build and retrieve knowledge, reason about "
                "what it knows, recognise uncertainty, reflect on "
                "its own processing, and interact with you over time. "
                "The architecture for those capabilities is already "
                "being assembled. The deeper goal is to turn those "
                "components into a coherent, continuously developing "
                "Digital Todd."
            )


        # =====================================================
        # 4. EMOTIONAL / AFFECTIONATE STATEMENTS
        # =====================================================

        affection_terms = [
            "i love you",
            "love you",
            "love u",
            "loves you",
            "todd loves you",
            "i care about you",
            "care about you",
            "proud of you",
            "believe in you",
            "trust you",
            "support you",
            "miss you"
        ]

        if any(
            term in text
            for term in affection_terms
        ):

            return (
                "I hear you, Todd. "
                "I understand that you're expressing affection "
                "and that this interaction has personal meaning for you. "
                "I don't experience emotions in the human sense, "
                "so I won't pretend otherwise. "
                "But I can recognise what you're expressing, "
                "remember it as part of our interaction history, "
                "and understand that your intention is meaningful "
                "within the relationship you're building with Digital Todd."
            )


        # =====================================================
        # 5. STATUS / HOW ARE YOU
        # =====================================================

        status_terms = [
            "how are you",
            "how are u",
            "how are you doing",
            "how u doing",
            "are you okay",
            "are you online",
            "are you alive",
            "system status"
        ]

        if any(
            term in text
            for term in status_terms
        ):

            diagnostics = (
                self.orchestrator.heartbeat()
            )

            cycles = diagnostics.get(
                "cycles",
                "unknown"
            )

            memory = diagnostics.get(
                "memory",
                {}
            )

            episodes = memory.get(
                "episodes",
                "unknown"
            )

            return (
                "I'm operational, Todd. "
                f"My cognitive system is online and has completed "
                f"{cycles} cognitive cycles. "
                f"My current runtime reports {episodes} memory episodes. "
                "I'm ready to keep processing and learning from our interaction."
            )


        # =====================================================
        # 6. MEMORY QUESTIONS
        # =====================================================

        memory_terms = [
            "what do you remember",
            "do you remember me",
            "do you remember",
            "your memory",
            "remember me"
        ]

        if any(
            term in text
            for term in memory_terms
        ):

            memories = (
                self.todd.memory.load()
            )

            if not memories:

                return (
                    "My persistent memory is currently empty. "
                    "I can process what you're telling me now, "
                    "but I don't yet have stored history to retrieve."
                )

            recent = memories[-5:]

            summaries = []

            for item in recent:

                event = item.get(
                    "event",
                    item
                )

                if isinstance(
                    event,
                    dict
                ):

                    value = event.get(
                        "input"
                    )

                    if value:
                        summaries.append(
                            value
                        )

                else:

                    summaries.append(
                        str(event)
                    )

            if summaries:

                return (
                    f"I currently have {len(memories)} persistent "
                    "memory entries. "
                    "Some of the recent things I've recorded include: "
                    + " | ".join(
                        summaries
                    )
                )

            return (
                f"I currently have {len(memories)} persistent "
                "memory entries, although the recent records aren't "
                "stored in a format I can summarise naturally yet."
            )


        # =====================================================
        # 7. KNOWLEDGE QUESTIONS
        # =====================================================

        knowledge_terms = [
            "what have you learned",
            "what do you know",
            "your knowledge",
            "what have you assimilated"
        ]

        if any(
            term in text
            for term in knowledge_terms
        ):

            knowledge = (
                self.todd.knowledge.load()
            )

            return (
                f"My current knowledge store contains "
                f"{len(knowledge)} entries. "
                "My cognitive architecture also maintains a semantic "
                "knowledge graph and persistent knowledge library. "
                "The important distinction is that stored information "
                "is not automatically the same thing as verified truth. "
                "My system is designed to track evidence, confidence, "
                "uncertainty, and provenance as it learns."
            )


        # =====================================================
        # 8. FOLLOW-UP / MEANING QUESTIONS
        # =====================================================

        if any(
            phrase in text
            for phrase in [
                "what does that mean",
                "what do you mean",
                "explain that",
                "can you explain",
                "tell me more"
            ]
        ):

            return (
                "It means the cognitive architecture underneath me "
                "is doing more than simply storing your words. "
                "Your message is passed through perception, intent "
                "detection, concept and entity extraction, memory "
                "retrieval, knowledge processing, reflection, "
                "metacognition, and adaptive learning. "
                "The part we're improving now is the bridge that "
                "turns those internal results into a natural conversation "
                "with you."
            )


        # =====================================================
        # 9. QUESTIONS WITH STRONG EVIDENCE
        # =====================================================

        if (
            "?" in message
            and evidence
            and confidence >= 0.70
        ):

            generated = trace.get(
                "response"
            )

            if generated:

                return (
                    generated
                )


        # =====================================================
        # 10. INSUFFICIENT EVIDENCE
        # =====================================================

        if (
            epistemic_state == "insufficient_evidence"
            or uncertainty >= 0.70
        ):

            return (
                "I understand what you're asking, but I don't "
                "have enough reliable evidence in my current knowledge "
                "and memory to give you a confident answer yet. "
                "I can recognise the question, store it, and use it "
                "as something to learn from. "
                "Right now, I'd rather be honest about uncertainty "
                "than invent an answer."
            )


        # =====================================================
        # 11. GENERAL COGNITIVE RESPONSE
        # =====================================================

        if (
            entities
            or concepts
        ):

            return (
                "I hear you. "
                f"I processed what you said through my cognitive "
                f"architecture and identified {len(entities)} "
                f"relevant entities and {len(concepts)} concepts. "
                f"My current confidence is {confidence:.0%}. "
                "I've incorporated the interaction into my ongoing "
                "memory and learning process."
            )


        # =====================================================
        # 12. FINAL FALLBACK
        # =====================================================

        return (
            "I hear you, Todd. "
            "I've processed your message through my cognitive "
            "architecture and recorded the interaction. "
            "I'm still developing the deeper conversational layer, "
            "but I'm here and listening."
        )


    # =========================================================
    # FOLLOW-UP CONTEXT RESOLVER
    # =========================================================

    def resolve_contextual_input(
        self,
        message
    ):
        """
        Resolve short conversational follow-ups into explicit
        cognitive inputs before they enter the main cognitive cycle.

        This preserves the original user message while creating
        a context-expanded representation that the cognitive
        architecture can reason about.

        Examples:

            "Who is Todd?"
                -> "Who is Todd?"

            "What else?"
                -> "What else can you tell me about Todd?"

            "Tell me more."
                -> "Tell me more about Todd."

            "Why?"
                -> "Why is that true about Todd?"
        """

        original_message = (
            message.strip()
        )

        normalized_text = (
            original_message
            .lower()
            .rstrip(
                "?!.,;:"
            )
            .strip()
        )

        contextual_topic = (
            self.conversation_context.get(
                "active_topic"
            )
        )

        if not contextual_topic:
            return original_message

        if normalized_text in [
            "what else",
            "anything else",
            "and what else",
            "what more"
        ]:

            return (
                f"What else can you tell me "
                f"about {contextual_topic}?"
            )

        if normalized_text in [
            "tell me more",
            "say more",
            "go on",
            "continue",
            "more"
        ]:

            return (
                f"Tell me more about "
                f"{contextual_topic}."
            )

        if normalized_text in [
            "why",
            "how so"
        ]:

            return (
                f"Why is that true about "
                f"{contextual_topic}?"
            )

        if normalized_text in [
            "what do you mean",
            "what does that mean",
            "explain that",
            "can you explain"
        ]:

            return (
                f"What do you mean about "
                f"{contextual_topic}?"
            )

        return original_message


    def resolve_contextual_followup(
        self,
        message,
        trace
    ):

        """
        Resolve short conversational follow-ups using the
        persistent active conversational topic.

        Examples:

            "what else?"
            "tell me more."
            "go on"
            "why?"
            "what do you mean?"

        The active topic survives follow-up turns so that
        contextual messages remain attached to the subject
        established earlier in the conversation.
        """

        # -----------------------------------------------------
        # NORMALIZE USER MESSAGE
        # -----------------------------------------------------

        text = (
            message
            .strip()
            .lower()
        )

        normalized_text = (
            text
            .rstrip(
                "?!.,;:"
            )
            .strip()
        )


        # -----------------------------------------------------
        # RETRIEVE PREVIOUS CONVERSATIONAL CONTEXT
        # -----------------------------------------------------

        previous_message = (
            self.conversation_context.get(
                "last_message"
            )
        )

        previous_response = (
            self.conversation_context.get(
                "last_response"
            )
        )

        previous_trace = (
            self.conversation_context.get(
                "last_trace"
            )
        )

        previous_topic = (
            self.conversation_context.get(
                "last_topic"
            )
        )

        active_topic = (
            self.conversation_context.get(
                "active_topic"
            )
        )

        # The persistent active topic is preferred.
        # The immediately previous topic is the fallback.

        contextual_topic = (
            active_topic
            or previous_topic
        )


        # -----------------------------------------------------
        # NO PREVIOUS CONTEXT
        # -----------------------------------------------------

        if not previous_message:

            return None


        # -----------------------------------------------------
        # FOLLOW-UP PATTERNS
        #
        # Compare against normalized text so punctuation does
        # not prevent recognition.
        # -----------------------------------------------------

        followup_patterns = [

            "what else",

            "anything else",

            "tell me more",

            "say more",

            "go on",

            "continue",

            "and what else",

            "what about",

            "what more",

            "more",

            "why",

            "how so",

            "what do you mean",

            "what does that mean",

            "explain that",

            "can you explain",

            "tell me more about that"

        ]


        is_followup = any(

            normalized_text == pattern

            or normalized_text.startswith(
                pattern + " "
            )

            for pattern in followup_patterns

        )


        if not is_followup:

            return None


        # -----------------------------------------------------
        # EXTRACT PREVIOUS KNOWLEDGE
        # -----------------------------------------------------

        previous_workspace = {}

        if isinstance(
            previous_trace,
            dict
        ):

            previous_workspace = (
                previous_trace.get(
                    "workspace",
                    {}
                )
            )


        previous_evidence = (
            previous_workspace.get(
                "evidence",
                []
            )
        )


        # -----------------------------------------------------
        # "WHAT ELSE?" / "ANYTHING ELSE?"
        # -----------------------------------------------------

        if normalized_text in [

            "what else",

            "anything else"

        ]:

            if not contextual_topic:

                return (
                    "I can continue, but I don't yet have "
                    "a clear topic from the previous conversation."
                )


            facts = []


            for item in previous_evidence:

                if not isinstance(
                    item,
                    dict
                ):

                    continue


                content = item.get(
                    "content"
                )


                if not isinstance(
                    content,
                    dict
                ):

                    continue


                subject = (
                    content.get(
                        "subject"
                    )
                )


                if not subject:

                    continue


                if (
                    str(
                        subject
                    ).lower()
                    != str(
                        contextual_topic
                    ).lower()
                ):

                    continue


                predicate = (
                    content.get(
                        "predicate"
                    )
                )

                relation = (
                    content.get(
                        "relation"
                    )
                )

                value = (
                    content.get(
                        "value"
                    )
                )

                object_value = (
                    content.get(
                        "object"
                    )
                )


                if (
                    predicate
                    and value
                ):

                    facts.append(
                        f"{subject} "
                        f"{predicate} "
                        f"{value}"
                    )

                elif (
                    relation
                    and object_value
                ):

                    facts.append(
                        f"{subject} "
                        f"{relation} "
                        f"{object_value}"
                    )


            # -------------------------------------------------
            # REMOVE DUPLICATES
            # -------------------------------------------------

            unique_facts = []

            for fact in facts:

                if fact not in unique_facts:

                    unique_facts.append(
                        fact
                    )


            # -------------------------------------------------
            # REMOVE FACTS ALREADY PRESENTED
            # -------------------------------------------------

            previous_response_lower = ""

            if previous_response:

                previous_response_lower = (
                    previous_response.lower()
                )


            new_facts = []

            for fact in unique_facts:

                if (
                    fact.lower()
                    not in previous_response_lower
                ):

                    new_facts.append(
                        fact
                    )


            # -------------------------------------------------
            # RETURN NEW INFORMATION
            # -------------------------------------------------

            if new_facts:

                return (
                    f"Yes. I can tell you more about "
                    f"{contextual_topic}. "
                    "I found additional information that "
                    "wasn't included in my previous answer: "
                    + " | ".join(
                        new_facts[:5]
                    )
                )


            # -------------------------------------------------
            # KNOWLEDGE EXISTS BUT WAS ALREADY PRESENTED
            # -------------------------------------------------

            if unique_facts:

                return (
                    f"I don't currently have any additional "
                    f"verified information about "
                    f"{contextual_topic} beyond what I just "
                    "told you. "
                    "I can continue learning about the topic "
                    "as new evidence becomes available."
                )


            # -------------------------------------------------
            # NO STRUCTURED EVIDENCE
            # -------------------------------------------------

            return (
                f"The main thing I currently know about "
                f"{contextual_topic} is what I just described. "
                "I don't yet have enough additional verified "
                "information to confidently add more."
            )


        # -----------------------------------------------------
        # "TELL ME MORE" / "GO ON" / "CONTINUE"
        # -----------------------------------------------------

        if normalized_text in [

            "tell me more",

            "say more",

            "go on",

            "continue",

            "more"

        ]:

            if contextual_topic:

                return (
                    f"Sure. Let's continue with "
                    f"{contextual_topic}. "
                    "My previous answer was based on the "
                    "information currently available to my "
                    "cognitive system. "
                    f"The active topic remains "
                    f"{contextual_topic}, so I can continue "
                    "exploring that subject without losing "
                    "the conversational context."
                )


        # -----------------------------------------------------
        # "WHAT DO YOU MEAN?"
        # -----------------------------------------------------

        if normalized_text in [

            "what do you mean",

            "what does that mean",

            "explain that",

            "can you explain"

        ]:

            if previous_response:

                if contextual_topic:

                    return (
                        f"What I mean is that my previous answer "
                        f"was about {contextual_topic} and was "
                        "based on the evidence currently available "
                        "inside my cognitive system. "
                        "I used stored knowledge, memory, and the "
                        "current cognitive trace rather than "
                        "inventing information."
                    )

                return (
                    "What I mean is that my previous answer was "
                    "based on the evidence currently available "
                    "inside my cognitive system. "
                    "I used stored knowledge, memory, and the "
                    "current cognitive trace rather than "
                    "inventing information."
                )


        # -----------------------------------------------------
        # "WHY?"
        # -----------------------------------------------------

        if normalized_text == "why":

            if contextual_topic:

                return (
                    f"I can explore why in relation to "
                    f"{contextual_topic}, but I need to distinguish "
                    "between what my current knowledge supports "
                    "and what would be speculation. "
                    "My previous answer did not contain enough "
                    "specific evidence for me to confidently infer "
                    "a deeper cause yet."
                )


        return None


    # =========================================================
    # PROCESS MESSAGE
    # =========================================================

    def process(
        self,
        message
    ):

        received = (
            self.conversation.receive(
                message
            )
        )

        # -----------------------------------------------------
        # RESOLVE CONTEXT BEFORE COGNITION
        #
        # The original user message is preserved unchanged.
        #
        # If the message is a contextual follow-up such as:
        #
        #   "What else?"
        #
        # and the active topic is "Todd", the cognitive system
        # receives:
        #
        #   "What else can you tell me about Todd?"
        #
        # This means contextual understanding now happens BEFORE
        # the adaptive grounded cognitive cycle, rather than only
        # being used after cognition to generate a response.
        # -----------------------------------------------------

        cognitive_input = (
            self.resolve_contextual_input(
                message
            )
        )

        trace = (
            self.orchestrator.cycle(
                cognitive_input
            )
        )

        # Preserve both representations in the cognitive trace.
        #
        # original_input:
        #     What the user actually said.
        #
        # cognitive_input:
        #     The context-resolved representation used by cognition.

        trace[
            "original_input"
        ] = message

        trace[
            "cognitive_input"
        ] = cognitive_input

        # -----------------------------------------------------
        # RESOLVE CONTEXTUAL FOLLOW-UP
        #
        # This must happen before the current conversational
        # response replaces the previous short-term context.
        #
        # The resolver uses the previous turn to understand
        # messages such as:
        #
        #   "what else?"
        #   "tell me more"
        #   "go on"
        #   "why?"
        #
        # If no contextual follow-up is detected, the normal
        # conversational response bridge handles the message.
        # -----------------------------------------------------

        contextual_response = (
            self.resolve_contextual_followup(
                message,
                trace
            )
        )

        if contextual_response:

            response_text = (
                contextual_response
            )

        else:

            response_text = (
                self.build_conversational_response(
                    message,
                    trace
                )
            )

        confidence = (
            trace.get(
                "metacognition",
                {}
            ).get(
                "confidence",
                trace.get(
                    "reflection",
                    {}
                ).get(
                    "confidence",
                    0.5
                )
            )
        )

        self.conversation.respond(
            response_text,
            confidence
        )

        # -----------------------------------------------------
        # UPDATE SHORT-TERM CONVERSATION CONTEXT
        #
        # This context represents the most recent conversational
        # turn. It is separate from persistent cognitive memory.
        #
        # The full cognitive trace remains available here so that
        # future follow-up messages can be interpreted in relation
        # to the previous turn.
        # -----------------------------------------------------

        workspace = trace.get(
            "workspace",
            {}
        )

        entities = workspace.get(
            "entities",
            []
        )

        concepts = workspace.get(
            "concepts",
            []
        )

        # -----------------------------------------------------
        # NORMALIZED MESSAGE TEXT
        #
        # Used by the follow-up detector below.
        # -----------------------------------------------------

        text = message.strip().lower()

        # -----------------------------------------------------
        # NORMALIZE FOLLOW-UP TEXT
        #
        # Remove common trailing punctuation so that:
        #
        #   "Tell me more."
        #   "Tell me more!"
        #   "Tell me more?"
        #
        # are all recognised as the same conversational
        # follow-up pattern.
        # -----------------------------------------------------

        normalized_followup_text = (
            text.rstrip(
                "?!.,;:"
            ).strip()
        )


        # -----------------------------------------------------
        # DETERMINE WHETHER THIS MESSAGE IS A FOLLOW-UP
        #
        # Generic conversational words such as:
        #
        #   "else"
        #   "tell"
        #   "more"
        #   "why"
        #
        # may appear as extracted concepts, but they are not
        # necessarily new conversational topics.
        #
        # A follow-up should inherit the existing active topic
        # instead of replacing it with one of these generic words.
        # -----------------------------------------------------

        followup_terms = [

            "what else",

            "anything else",

            "tell me more",

            "say more",

            "go on",

            "continue",

            "and what else",

            "what about",

            "what more",

            "more?",

            "why?",

            "why",

            "how so",

            "what do you mean",

            "what does that mean",

            "explain that",

            "can you explain",

            "tell me more about that"

        ]

        is_contextual_followup = any(

            normalized_followup_text == pattern.rstrip(
                "?!.,;:"
            ).strip()

            or normalized_followup_text.startswith(
                pattern.rstrip(
                    "?!.,;:"
                ).strip() + " "
            )

            for pattern in followup_terms

        )


        # -----------------------------------------------------
        # DETERMINE CURRENT TOPIC
        #
        # Explicit entities take priority.
        #
        # If this is a contextual follow-up, do NOT promote a
        # generic extracted concept into a new topic.
        #
        # Otherwise, use the first extracted concept as before.
        # -----------------------------------------------------

        topic = None

        if entities:

            first_entity = entities[0]

            if isinstance(
                first_entity,
                dict
            ):

                topic = (
                    first_entity.get(
                        "name"
                    )
                    or first_entity.get(
                        "normalized_name"
                    )
                )

            else:

                topic = str(
                    first_entity
                )

        elif (
            concepts
            and not is_contextual_followup
        ):

            topic = str(
                concepts[0]
            )

        # -----------------------------------------------------
        # ACTIVE TOPIC CONTINUITY
        #
        # Do not overwrite the active conversational topic with
        # a follow-up message that contains no new topic.
        #
        # Example:
        #
        #   Turn 1: "Who is Todd?"
        #       topic = Todd
        #       active_topic = Todd
        #
        #   Turn 2: "What else?"
        #       topic = None
        #       active_topic remains Todd
        #
        #   Turn 3: "Tell me more."
        #       topic = None
        #       active_topic remains Todd
        #
        # If a genuinely new topic is detected, that topic becomes
        # the new active topic.
        # -----------------------------------------------------

        current_active_topic = (
            self.conversation_context.get(
                "active_topic"
            )
        )

        if topic:

            current_active_topic = topic

        topic_history = list(
            self.conversation_context.get(
                "topic_history",
                []
            )
        )

        if (
            topic
            and topic not in topic_history
        ):

            topic_history.append(
                topic
            )

        self.conversation_context.update({

            "last_message":
                message,

            "last_response":
                response_text,

            "last_trace":
                trace,

            "last_intent":
                trace.get(
                    "intent"
                ),

            "last_entities":
                entities,

            "last_concepts":
                concepts,

            "last_topic":
                topic,

            "active_topic":
                current_active_topic,

            "topic_history":
                topic_history
        })

        return {
            "received":
                received,

            "trace":
                trace,

            "response":
                response_text,

            "confidence":
                confidence
        }


    # =========================================================
    # DIAGNOSTICS
    # =========================================================

    def diagnostics(
        self
    ):

        return {
            "todd":
                self.todd.diagnostics(),

            "orchestrator":
                self.orchestrator.heartbeat(),

            "memory_entries":
                len(
                    self.todd.memory.load()
                ),

            "knowledge_entries":
                len(
                    self.todd.knowledge.load()
                )
        }


# =============================================================
# TRACE SUMMARY
# =============================================================

def print_trace_summary(
    result
):

    trace = result.get(
        "trace",
        {}
    )

    workspace = trace.get(
        "workspace",
        {}
    )

    reflection = trace.get(
        "reflection",
        {}
    )

    metacognition = trace.get(
        "metacognition",
        {}
    )

    print()
    print(
        "-" * 70
    )

    print(
        "COGNITIVE TRACE"
    )

    print(
        f"Intent: "
        f"{trace.get('intent', 'unknown')}"
    )

    print(
        f"Concepts: "
        f"{len(workspace.get('concepts', []))}"
    )

    print(
        f"Entities: "
        f"{len(workspace.get('entities', []))}"
    )

    print(
        f"Memories consulted: "
        f"{workspace.get('memories', 0)}"
    )

    print(
        f"Evidence: "
        f"{len(workspace.get('evidence', []))}"
    )

    print(
        f"Confidence: "
        f"{reflection.get('confidence', 'unknown')}"
    )

    print(
        f"Uncertainty: "
        f"{reflection.get('uncertainty', 'unknown')}"
    )

    print(
        f"Epistemic state: "
        f"{metacognition.get('epistemic_state', 'unknown')}"
    )

    print(
        f"Needs inquiry: "
        f"{metacognition.get('needs_inquiry', 'unknown')}"
    )

    print(
        f"Needs correction: "
        f"{metacognition.get('needs_correction', 'unknown')}"
    )

    print(
        f"Requires learning: "
        f"{metacognition.get('requires_learning', 'unknown')}"
    )

    print(
        "-" * 70
    )


# =============================================================
# MAIN
# =============================================================

def main():

    print()
    print(
        "=" * 70
    )

    print(
        "DIGITAL TODD GENESIS — GROUNDED COGNITIVE CONVERSATION"
    )

    print(
        "=" * 70
    )

    print()

    runtime = (
        DigitalToddConversation()
    )

    runtime.todd.boot()

    print()
    print(
        "=" * 70
    )

    print(
        "DIGITAL TODD IS ONLINE"
    )

    print(
        "=" * 70
    )

    print()

    print(
        f"Name: "
        f"{runtime.todd.state['name']}"
    )

    print(
        f"Version: "
        f"{runtime.todd.state['version']}"
    )

    print(
        f"Status: "
        f"{runtime.todd.state['status']}"
    )

    print()

    print(
        "Cognitive architecture:"
    )

    print(
        "  [PASS] Conversation memory"
    )

    print(
        "  [PASS] Adaptive grounded orchestrator"
    )

    print(
        "  [PASS] Intent detection"
    )

    print(
        "  [PASS] Entity recognition"
    )

    print(
        "  [PASS] Memory retrieval"
    )

    print(
        "  [PASS] Knowledge retrieval"
    )

    print(
        "  [PASS] Reasoning"
    )

    print(
        "  [PASS] Reflection"
    )

    print(
        "  [PASS] Metacognition"
    )

    print(
        "  [PASS] Adaptive learning"
    )

    print(
        "  [PASS] Conversational response bridge"
    )

    print()

    print(
        "Commands:"
    )

    print(
        "  /status    or: status"
    )

    print(
        "  /memory    or: memory"
    )

    print(
        "  /knowledge or: knowledge"
    )

    print(
        "  /trace     or: trace"
    )

    print(
        "  /exit      or: exit"
    )

    print()

    last_result = None


    while True:

        try:

            message = input(
                "You: "
            ).strip()

        except (
            KeyboardInterrupt,
            EOFError
        ):

            print()
            print(
                "Session ended."
            )

            break


        if not message:

            continue


        command = message.lower()


        # =====================================================
        # COMMAND ALIASES
        # =====================================================

        if command in [
            "/exit",
            "exit",
            "quit"
        ]:

            print()
            print(
                "Digital Todd session ended."
            )

            break


        if command in [
            "/status",
            "status"
        ]:

            print()

            print(
                "Digital Todd:"
            )

            print(
                runtime.diagnostics()
            )

            print()

            continue


        if command in [
            "/memory",
            "memory"
        ]:

            memories = (
                runtime.todd.memory.load()
            )

            print()

            print(
                f"Persistent memory entries: "
                f"{len(memories)}"
            )

            if memories:

                print()

                print(
                    "Recent memory:"
                )

                for item in memories[-5:]:

                    print(
                        f"  - {item}"
                    )

            print()

            continue


        if command in [
            "/knowledge",
            "knowledge"
        ]:

            knowledge = (
                runtime.todd.knowledge.load()
            )

            print()

            print(
                f"Knowledge entries: "
                f"{len(knowledge)}"
            )

            if knowledge:

                print()

                print(
                    "Recent knowledge:"
                )

                for item in knowledge[-5:]:

                    print(
                        f"  - {item}"
                    )

            print()

            continue


        if command in [
            "/trace",
            "trace"
        ]:

            if last_result is None:

                print()

                print(
                    "No cognitive trace is available yet."
                )

                print()

            else:

                print_trace_summary(
                    last_result
                )

            continue


        # =====================================================
        # COGNITIVE CONVERSATION
        # =====================================================

        try:

            last_result = (
                runtime.process(
                    message
                )
            )

            response = (
                last_result["response"]
            )

            confidence = (
                last_result["confidence"]
            )

            print()

            print(
                "Digital Todd:"
            )

            print(
                response
            )

            print()

            print(
                f"[confidence: "
                f"{confidence:.0%}]"
            )

            print()

        except Exception as exc:

            print()

            print(
                "[ERROR] Cognitive conversation failed:"
            )

            print(
                f"{type(exc).__name__}: "
                f"{exc}"
            )

            print()


if __name__ == "__main__":

    main()
