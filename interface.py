import streamlit as st
from datetime import datetime
from src.planner_exec import solver

# Try to import scraper system (optional)
try:
    from src.scraper.planner_executor import plan_and_exec as scraper_solver
    SCRAPER_AVAILABLE = True
except Exception as e:
    SCRAPER_AVAILABLE = False
    scraper_solver = None

st.set_page_config(
    page_title="Rust Game Q&A Agent",
    page_icon="🎮",
    layout="wide"
)


if "messages" not in st.session_state:
    st.session_state.messages = []
if "scenario_id" not in st.session_state:
    st.session_state.scenario_id = "interactive"
if "use_scraper" not in st.session_state:
    st.session_state.use_scraper = False

st.title("🎮 Rust Game Q&A Agent")
st.markdown("Ask questions about the video game Rust and get AI-powered answers!")


with st.sidebar:
    st.header("🔄 Data Source")
    
    if SCRAPER_AVAILABLE:
        system_options = {
            "Main (Serper - Live Search)": False,
            "Scraper (ChromaDB - Local Vector DB)": True
        }
        selected_system = st.radio(
            "Choose system:",
            options=list(system_options.keys()),
            index=0 if not st.session_state.use_scraper else 1,
            help="Main uses live Google searches, Scraper uses local ChromaDB"
        )
        st.session_state.use_scraper = system_options[selected_system]
        
        if st.session_state.use_scraper:
            st.info("🗄️ Using ChromaDB vector database")
        else:
            st.info("🌐 Using live web search (Serper)")
    else:
        st.warning("⚠️ Scraper system not available. Using Main system only.")
        st.caption("Install scraper dependencies to enable ChromaDB mode.")
        st.session_state.use_scraper = False
    
    st.divider()
    
    st.header("⚙️ Agent Settings")
    
    use_rag = st.checkbox("Enable RAG", value=True, help="Retrieval-Augmented Generation for enhanced context")
    use_reflexion = st.checkbox("Enable Reflexion", value=True, help="Self-reflection for improved responses")
    use_contextualisation = st.checkbox("Enable Memory", value=True, help="Use previous chat history as context")
    
    st.divider()
    
    st.header("📊 Session Info")
    st.text(f"Scenario ID: {st.session_state.scenario_id}")
    st.text(f"Messages: {len(st.session_state.messages)}")
    
    if st.button("🗑️ Clear Chat History"):
        st.session_state.messages = []
        st.session_state.scenario_id = "interactive"
        st.rerun()




chat_container = st.container()

with chat_container:
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if "timestamp" in message:
                st.caption(f"_{message['timestamp']}_")


if prompt := st.chat_input("Ask a question about Rust..."):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    st.session_state.messages.append({
        "role": "user",
        "content": prompt,
        "timestamp": timestamp
    })
    
    with st.chat_message("user"):
        st.markdown(prompt)
        st.caption(f"_{timestamp}_")
    
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            print(f"System: {'Scraper' if st.session_state.use_scraper else 'Main'}, RAG={use_rag}, Reflexion={use_reflexion}, Context={use_contextualisation}")
            
            if st.session_state.use_scraper and SCRAPER_AVAILABLE:
                response = scraper_solver(
                    user_prompt=prompt,
                    use_rag=use_rag,
                    use_reflexion=use_reflexion,
                    use_contextualisation=use_contextualisation,
                    scenario_id=f"{st.session_state.scenario_id}_scraper"
                )
            else:
                response = solver(
                    user_prompt=prompt,
                    use_rag=use_rag,
                    use_reflexion=use_reflexion,
                    use_contextualisation=use_contextualisation,
                    scenario_id=st.session_state.scenario_id
                )
        
        st.markdown(response)
        response_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        st.caption(f"_{response_timestamp}_")
        
        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
            "timestamp": response_timestamp
        })

st.divider()
col1, col2, col3 = st.columns([2, 1, 1])

with col1:
    st.caption("💡 Tip: Toggle the settings in the sidebar to customize the agent's behavior")
with col2:
    current_system = "Scraper (ChromaDB)" if st.session_state.use_scraper else "Main (Serper)"
    st.caption(f"📡 Active: {current_system}")