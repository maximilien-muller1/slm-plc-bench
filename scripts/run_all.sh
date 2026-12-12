#!/usr/bin/env bash
# Relance tout le benchmark sur les 15 tâches, puis les analyses, les graphiques et un résumé.
# Durée : environ 1 h 30 (le 32B en Q8 est le plus lent). Coût Claude : environ 0,50 $.
#
# Lancement, depuis la racine du projet, dans un terminal où la clé API est déjà chargée :
#   read -s "ANTHROPIC_API_KEY?Clé API : " && export ANTHROPIC_API_KEY
#   caffeinate -i bash scripts/run_all.sh          (caffeinate empêche le Mac de se mettre en veille)
#
# À la fin, le script committe et pousse docs/*.png et results/SUMMARY.md (rien d'autre).

set -e                                                 # on s'arrête à la première erreur...
cd "$(dirname "$0")/.."                                # racine du projet, d'où que l'on lance
source .venv/bin/activate

CLOUD=1                                                # sans clé API : on fait toute la partie locale, sans Claude
if [ -z "$ANTHROPIC_API_KEY" ]; then
  echo "No ANTHROPIC_API_KEY: running the local models only (no Claude, no cascade, no agent)."
  CLOUD=0
fi

pip install -q -r requirements-agent.txt               # LangGraph, MCP, matplotlib
SUMMARY=results/SUMMARY.md
touch results/.run_start                               # repère : les fichiers plus récents viennent de ce run
echo "# Run of $(date '+%Y-%m-%d %H:%M'), $(ls -d tasks/*/ | wc -l | tr -d ' ') tasks" > "$SUMMARY"

run() { python -m scripts.run_experiment --repeats 3 "$@"; }

memory() {                                             # mémoire occupée par le modèle chargé (colonne SIZE)
  echo -e "\n\`\`\`\n$(ollama ps)\n\`\`\`" >> "$SUMMARY"
}

echo "== 1. Local models, zero-shot and few-shot =="
echo -e "\n## Memory of the loaded models" >> "$SUMMARY"
for model in qwen-1.5b qwen-7b qwen-14b qwen-32b; do
  run --models "$model"
  memory
  run --models "$model" --prompt few-shot
done

if [ "$CLOUD" = 1 ]; then
  echo "== 2. Cloud models =="
  run --models claude-haiku claude-sonnet
fi

echo "== 3. Quantization (Q8 vs default Q4), optional: needs about 45 GB of free disk =="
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
CLOUD_MODEL=$([ "$CLOUD" = 1 ] && echo claude-haiku || echo none)   # sans clé : l'agent tourne en local seul
for trigger in tests compiler; do
  echo "### trigger: $trigger, cloud: $CLOUD_MODEL" >> "$SUMMARY"
  python -m scripts.run_agent --local qwen-32b --cloud "$CLOUD_MODEL" --trigger "$trigger" --prompt few-shot \
    | tail -1 >> "$SUMMARY"
done

echo "== 5. Analyses and charts =="
{
  echo -e "\n## Success and confidence intervals\n"
  python -m scripts.stats results/*.jsonl
  for model in qwen-7b qwen-14b qwen-32b; do
    python -m scripts.stats results/*.jsonl --compare "$model single" "$model single-fewshot" | tail -2
  done
  python -m scripts.stats results/*.jsonl --compare "qwen-7b single" "qwen-7b-q8 single" | tail -2 || true
  python -m scripts.stats results/*.jsonl --compare "qwen-32b single" "qwen-32b-q8 single" | tail -2 || true
  if [ "$CLOUD" = 1 ]; then
    python -m scripts.stats results/*.jsonl --compare "qwen-32b single-fewshot" "claude-haiku single" | tail -2
    python -m scripts.stats results/*.jsonl --compare "qwen-14b single" "claude-haiku single" | tail -2
    echo -e "\n## Cascade\n"
    python -m scripts.cascade results/*.jsonl
  fi
  echo -e "\n## Format errors (lenient re-scoring)\n"
  python -m scripts.rescore $(find results -name '*-single*.jsonl' -newer results/.run_start)   # ce run seulement
  echo
  python -m scripts.compare_prompts results/*.jsonl --model qwen-7b --show 03_parts_counter
} >> "$SUMMARY" 2>&1
python -m scripts.plot_results results/*.jsonl

echo "== 6. Publish the charts and the summary =="
git add docs/*.png "$SUMMARY"
git commit -m "Benchmark run on 15 tasks: charts and summary"
git push
echo "Done. Summary in $SUMMARY"
