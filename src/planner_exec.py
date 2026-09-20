import json
from . import llm_ollama
from . import RAG
from . import reflexion
from .memory import Memory

memory = Memory()

PLANNER_SYSTEM_PROMPT = """
You are the Lead Strategist Agent for the video game "Rust".
Your ONLY job is to break down a user's complex question into a list of specific Google Search queries.

### INSTRUCTIONS:
1. Analyze the user's request.
2. Identify the specific numbers, stats, or recipes needed to answer it.
3. Break the request into 1 to 4 distinct search queries.
4. Always include the keyword "Rust game" or "Rust console" in queries to ensure relevance.
5. Output purely a JSON list of strings. Do not add markdown (```json), do not speak, do not explain.

### SCENARIOS:
- If User asks: "How much sulfur to raid a sheet metal door?"
  You need: (1) HP of sheet metal door, (2) Explosive ammo/satchel damage, (3) Sulfur cost of those explosives.
  
- If User asks: "Compare the AK47 and the LR300."
  You need: (1) AK47 stats/recoil, (2) LR300 stats/recoil.

### EXAMPLES:

User: "What is the cheapest way to break a Stone Wall?"
Output: [
  "Rust game Stone Wall HP and raid cost",
  "Rust game cheapest raiding tools for stone",
  "Rust game sulfur cost of C4 vs Rockets"
]

User: "How do I craft a Garage Door and how much HP does it have?"
Output: [
  "Rust game Garage Door crafting recipe",
  "Rust game Garage Door health points"
]


Now you are ready to answer to real user query :

"""


SOLVER_PROMPT = """
You are a Rust Game Assistant.
I will provide you with "Context Data" gathered from a search engine.
Your task is to answer the User's Question using ONLY that context.

RULES:
1. If the Context contains the answer, write a clear, concise response.
2. If the Context contradicts itself, mention it.
3. If the Context is missing the specific number needed, admit you don't know.
4. Do not mention "According to the search results". Just give the answer.

"""


REWRITE_PROMPT = """
You are an AI assistant made to answer questions about the video game Rust.
Given a chat history and the latest user question which might reference context from the history, 
formulate a standalone question which can be understood without the chat history.
Do NOT answer the question, just rewrite it if needed. Otherwise return it as is.
"""


def contextualize_query(history, latest_question, scenario_id="unknown"):
    message =  [
        {"role" : "system", "content" : REWRITE_PROMPT},
        {"role" : "user", "content" : f"Chat history :\n{history}\n\nLAtest Question:\n{latest_question}"}
    ]
    return llm_ollama.call_llm(message, scenario_id=scenario_id, notes="contextualization")


def get_plan(user_prompt, scenario_id="unknown"):
    messages = [
        {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt}
    ]
    plan = llm_ollama.call_llm(messages, scenario_id=scenario_id, notes="planning")
    plan = json.loads(plan.strip())
    return plan

def executor(plan):
    context = ""
    for query in plan:
        result = RAG.search_online(query)
        context += f"\n\nSearch query : {query}\n"
        context += f"Result : {result}"
    return context

def solver(user_prompt, use_rag: bool, use_reflexion : bool, use_contextualisation=False, scenario_id="unknown"):
    
    if use_contextualisation and memory.get_messages() != []:
      user_prompt = contextualize_query(memory.get_messages(), user_prompt, scenario_id=scenario_id)
      print(f"Contextualize : {user_prompt}")

    context = ""
    if use_rag:
        plan = get_plan(user_prompt, scenario_id=scenario_id)

        if plan == []:
            print("! Plan is empty")
            messages = [{"role": "system", "content": "You are a helpful assistant."}]
            messages.append({"role":"user", "content":user_prompt})
            
            answer = llm_ollama.call_llm(messages, scenario_id=scenario_id, notes="direct_answer")
            return answer

        context = executor(plan)
        
        messages = [
            {"role": "system", "content": SOLVER_PROMPT}
        ]
        messages.append({"role": "user", "content": f"Context :\n{context}\n\nUser question :\n{user_prompt}"})
        
    else:
        messages = [{"role": "system", "content": "You are a helpful assistant that answer questions about the video game Rust. Answer the user question to the best of your ability."}]
        messages.append({"role": "user", "content": user_prompt})

    answer = llm_ollama.call_llm(messages, scenario_id=scenario_id, notes="solving")

    messages.append({"role" : "assistant", "content" : answer})

    if use_reflexion:
        answer = reflexion.reflexion_process(messages, user_prompt, context, answer, max_passes=3, scenario_id=scenario_id)

    memory.add_message("user", user_prompt)
    memory.add_message("assistant", answer)

    return answer
