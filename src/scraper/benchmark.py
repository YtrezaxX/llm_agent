import json
import os
import time
import sys

# Add parent directory to path to import modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scraper.planner_executor import plan_and_exec, memory

def run_benchmark():
    dataset_path = os.path.join("data", "dataset.json")
    if not os.path.exists(dataset_path):
        print(f"Dataset not found at {dataset_path}")
        return

    with open(dataset_path, "r") as f:
        dataset = json.load(f)

    print(f"Starting scraper benchmark with {len(dataset)} questions...")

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
            
            memory.clear()
            
            start_time = time.time()
            try:
                scenario_id = f"scraper_{base_id}_{config_name}"
                answer = plan_and_exec(question, use_rag=rag, use_reflexion=reflexion, use_contextualisation=False, scenario_id=scenario_id)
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
                "rating": None
            })

    output_path = os.path.join("data", "scraper_benchmark_results.json")
    with open(output_path, "w") as f:
        json.dump(results, f, indent=4)
    
    print(f"\nBenchmark complete. Results saved to {output_path}")

if __name__ == "__main__":
    run_benchmark()
