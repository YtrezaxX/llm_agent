from ollama import chat
from ollama import ChatResponse
import dotenv
import os
import uuid
import datetime
from src.utils import write_to_csv

dotenv.load_dotenv()

# Thinking models spend thousands of tokens before answering. With Ollama's default
# 4096-token window they run out of room and return an empty answer.
NUM_CTX = int(os.getenv("OLLAMA_NUM_CTX", "32768"))

def call_llm(messages, scenario_id="unknown", notes=""):
    response: ChatResponse = chat(model=os.getenv("MODEL_OLLAMA"), messages=messages, options={"num_ctx": NUM_CTX})

    input_tokens = response.prompt_eval_count or 0
    output_tokens = response.eval_count or 0
    total_tokens = input_tokens + output_tokens
    duration = response.total_duration or 0
    
    price_input = float(os.getenv("PRICE_INPUT_MTOKEN_USD"))
    price_output = float(os.getenv("PRICE_OUTPUT_MTOKEN_USD"))
    
    cost = (input_tokens / 1_000_000 * price_input) + (output_tokens / 1_000_000 * price_output)
    
    log_data = {
        "timestamp": datetime.datetime.now().isoformat(),
        "scenario_id": scenario_id,
        "call_id": str(uuid.uuid4()),
        "model": os.getenv("MODEL_OLLAMA"),
        "endpoint": "ollama",
        "prompt_tokens": input_tokens,
        "completion_tokens": output_tokens,
        "total_tokens": total_tokens,
        "cost": cost,
        "duration": duration,
        "notes": notes
    }
    
    write_to_csv(log_data)

    return (response.message.content, input_tokens, output_tokens)