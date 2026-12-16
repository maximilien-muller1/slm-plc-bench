#!/usr/bin/env bash
# Run the whole benchmark on every task, then the analyses and the charts.
# About 2 hours on an M4 Max (the 32B Q8 model is the slowest); Claude API cost about $0.50.
#
# Run with Ollama running. For the cloud models, load the API key without echoing it (zsh),
# and keep the Mac awake during the run:
#   read -s "ANTHROPIC_API_KEY?API key: " && export ANTHROPIC_API_KEY
#   caffeinate -i bash scripts/run_all.sh
# Without an API key, only the local models run (no Claude, no cascade, no agent escalation).
# The summary is written to results/SUMMARY.md and the charts to docs/.

set -e
cd "$(dirname "$0")/.."
source .venv/bin/activate

CLOUD=1
if [ -z "$ANTHROPIC_API_KEY" ]; then
  echo "No ANTHROPIC_API_KEY: running the local models only (no Claude, no cascade, no agent escalation)."
  CLOUD=0
fi

pip install -q -r requirements-agent.txt
SUMMARY=results/SUMMARY.md
touch results/.run_start                               # files newer than this marker come from this run
echo "# Run of $(date '+%Y-%m-%d %H:%M'), $(ls -d tasks/*/ | wc -l | tr -d ' ') tasks" > "$SUMMARY"

run() { python -m scripts.run_experiment --repeats 3 "$@"; }

memory() {                                             # memory used by the loaded model (SIZE column)
  echo -e "\n\`\`\`\n$(ollama ps)\n\`\`\`" >> "$SUMMARY"
}

echo "== 1. Local models: zero-shot, few-shot, random solved task, retrieved solved task (RAG) =="
echo -e "\n## Memory of the loaded models" >> "$SUMMARY"
for model in qwen-1.5b qwen-7b qwen-14b qwen-32b; do
  run --models "$model"
  memory
  run --models "$model" --prompt few-shot
  run --models "$model" --prompt random                # control: same prompt shape as RAG, example drawn at random
  run --models "$model" --prompt rag
done

if [ "$CLOUD" = 1 ]; then
  echo "== 2. Cloud models =="
  run --models claude-haiku claude-sonnet
fi

echo "== 3. Quantization (Q8 vs default Q4), skipped if the models cannot be downloaded (about 45 GB) =="
if ollama pull qwen2.5-coder:7b-instruct-q8_0; then
  run --models qwen-7b-q8
  memory
fi
if ollama pull qwen2.5-coder:32b-instruct-q8_0; then
  run --models qwen-32b-q8
  memory
  run --models qwen-32b-q8 --prompt few-shot
fi

echo "== 4. LangGraph agent with the verifier as an MCP server =="
echo -e "\n## Agent (LangGraph + MCP)\n" >> "$SUMMARY"
CLOUD_MODEL=$([ "$CLOUD" = 1 ] && echo claude-haiku || echo none)
for trigger in tests compiler; do
  echo "### trigger: $trigger, cloud: $CLOUD_MODEL" >> "$SUMMARY"
  python -m scripts.run_agent --local qwen-32b --cloud "$CLOUD_MODEL" --trigger "$trigger" --prompt few-shot \
    | tail -1 >> "$SUMMARY"
done

echo "== 5. Analyses and charts =="
{
  echo -e "\n## Success and confidence intervals\n"
  python -m scripts.stats results/*.jsonl --rejudge     # --rejudge: older files are judged by the current verifier too
  for model in qwen-7b qwen-14b qwen-32b; do
    python -m scripts.stats results/*.jsonl --rejudge --compare "$model single" "$model single-fewshot" | tail -3
    python -m scripts.stats results/*.jsonl --rejudge --compare "$model single-random" "$model single-rag" | tail -3
  done
  python -m scripts.stats results/*.jsonl --rejudge --compare "qwen-7b single" "qwen-7b-q8 single" | tail -3 || true
  python -m scripts.stats results/*.jsonl --rejudge --compare "qwen-32b single" "qwen-32b-q8 single" | tail -3 || true
  if [ "$CLOUD" = 1 ]; then
    python -m scripts.stats results/*.jsonl --rejudge --compare "qwen-32b single-fewshot" "claude-haiku single" | tail -3
    python -m scripts.stats results/*.jsonl --rejudge --compare "qwen-14b single" "claude-haiku single" | tail -3
    echo -e "\n## Cascade\n"
    python -m scripts.cascade results/*.jsonl --rejudge
  fi
  echo -e "\n## Retrieval (RAG)\n"
  python -m scripts.rag_analysis results/*.jsonl --model qwen-14b
  echo -e "\n## Judge audit: accepted answers that break a rule of their specification\n"
  python -m scripts.audit_judge results/*.jsonl
  echo -e "\n## Re-judging and format errors\n"
  python -m scripts.rescore $(find results -name '*-single*.jsonl' -newer results/.run_start)   # this run only
  echo
  python -m scripts.compare_prompts results/*.jsonl --model qwen-7b --show 03_parts_counter
} >> "$SUMMARY" 2>&1
python -m scripts.plot_results results/*.jsonl

echo "Done. Summary in $SUMMARY, charts in docs/."
