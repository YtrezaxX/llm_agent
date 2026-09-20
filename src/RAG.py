import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

url = "https://google.serper.dev/search"

headers = {
  'X-API-KEY': os.getenv("SERPER_API_KEY"),
  'Content-Type': 'application/json'
}


def search_online(query, max_sources=6):
    """
    Docstring for search_online
    
    :param query: Query to search the web

    Search online the query to then feed the llm

    Returns:
    cleaned string of text to feed to llm with
    """
    payload = json.dumps({
        "q": query
    })


    response = requests.request("POST", url, headers=headers, data=payload)
    response = response.json()

    answer = ""

    if "answerBox" in response:
        answer += f"Source : {response['answerBox'].get('title', '')}"
        answer += "\n"
        answer += f"Snippet : {response['answerBox'].get('snippet', '')}"

    
    for source in response.get("organic", [])[:max_sources]:
        answer += "\n\n"
        answer += f"Source : {source.get('title', '')}"
        answer += "\n"
        answer += f"Snippet : {source.get('snippet', '')}"

    return answer
