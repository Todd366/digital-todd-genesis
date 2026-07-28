from core.science.measurement import Measurement
from core.science.hypothesis import Hypothesis
from core.science.experiment import Experiment

from core.mathematics.statistics import (
    mean,
    variance,
    standard_deviation,
    z_score,
)

from core.mathematics.probability import (
    bayesian_update,
)

from core.mathematics.information import (
    entropy,
    self_information,
)


print()
print("===== SCIENTIFIC CORE TESTS =====")


measurement = Measurement(
    name="system_health",
    value=0.8,
    unit="score",
    source="synthetic_test",
    uncertainty=0.05,
)

assert measurement.value == 0.8
assert measurement.uncertainty == 0.05

print("[PASS] Measurement")


hypothesis = Hypothesis(
    statement="The system improves after learning",
    confidence=0.6,
)

hypothesis.add_support(
    "Previous learning cycle improved prediction accuracy"
)

hypothesis.add_counterevidence(
    "One experiment produced worse results"
)

hypothesis.add_prediction(
    "prediction_error decreases"
)

assert 0.0 <= hypothesis.confidence <= 1.0
assert len(hypothesis.evidence_for) == 1
assert len(hypothesis.evidence_against) == 1
assert len(hypothesis.predictions) == 1

print("[PASS] Hypothesis")


experiment = Experiment(
    name="Prediction Error Test",
    hypothesis_id=hypothesis.hypothesis_id,
)

experiment.add_prediction(
    variable="error",
    expected=0.20,
    tolerance=0.05,
)

experiment.add_observation(
    variable="error",
    actual=0.23,
)

results = experiment.compare()

assert len(results) == 1
assert results[0]["status"] == "within_tolerance"
assert results[0]["absolute_error"] == 0.03

print("[PASS] Experiment")


print()
print("===== MATHEMATICAL CORE TESTS =====")


values = [1.0, 2.0, 3.0, 4.0, 5.0]

assert mean(values) == 3.0

assert variance(values) == 2.0

assert round(
    standard_deviation(values),
    6,
) == round(
    2.0 ** 0.5,
    6,
)

z = z_score(
    5.0,
    values,
)

assert z > 0

print("[PASS] Statistics")


posterior = bayesian_update(
    prior=0.5,
    likelihood_if_true=0.8,
    likelihood_if_false=0.2,
)

assert round(
    posterior,
    6,
) == 0.8

print("[PASS] Probability")


h = entropy(
    [0.5, 0.5]
)

assert round(
    h,
    6,
) == 1.0

information = self_information(
    0.25
)

assert round(
    information,
    6,
) == 2.0

print("[PASS] Information Theory")


print()
print("===== OBJECT OUTPUT =====")

print("MEASUREMENT:")
print(measurement.to_dict())

print()
print("HYPOTHESIS:")
print(hypothesis.to_dict())

print()
print("EXPERIMENT:")
print(experiment.to_dict())

print()
print("MEAN:", mean(values))
print("VARIANCE:", variance(values))
print("STANDARD DEVIATION:", standard_deviation(values))
print("Z SCORE:", z)
print("BAYESIAN POSTERIOR:", posterior)
print("ENTROPY:", h)
print("SELF INFORMATION:", information)

print()
print("============================================================")
print("[PASS] BUILD 002 — SCIENTIFIC + MATHEMATICAL CORE")
print("============================================================")
