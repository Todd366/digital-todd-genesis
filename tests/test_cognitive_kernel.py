from core.cognitive_os.kernel import CognitiveKernel


def test_kernel_initializes():

    todd = CognitiveKernel()

    assert todd.self_model.identity == "Digital Todd"

    assert "reasoning" in (
        todd.self_model.capabilities
    )


def test_kernel_processes_input():

    todd = CognitiveKernel()

    result = todd.cycle(
        "What is mathematics?"
    )

    assert result.input_text == (
        "What is mathematics?"
    )

    assert result.interpretation[
        "intent"
    ] == "question"


def test_kernel_creates_memory():

    todd = CognitiveKernel()

    todd.cycle(
        "Digital Todd is learning."
    )

    assert len(
        todd.episodic_memory
    ) == 1


def test_kernel_emits_events():

    todd = CognitiveKernel()

    todd.cycle(
        "Hello Digital Todd."
    )

    event_types = [
        event.event_type
        for event in todd.events
    ]

    assert "PERCEPTION" in event_types
    assert "REASONING" in event_types
    assert "REFLECTION" in event_types
    assert "LEARNING" in event_types
