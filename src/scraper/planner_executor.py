from . import llm
from . import RAG
from . import reflexion
from .memory import Memory

memory = Memory()

PLANNER_PROMPT = """
You are an AI assistant for the video game Rust.
Your goal is to answer user questions. You have access to a Rust wiki database.

Response Format:

1. If you know the answer or it's simple, output:
ANSWER: <your answer>

2. If you need to search the wiki, output one or more lines like:
TOOL_CALL: search_wiki("query")

IMPORTANT: Keep search queries SHORT and SPECIFIC. Use only key item/topic names.
- Good: "rocket crafting"
- Bad: "rocket crafting in rust game"
- Good: "AK47 stats"
- Bad: "what are the stats of AK47 in rust"
- Good: "stone wall raiding"
- Bad: "how to raid a stone wall"

---
EXAMPLES:

User: What is the max health of a player?
Assistant:
ANSWER: The default max health of a player in Rust is 100.

User: How do I craft C4?
Assistant:
TOOL_CALL: search_wiki("C4 crafting")

User: How to craft a rocket?
Assistant:
TOOL_CALL: search_wiki("rocket crafting")

User: Best way to raid stone wall?
Assistant:
TOOL_CALL: search_wiki("stone wall raiding")

User: How many rockets for sheet metal door?
Assistant:
TOOL_CALL: search_wiki("sheet metal door raiding")

User: What monuments have scientists?
Assistant:
TOOL_CALL: search_wiki("monuments scientists")

User: Who made the game?
Assistant:
ANSWER: Rust was created by Facepunch Studios.
---
"""

REWRITE_PROMPT = """
You are an AI assistant made to answer questions about the video game Rust.
Given a chat history and the latest user question which might reference context from the history, 
formulate a standalone question which can be understood without the chat history.
Do NOT answer the question, just rewrite it if needed. Otherwise return it as is.
"""

def contextualize_query(history, latest_question, scenario_id="unknown"):
    messages = [
        {"role": "system", "content": REWRITE_PROMPT},
        {"role": "user", "content": f"Chat history:\n{history}\n\nLatest Question:\n{latest_question}"}
    ]
    return llm.call_llm(messages, scenario_id=scenario_id, notes="contextualization")[0]

