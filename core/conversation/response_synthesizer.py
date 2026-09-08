
class ResponseSynthesizer:


    def synthesize(self, trace):

        text = trace.get(
            "input",
            ""
        ).lower()


        workspace = trace.get(
            "workspace",
            {}
        )


        confidence = workspace.get(
            "confidence",
            0
        )


        memories = workspace.get(
            "evidence",
            []
        )


        entities = workspace.get(
            "entities",
            []
        )


        # -----------------------------
        # GREETINGS
        # -----------------------------

        if any(
            word in text
            for word in [
                "hi",
                "hello",
                "hey",
                "hihi"
            ]
        ):

            return (
                "Hey Todd. "
                "I'm here. "
                "Digital Todd Genesis is online "
                "and ready to continue building "
                "and learning with you."
            )


        # -----------------------------
        # IDENTITY
        # -----------------------------

        if (
            "who are you" in text
            or "who is this" in text
            or "what are you" in text
        ):

            return (
                "I'm Digital Todd Genesis. "
                "I'm the cognitive system you're building. "
                "My current architecture includes "
                "persistent memory, knowledge storage, "
                "reasoning, reflection, metacognition, "
                "and adaptive learning."
            )


        # -----------------------------
        # PURPOSE
        # -----------------------------

        if (
            "purpose" in text
            or "why are you" in text
            or "what is your goal" in text
        ):

            return (
                "My current purpose is to become a "
                "persistent cognitive system that can "
                "process information, learn from "
                "experience, preserve knowledge, "
                "and improve through reflection."
            )


        # -----------------------------
        # HISTORY / MEMORY
        # -----------------------------

        if (
            "history" in text
            or "what do you know about us" in text
            or "what do you remember" in text
        ):

            return (
                "I know that Todd is the creator of "
                "Digital Todd Genesis. "
                "The project is focused on building "
                "a cognitive architecture with memory, "
                "reasoning, learning, and self-correction."
            )




        # -----------------------------
        # IDENTITY EXTENDED
        # -----------------------------

        if (
            "who is digital todd" in text
            or "what is digital todd" in text
            or "tell me about digital todd" in text
        ):

            return (
                "I'm Digital Todd Genesis. "
                "I'm the cognitive system you are building. "
                "My architecture contains memory, "
                "knowledge representation, reasoning, "
                "learning, reflection, and adaptive processing. "
                "I am currently developing through our interactions."
            )


        # -----------------------------
        # LEARNING STATEMENTS
        # -----------------------------

        if (
            "todd is " in text
            or "my name is " in text
            or "remember that" in text
            or "i want you to know" in text
        ):

            return (
                "I understand. "
                "I have identified this as information "
                "you are teaching me. "
                "I will process it through my memory "
                "and knowledge systems."
            )

        # -----------------------------
        # MODEL BRIDGE OUTPUT
        # -----------------------------

        model_bridge = trace.get(
            "model_bridge",
            {}
        )

        model_response = model_bridge.get(
            "result",
            ""
        )

        if not isinstance(model_response, str):
            model_response = ""

        if (
            model_bridge.get("invoked")
            and model_bridge.get("connected")
            and model_response
        ):

            return model_response


        # -----------------------------
        # UNKNOWN
        # -----------------------------

        if not memories:

            return (
                "I'm listening, Todd. "
                "I don't have enough context yet "
                "to answer that properly, but I can "
                "learn from the information you provide."
            )


        return (
            "I understand. "
            "I processed that through my cognitive "
            "architecture and updated my current "
            "understanding."
        )
