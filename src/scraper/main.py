from planner_executor import plan_and_exec

if __name__ == "__main__":
    print("Enter your question (or '/quit' to exit). Reflexion Enabled. RAG Enabled. Memory Enabled.")
    while True:
        query = input(">>> ")
        if query.lower() == "/quit":
            break
        print("Generating...(might take some time)")
        print(plan_and_exec(query, use_rag=True, use_reflexion=True, use_contextualisation=True, scenario_id="interactive"))
