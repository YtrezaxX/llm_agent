import os
import csv
import dotenv

dotenv.load_dotenv()

def write_to_csv(data_dict):
    file_path = os.getenv("CSV_COST_FILE")
    file_exists = os.path.isfile(file_path)
    
    fieldnames = [
        "timestamp", "scenario_id", "call_id", "model", "endpoint", 
        "prompt_tokens", "completion_tokens", "total_tokens", "cost", "duration", "notes"
    ]
    
    with open(file_path, "a", newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(data_dict)
