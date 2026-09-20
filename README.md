# LLM Agent - Rust Game Assistant

A local LLM agent that answers questions about the game Rust. It plans, searches, answers,
critiques its own answer, and retries when the critic is not satisfied. Everything runs
offline on Ollama except the web search.

## Result

Benchmarked on 20 questions (5 each: Easy, Medium, Hard, Very Hard), each answer rated out
of 10, with the two main components switched on and off:

| Configuration | Avg rating | Avg time |
|---|---|---|
| No RAG, no reflexion | 1.15 / 10 | 2.9 s |
| Reflexion only | 1.85 / 10 | 7.3 s |
| RAG only | 7.80 / 10 | 3.7 s |
| **RAG + reflexion** | **8.25 / 10** | 5.3 s |

The interesting part is the ranking. Retrieval is what makes the agent work at all: without
it the model simply does not know the game and reflexion cannot rescue it (1.15 to 1.85).
With retrieval in place, reflexion adds a further half point (7.80 to 8.25) for about 1.6 s
per question. Raw results in `data/benchmark_results.json`, per-call token usage and cost in
`costs.csv`.

## How it works

```
question -> planner -> solver (with RAG context) -> critic -> [good enough?] -> answer
                          ^                                        |
                          +---------------- reflexion -------------+
```

- **Planner** breaks the question into steps.
- **Solver** answers using retrieved context.
- **Critic** scores the answer; a low score sends it back with the critique attached.
- **Memory** keeps the conversation across turns.

Two retrieval backends, switchable at runtime with `/toggle`:

- **Main (Serper)** - live web search through the Serper API.
- **Scraper (ChromaDB)** - a local vector store built from rusthelp.com, scraped with
  Playwright (`src/scraper/`). No network calls at query time.

## Layout

```
main.py            interactive CLI
interface.py       Streamlit GUI
benchmark.py       runs the 4 configurations over the question set
src/planner_exec.py, reflexion.py, RAG.py, memory.py, llm_ollama.py
src/scraper/       scraper + ChromaDB pipeline and its own agent variant
data/              question set, benchmark results, scraped corpus
analysis.ipynb     cost and latency analysis
```

## Installation

1. **Create a virtual environment:**
   ```bash
   python -m venv venv
   ```

2. **Activate the virtual environment:**
   - **Linux/macOS:**
     ```bash
     source venv/bin/activate
     ```
   - **Windows:**
     ```bash
     venv\Scripts\activate
     ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install Ollama and model:**
   Install Ollama from ```https://ollama.com/```

   Install Qwen 2.5 14B (or another model but you'll need to change the .env):
   ```bash
   ollama pull qwen2.5:14b
   ```

   Start Ollama server in another terminal
   ```
   ollama serve
   ```

5. **Configure:** create a `.env` with `MODEL_OLLAMA`, `SERPER_API_KEY` and the pricing
   variables used for cost tracking.

6. **Run**
   - **Run interactive mode:**
      ```
      python main.py
      ```
   - **Run gui interactive mode:**
      ```
      streamlit run interface.py
      ```
   - **Run benchmark:**
   ```
   python benchmark.py
   ```

Docker: `docker-compose up -d` starts the ChromaDB instance used by the scraper backend.
