# Information -> Memory -> Experience -> Intelligence: A Four-System Architecture

Source: conceptual framework developed by Todd (with ChatGPT) exploring
what "information," "memory," and "intelligence" actually mean at a
mechanistic level -- both for biological systems (humans) and for
Digital Todd itself. This is a conceptual model, not proven fact --
it should be treated as a design lens, not an empirical law.

## 1. Information

Information = a distinguishable pattern/state that can make a
difference to a system's subsequent state or behavior.

Information can be classified several ways:
- By physical modality: light, sound, chemical, mechanical/tactile,
  internal physiological signals
- By representational form: sensory, symbolic, linguistic, spatial,
  temporal, relational, procedural, semantic, episodic, conceptual
- By origin: external (environment), internal (organism's own
  state), self-generated (thoughts, predictions, decisions)
- By pipeline state: source -> physical signal -> transduced
  representation -> encoded information -> transmitted ->
  processed -> integrated -> interpreted -> stored -> retrieved ->
  generated

Key distinction: information, representation, container, transport,
processing, storage, and retrieval are different functions, not
interchangeable terms. A "packet" is a transmission container, not
the universal container of all information.

## 2. Memory

Memory = a persistent change in a system that allows information
from the past to influence the system's future processing, behavior,
or internal state.

Four fundamental operations: Encode -> Consolidate -> Retain ->
Retrieve.

Types of memory:
- Sensory memory (extremely short-lived retention)
- Working memory (temporary maintenance and manipulation)
- Long-term memory, split into:
  - Declarative/explicit: episodic (events) and semantic (facts)
  - Non-declarative/implicit: skills, habits, conditioned responses

Also classified by timescale: immediate, short-term, intermediate,
long-term.

Critical insight on biological memory: there is no single
biological "box" equivalent to a computer's memory address. Memory
is represented through persistent changes distributed across neural
networks -- synaptic strength, connectivity, receptor properties,
neuronal excitability, structural changes. The container is not a
physical object; it's a persistent configuration/state of a network.

## 3. Experience / Learning

Experience is not simply "memory being used." It's the ongoing
interaction between a system, its internal state, and its
environment, producing feedback that can modify future behavior and
memory.

Pipeline: Information -> Perception -> Attention -> Interpretation
-> Internal State -> Prediction -> Action -> Environment -> Outcome
-> Feedback -> Learning -> Updated Memory/Models

Key stages:
- Perception: transforms incoming information into a usable
  representation
- Attention: determines what gets processing priority
- Interpretation: combines current information with memory/context
- Internal state: the same external information can produce
  different experiences depending on internal state
- Prediction: comparing "what I expected" against "what actually
  happened" is where learning comes from
- Feedback: the difference between expected and actual outcome
  becomes new information
- Learning: a relatively persistent change in capabilities,
  behavior, or internal models, produced by experience

Repeated experiences can produce generalized knowledge/models (e.g.
many instances of "object falls" become the general model "objects
fall toward the ground").

## 4. Intelligence

Intelligence = the capacity of a system to construct and use
internal representations/models to achieve goals, solve problems,
predict outcomes, make decisions, adapt, and generate effective
responses under changing conditions.

Pipeline: Input -> Representation -> Knowledge/Models -> Reasoning
-> Prediction -> Planning -> Decision -> Action -> Evaluation ->
Adaptation

Reasoning types: deduction, induction, abduction, analogical
reasoning, causal reasoning.

Intelligence is not a single component -- it's an organized set of
capabilities operating over information, memory, learned models,
goals, predictions, and feedback. It participates in a closed loop:
decision -> action -> outcome -> evaluation -> feedback -> model
update -> future decision. Without adaptation, a sophisticated
system becomes ineffective when conditions change.

## The Complete Closed Loop

```
INFORMATION -> MEMORY -> EXPERIENCE/LEARNING -> INTELLIGENCE
     ^                                               |
     |                                               v
     +----------------- NEW INFORMATION -------------+
```

Intelligence is not the final destination -- it's an emergent
functional layer operating on the entire preceding architecture,
while feeding decisions and actions back into Experience, which
generates new Information and changes Memory. The deeper
architecture is a closed adaptive information-processing loop, not
a linear chain.

## Human vs Machine: Physical Implementation

| Function | Machine | Human nervous system |
|---|---|---|
| Representation | Bits/patterns of bits | Neural/electrochemical patterns |
| Container | Registers, buffers, variables, files, packets | No single universal container |
| Transport | Buses, network links, interfaces | Axons, action potentials, synapses |
| Processing | CPU/GPU/accelerators | Neurons and neural networks |
| Short-term state | Registers/RAM/cache | Active neural states/activity |
| Long-term state | SSD/HDD/database | Persistent neural/synaptic changes |
| Retrieval | Read memory/storage | Reactivation/reconstruction |
| Learning | Modify stored data/models/parameters | Modify neural connections, synaptic strengths |

Critical caution: do not force one-to-one mappings like
"neuron = CPU" or "synapse = hard drive." These analogies are useful
only at a very high level and become misleading when precise. In
biological systems, representation + processing + transmission +
state change are entangled in the same structures (a neuron
receives, integrates, transforms, generates, and transmits all at
once). Conventional computers deliberately separate these functions
much more explicitly. This is one of the fundamental architectural
differences between conventional computers and biological brains --
worth keeping in mind when designing Digital Todd's own architecture,
since Digital Todd is closer to the machine side of this table, not
the biological side, despite modeling itself after a person.
