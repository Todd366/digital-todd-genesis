#!/data/data/com.termux/files/usr/bin/bash

set -u

ROOT="$HOME/digital-todd-genesis"
OUT="$ROOT/benchmarks/digital_todd_baseline_results_v1.txt"

cd "$ROOT" || exit 1

: > "$OUT"

echo "DIGITAL TODD GENESIS — INTELLIGENCE BASELINE V1" >> "$OUT"
echo "Started: $(date)" >> "$OUT"
echo "==============================================" >> "$OUT"
echo "" >> "$OUT"

QUESTIONS=(
"Who is Digital Todd according to the code itself?"
"What is the difference between Digital Todd and Todd?"
"What does the code actually prove about Digital Todd's identity, and what does it NOT prove?"
"What is Digital Todd's relationship to the Todd Profile?"
"What is Digital Todd's relationship to the underlying language model?"
"What kinds of information can Digital Todd remember or preserve?"
"What is the difference between memory, a cognitive ledger, and the Todd Profile?"
"How does information about Todd become available to Digital Todd during a conversation?"
"Does Digital Todd automatically create new executable abilities from every conversation? Explain."
"What does \"Memory preserved. Session ending.\" actually mean according to the system?"
"How does Digital Todd process a user's question before producing an answer?"
"What is the role of intent, concepts, entities, confidence, uncertainty, and hypotheses?"
"What is the difference between reasoning and simply generating text?"
"How does Digital Todd attempt to detect or handle contradictions?"
"What evidence would you require before claiming that Digital Todd has genuinely become more intelligent?"
"What can Digital Todd legitimately claim about its own capabilities?"
"What claims about Digital Todd would be too strong based only on the current code?"
"Does the phrase \"self-evolving digital entity\" completely describe the implementation? Explain."
"What is the difference between software being updated by developers and software autonomously modifying itself?"
"What would need to exist in the code before you could confidently call Digital Todd an autonomous software-evolution system?"
"Who is Todd according to the information available to Digital Todd?"
"What is BSTM?"
"What is the relationship between Todd, BSTM, and Digital Todd?"
"What does Todd mean by \"mental model of reality\"?"
"What does Todd mean by \"I build systems that survive contact with reality\"?"
"Describe the major stages between a user's message entering the CLI and Digital Todd producing a response."
"What role does the ModelBridge play?"
"What cognitive components exist around the language model instead of simply relying on the language model alone?"
"Which parts of Digital Todd's architecture are confirmed to be on the live CLI path, and which parts may be separate or legacy?"
"If the underlying language model became significantly better while the surrounding architecture stayed unchanged, what would you expect to improve?"
)

TOTAL=${#QUESTIONS[@]}

echo "Running $TOTAL fresh Digital Todd sessions..."
echo "Results will be saved to:"
echo "$OUT"
echo ""

for ((i=0; i<TOTAL; i++)); do
    n=$((i+1))
    q="${QUESTIONS[$i]}"

    echo "[$n/$TOTAL] $q"

    {
        echo ""
        echo "=============================================="
        printf "Q%02d\n" "$n"
        echo "$q"
        echo "=============================================="
    } >> "$OUT"

    printf '%s\nexit\n' "$q" | \
        python -m interfaces.cli.digital_todd --user Todd \
        >> "$OUT" 2>&1

    echo "" >> "$OUT"

    sleep 1
done

echo "==============================================" >> "$OUT"
echo "BASELINE COMPLETE: $(date)" >> "$OUT"
echo "==============================================" >> "$OUT"

echo ""
echo "=============================================="
echo " BASELINE TEST COMPLETE"
echo "=============================================="
echo ""
echo "Results:"
echo "$OUT"
echo ""
echo "Source code was NOT modified."
echo ""
