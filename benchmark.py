import argparse
import json
import os
import re
import time
import sys

import dotenv

dotenv.load_dotenv()

# The scraper agent prints emojis, which crash on a Windows cp1252 console.
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8", errors="replace")

from src.planner_exec import solver, memory

# Import scraper system
try:
    from src.scraper.planner_executor import plan_and_exec as scraper_solver, memory as scraper_memory
    SCRAPER_AVAILABLE = True
except ImportError:
    SCRAPER_AVAILABLE = False
    print("Warning: Scraper system not available. Install required dependencies.")

def run_benchmark(use_scraper=False, runs=3, only_ids=None, output_path=None):
    """
    Run benchmark with either main or scraper system
    
    :param use_scraper: If True, use ChromaDB scraper system. If False, use Serper main system.
    :param runs: How many times each configuration answers the whole question set.
    :param only_ids: Optional list of question ids, to run a subset.
    :param output_path: Where to save. Answers already saved there are kept, not run again.
    """
    model = os.getenv("MODEL_OLLAMA")
    dataset_path = os.path.join("data", "dataset.json")
    if not os.path.exists(dataset_path):
        print(f"Dataset not found at {dataset_path}")
        return

    with open(dataset_path, "r", encoding="utf-8") as f:
        dataset = json.load(f)
    if only_ids:
        dataset = [item for item in dataset if item["id"] in only_ids]

    system_name = "Scraper (ChromaDB)" if use_scraper else "Main (Serper)"
    print(f"Starting benchmark with {system_name} system, {model} - {len(dataset)} questions x {runs} runs...")

    if use_scraper and not SCRAPER_AVAILABLE:
        print("ERROR: Scraper system requested but not available!")
        return

    if output_path is None:
        suffix = "_scraper" if use_scraper else ""
        model_slug = re.sub(r"[^A-Za-z0-9.]+", "-", model)
        output_path = os.path.join("data", f"benchmark_results{suffix}_{model_slug}.json")

    results = []
    if os.path.exists(output_path):
        with open(output_path, "r", encoding="utf-8") as f:
            results = json.load(f)
    done = {(r["run"], r["id"], r["config"]) for r in results}

    configurations = [
        {"use_rag": True, "use_reflexion": True},
        {"use_rag": True, "use_reflexion": False},
        {"use_rag": False, "use_reflexion": True},
        {"use_rag": False, "use_reflexion": False}
    ]

    for run in range(1, runs + 1):
        for item in dataset:
            question = item["question"]
            base_id = item["id"]
            print(f"\n[run {run}/{runs}] Question ID {base_id}: {question}")

            for config in configurations:
                rag = config["use_rag"]
                reflexion = config["use_reflexion"]
                config_name = f"RAG={rag}_Reflexion={reflexion}"
                if (run, base_id, config_name) in done:
                    continue
                print(f"  Running config: {config_name}")

                # Clear appropriate memory
                if use_scraper:
                    scraper_memory.clear()
                else:
                    memory.clear()

                scenario_id = f"{base_id}_{config_name}_run{run}"
                if use_scraper:
                    scenario_id = f"scraper_{scenario_id}"
                run_solver = scraper_solver if use_scraper else solver

                error = None
                start_time = time.time()
                try:
                    answer = run_solver(question, use_rag=rag, use_reflexion=reflexion, use_contextualisation=False, scenario_id=scenario_id)
                    if not answer:
                        error = "the agent returned no answer"
                except Exception as e:
                    answer = None
                    error = f"{type(e).__name__}: {e}"
                duration = time.time() - start_time

                if error:
                    print(f"    Error: {error}")
                else:
                    print(f"    Answer: {answer[:100]}...")
                print(f"    Time taken: {duration:.2f}s")

                results.append({
                    "run": run,
                    "id": base_id,
                    "config": config_name,
                    "use_rag": rag,
                    "use_reflexion": reflexion,
                    "question": question,
                    "answer": answer,
                    "error": error,
                    "duration": duration,
                    "verdict": None,
                    "model": model,
                    "system": system_name
                })
                # Saved after every answer, so an interrupted run can resume.
                with open(output_path, "w", encoding="utf-8") as f:
                    json.dump(results, f, indent=4, ensure_ascii=False)

    print(f"\nBenchmark complete. Results saved to {output_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-s", "--scraper", action="store_true", help="use the ChromaDB backend instead of Serper")
    parser.add_argument("--runs", type=int, default=3, help="runs per configuration (default 3)")
    parser.add_argument("--ids", type=int, nargs="+", help="only these question ids")
    parser.add_argument("--output", help="results file")
    args = parser.parse_args()

    run_benchmark(use_scraper=args.scraper, runs=args.runs, only_ids=args.ids, output_path=args.output)