def plan_and_exec(user_prompt, use_rag=True, use_reflexion=True, use_contextualisation=False, scenario_id="unknown"):
    """
    Docstring for plan_and_exec
    
    :param user_prompt: User question
    :param use_rag: Whether to use RAG (vector search)
    :param use_reflexion: Whether to use reflexion for self-correction
    :param use_contextualisation: Whether to contextualize query with chat history
    :param scenario_id: Identifier for tracking related calls

    Returns:
    The final answer after planner_executor
    """
    
    if use_contextualisation and memory.get_messages() != []:
        user_prompt = contextualize_query(memory.get_messages(), user_prompt, scenario_id=scenario_id)
        print(f"Contextualized: {user_prompt}")
    
    context = ""
    
    if use_rag:
        messages = [
            {"role": "system", "content": PLANNER_PROMPT},
            {"role": "user", "content": user_prompt},
        ]

        res = llm.call_llm(messages, scenario_id=scenario_id, notes="planning")
        answer = res[0]

        print(answer)

        if answer[:6] == "ANSWER":
            final_answer = answer[8:]
            memory.add_message("user", user_prompt)
            memory.add_message("assistant", final_answer)
            return final_answer
        
        if "TOOL_CALL" in answer:
            tool_calls = answer.split("\n")
            
            # Collect all search results
            search_results = []
            
            for call in tool_calls:
                if "search_wiki" in call:
                    # Extract query from search_wiki("query")
                    query = call.split('search_wiki("')[-1].split('")')[0]
                    print(f"\n🔍 Searching wiki for: {query}")
                    
                    # Detect section type from query keywords
                    filter_section = None
                    query_lower = query.lower()
                    
                    # Section keyword mapping (order matters - check MOST SPECIFIC first)
                    # Check crafting/recycling BEFORE raiding since "c4" could be in either
                    if any(word in query_lower for word in ['craft', 'crafting', 'recipe', 'make', 'ingredients']):
                        filter_section = 'crafting'
                    elif any(word in query_lower for word in ['recycle', 'recycling', 'scrap']):
                        filter_section = 'recycling'
                    elif any(word in query_lower for word in ['raid', 'raiding', 'destroy', 'break']):
                        filter_section = 'raiding'
                    elif any(word in query_lower for word in ['loot', 'looted', 'drop', 'found in']):
                        filter_section = 'looted_from'
                    elif any(word in query_lower for word in ['repair', 'fix', 'restore']):
                        filter_section = 'repair'
                    elif any(word in query_lower for word in ['buy', 'purchase', 'vendor', 'shop']):
                        filter_section = 'where_to_buy'
                    elif any(word in query_lower for word in ['upkeep', 'decay', 'maintenance']):
                        filter_section = 'upkeep_decay'
                    elif any(word in query_lower for word in ['storage', 'capacity', 'slots']):
                        filter_section = 'storage'
                    elif any(word in query_lower for word in ['electricity', 'power', 'electric']):
                        filter_section = 'electricity'
                    elif any(word in query_lower for word in ['scientist', 'scientists', 'npc']):
                        filter_section = 'scientists'
                    elif any(word in query_lower for word in ['spawn', 'spawns', 'location']):
                        filter_section = 'spawns'
                    elif any(word in query_lower for word in ['puzzle', 'puzzles', 'keycard']):
                        filter_section = 'puzzles'
                    elif any(word in query_lower for word in ['stats', 'damage', 'health', 'hp', 'armor']):
                        filter_section = 'stats'
                    elif any(word in query_lower for word in ['skin', 'skins', 'cosmetic']):
                        filter_section = 'skins'
                    elif any(word in query_lower for word in ['attach', 'attachment', 'attaching', 'compatible']):
                        filter_section = 'attaching'
                    
                    if filter_section:
                        print(f"   (Filtering for '{filter_section}' section)")
                    
                    # Search vector database with optional filter
                    # Use more results when filtering to improve recall
                    n_results = 5 if filter_section else 3
                    results = RAG.search_vector_db(query, n_results=n_results, filter_section=filter_section)
                    search_results.append(results)
            
            # Combine all search results
            context = "\n\n".join(search_results)
            
            # Feed results back to LLM for final answer
            final_messages = [
                {"role": "system", "content": """You are an AI assistant for the video game Rust. Use the wiki information provided to answer the user's question.

CRITICAL - Wiki Data Structure:
The wiki shows MULTIPLE sections for each item. You MUST distinguish between them:

1. [Crafting Recipe] - DIRECT ingredients needed at the workbench
   Format: "Ingredient1×qty | Ingredient2×qty | ... | OutputItem×qty"
   The LAST item after the final | is the OUTPUT
   ALL items BEFORE the last | are REQUIRED INGREDIENTS
   
2. [Raw Material Cost] - Total raw materials needed (includes ingredients to make ingredients)
   This is NOT the crafting recipe - ignore this section when listing crafting requirements

Example from wiki:
[Crafting Recipe]
Metal Pipe×2 | Gun Powder×150 | Explosives×10 | Rocket×1

This means you need:
- Metal Pipe×2
- Gun Powder×150  
- Explosives×10
To craft 1 Rocket

DO NOT confuse [Raw Material Cost] with [Crafting Recipe]. Only list items from [Crafting Recipe] section.

When answering, list:
1. Direct ingredients from [Crafting Recipe] only
2. Workbench level required
3. Crafting time

Include ALL relevant variants (regular Rockets, High Velocity Rockets, Incendiary Rockets)."""},
                {"role": "user", "content": f"Question: {user_prompt}\n\nWiki Information:\n{context}\n\nProvide a comprehensive and accurate answer based on this information."}
            ]
            
            answer = llm.call_llm(final_messages, scenario_id=scenario_id, notes="solving")[0]
            final_messages.append({"role": "assistant", "content": answer})
            
            if use_reflexion:
                answer = reflexion.reflexion_process(final_messages, user_prompt, context, answer, max_passes=3, scenario_id=scenario_id)
            
            memory.add_message("user", user_prompt)
            memory.add_message("assistant", answer)
            return answer
    else:
        # No RAG - direct answer
        messages = [
            {"role": "system", "content": "You are a helpful assistant that answers questions about the video game Rust. Answer the user question to the best of your ability."},
            {"role": "user", "content": user_prompt}
        ]
        
        answer = llm.call_llm(messages, scenario_id=scenario_id, notes="direct_answer")[0]
        messages.append({"role": "assistant", "content": answer})
        
        if use_reflexion:
            # For reflexion without RAG, we still need context (empty in this case)
            answer = reflexion.reflexion_process(messages, user_prompt, "", answer, max_passes=3, scenario_id=scenario_id)
        
        memory.add_message("user", user_prompt)
        memory.add_message("assistant", answer)
        return answer


if __name__ == "__main__":
    print("Query 1: Crafting a rocket")
    print(plan_and_exec("How do I craft a rocket? What materials do I need?"))
    print("\n" + "="*80 + "\n")
    
    print("Query 2: Recycling items")
    print(plan_and_exec("What do I get from recycling a metal chest plate?"))
    print("\n" + "="*80 + "\n")
    
    print("Query 3: Where to find items")
    print(plan_and_exec("What does it cost to research a rocket?"))