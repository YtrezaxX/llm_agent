import json
import os
import time
import sys
from src.planner_exec import solver, memory

# Import scraper system
try:
    from src.scraper.planner_executor import plan_and_exec as scraper_solver, memory as scraper_memory
    SCRAPER_AVAILABLE = True
except ImportError:
    SCRAPER_AVAILABLE = False
    print("Warning: Scraper system not available. Install required dependencies.")

def run_benchmark(use_scraper=False):
    """
    Run benchmark with either main or scraper system
    
    :param use_scraper: If True, use ChromaDB scraper system. If False, use Serper main system.
    """
    dataset_path = os.path.join("data", "dataset.json")
    if not os.path.exists(dataset_path):
        print(f"Dataset not found at {dataset_path}")
        return

    with open(dataset_path, "r") as f:
        dataset = json.load(f)

    system_name = "Scraper (ChromaDB)" if use_scraper else "Main (Serper)"
    print(f"Starting benchmark with {system_name} system - {len(dataset)} questions...")

    if use_scraper and not SCRAPER_AVAILABLE:
        print("ERROR: Scraper system requested but not available!")
        return

    results = []

    configurations = [
        {"use_rag": True, "use_reflexion": True},
        {"use_rag": True, "use_reflexion": False},
        {"use_rag": False, "use_reflexion": True},
        {"use_rag": False, "use_reflexion": False}
    ]

    for item in dataset:
        question = item["question"]
        base_id = item.get('id')
        print(f"\nProcessing Question ID {base_id}: {question}")
        
        for config in configurations:
            rag = config["use_rag"]
            reflexion = config["use_reflexion"]
            config_name = f"RAG={rag}_Reflexion={reflexion}"
            print(f"  Running config: {config_name}")
            
            # Clear appropriate memory
            if use_scraper:
                scraper_memory.clear()
            else:
                memory.clear()
            
            start_time = time.time()
            try:
                scenario_id = f"{base_id}_{config_name}"
                if use_scraper:
                    scenario_id = f"scraper_{scenario_id}"
                
                if use_scraper:
                    answer = scraper_solver(question, use_rag=rag, use_reflexion=reflexion, use_contextualisation=False, scenario_id=scenario_id)
                else:
                    answer = solver(question, use_rag=rag, use_reflexion=reflexion, use_contextualisation=False, scenario_id=scenario_id)
            except Exception as e:
                print(f"    Error: {e}")
                answer = f"Error: {e}"
            
            end_time = time.time()
            duration = end_time - start_time
            
            print(f"    Answer: {answer[:100]}...")
            print(f"    Time taken: {duration:.2f}s")
            
            results.append({
                "id": base_id,
                "config": config_name,
                "use_rag": rag,
                "use_reflexion": reflexion,
                "question": question,
                "answer": answer,
                "duration": duration,
                "rating": None,
                "system": system_name
            })

    suffix = "_scraper" if use_scraper else ""
    output_path = os.path.join("data", f"benchmark_results{suffix}.json")
    with open(output_path, "w") as f:
        json.dump(results, f, indent=4)
    
    print(f"\nBenchmark complete. Results saved to {output_path}")

if __name__ == "__main__":
    # Check command line arguments
    use_scraper = "--scraper" in sys.argv or "-s" in sys.argv
    
    if use_scraper:
        print("Running benchmark with SCRAPER system (ChromaDB)")
    else:
        print("Running benchmark with MAIN system (Serper)")
        print("Use --scraper or -s flag to run with scraper system")
    
    run_benchmark(use_scraper=use_scraper)
