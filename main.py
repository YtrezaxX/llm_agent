from src.planner_exec import solver

try:
    from src.scraper.planner_executor import plan_and_exec as scraper_solver
    SCRAPER_AVAILABLE = True
except Exception as e:
    SCRAPER_AVAILABLE = False
    scraper_solver = None
    print(f"Note: Scraper system not available ({str(e)[:60]}...)")
    print("Main system (Serper) will be used.\n")

if __name__ == "__main__":
    # Configuration
    use_scraper = False  # Set to True to use ChromaDB vector search, False for Serper live search
    
    system_name = "Scraper (ChromaDB)" if use_scraper else "Main (Serper)"
    print(f"=== Rust AI Assistant - {system_name} ===")
    print("Enter your question (or '/quit' to exit).")
    
    if SCRAPER_AVAILABLE:
        print("Commands: '/toggle' to switch systems, '/quit' to exit")
    else:
        print("Commands: '/quit' to exit (scraper system not available)")
    
    print("Reflexion Enabled. RAG Enabled. Memory Enabled.\n")
    
    while True:
        query = input(">>> ").strip()
        
        if query.lower() == "/quit":
            break
        
        if query.lower() == "/toggle":
            if not SCRAPER_AVAILABLE:
                print("Scraper system is not available. Please configure MODEL_TOKENIZER in .env\n")
                continue
            use_scraper = not use_scraper
            system_name = "Scraper (ChromaDB)" if use_scraper else "Main (Serper)"
            print(f"Switched to: {system_name}\n")
            continue
        
        print("Generating...(might take some time without gpu it's normal)")
        
        if use_scraper and SCRAPER_AVAILABLE:
            print(scraper_solver(query, use_rag=True, use_reflexion=True, use_contextualisation=True, scenario_id="interactive_scraper"))
        else:
            print(solver(query, use_rag=True, use_reflexion=True, use_contextualisation=True, scenario_id="interactive"))
