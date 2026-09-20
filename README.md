# LLM Agent SCIA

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

5. **Run**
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
   This will read questions from `data/dataset.json` and save benchmark results to `data/benchmark_results.json`
   - **View Results:**
   After running `benchmark.py`, run `analysis.ipynb` to visualize results.

6. **Video**

   You can find the video at:
   ``` 
   https://drive.google.com/file/d/1Bi43pvIm3o1eYIG7l06Ugnth_dcDxyLm/view?usp=sharing
   ``` 