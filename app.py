import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os
import time

from agents.data_agent import DataAgent
from agents.analysis_agent import AnalysisAgent
from agents.report_agent import ReportAgent
from data_manager import DataManager
from vector_store import VectorStore
from utils import GeminiClient
from utils import OllamaClient

def initialize_system():
    """Initialize the multi-agent system"""
    try:
        # Generate sample data if it doesn't exist
        if not os.path.exists('data/consumption_logs.csv'):
            with st.spinner("Generating sample data..."):
                generate_sample_data()
        
        # Initialize components
        with st.spinner("Initializing system components..."):
            st.session_state.data_manager = DataManager()
            st.session_state.vector_store = VectorStore()
            
            # Initialize agents
            st.session_state.data_agent = DataAgent(st.session_state.data_manager)
            st.session_state.analysis_agent = AnalysisAgent(st.session_state.data_manager)

            # LLM client (prefer local Ollama; fallback to Gemini if configured)
            try:
                st.session_state.llm = OllamaClient()
            except Exception:
                st.session_state.llm = None
            if not getattr(st.session_state, 'llm', None) or not st.session_state.llm.available():
                api_key = os.getenv("GEMINI_API_KEY") or (st.secrets.get("GEMINI_API_KEY", "") if hasattr(st, "secrets") else None)
                st.session_state.llm = GeminiClient(api_key=api_key)
            st.session_state.report_agent = ReportAgent(llm=st.session_state.llm)
            
            # Load data
            st.session_state.data_agent.load_data()
            st.session_state.vector_store.load_documents()
            
        st.session_state.initialized = True
        st.success("System initialized successfully!")
        
    except Exception as e:
        st.error(f"Failed to initialize system: {str(e)}")
        return False
    
    return True
# ...existing code...

def process_query(query):
    """Process user query through the multi-agent system"""
    try:
        with st.spinner("Retrieving relevant data..."):
            data_context = st.session_state.data_agent.process_query(query)
        text_context = st.session_state.vector_store.search(query, k=3)

        # Build a concise prompt combining user query + structured context
        prompt = f"""
User question:
{query}

Structured data summary (first rows / key stats):
{data_context.get('summary', '') if isinstance(data_context, dict) else str(data_context)}

Relevant documents / notes:
{text_context}

Instruction: Analyze the dataset context and provide:
- Short answer (1-3 sentences)
- Suggested plots (x,y and aggregation)
- Optional pandas code snippet to reproduce results

Respond in JSON with fields: answer, plots, pandas_snippet
"""
        with st.spinner("Querying Gemini LLM..."):
            llm_response = st.session_state.llm.generate(prompt)

        # Optionally parse JSON output from llm_response and run the suggested pandas code / plots
        # For simple flow, display LLM answer and run local analysis for charts
        return llm_response

    except Exception as e:
        st.error(f"Error processing query: {str(e)}")
        return None
# ...existing code...
from sample_data_generator import generate_sample_data
from session_manager import StreamlitSessionManager
from advanced_analytics import TemperatureAnalyzer, AnomalyDetector
from live_data_manager import LiveDataInterface
from sql_query_builder import SQLQueryBuilder
from presentation_generator import PresentationInterface

# Initialize session state
if 'initialized' not in st.session_state:
    st.session_state.initialized = False
    st.session_state.chat_history = []

# Initialize session manager
if 'session_manager' not in st.session_state:
    st.session_state.session_manager = StreamlitSessionManager()

def initialize_system():
    """Initialize the multi-agent system"""
    try:
        # Generate sample data if it doesn't exist
        if not os.path.exists('data/consumption_logs.csv'):
            with st.spinner("Generating sample data..."):
                generate_sample_data()
        
        # Initialize components
        with st.spinner("Initializing system components..."):
            st.session_state.data_manager = DataManager()
            st.session_state.vector_store = VectorStore()
            
            # Initialize agents
            st.session_state.data_agent = DataAgent(st.session_state.data_manager)
            st.session_state.analysis_agent = AnalysisAgent(st.session_state.data_manager)
            st.session_state.report_agent = ReportAgent()
            
            # Load data
            st.session_state.data_agent.load_data()
            st.session_state.vector_store.load_documents()
            
        st.session_state.initialized = True
        st.success("System initialized successfully!")
        
    except Exception as e:
        st.error(f"Failed to initialize system: {str(e)}")
        return False
    
    return True

# ...existing code...
# ...existing code...
def process_query(query):
    """Process user query through the multi-agent system"""
    try:
        # Ensure LLM client exists (lazy init)
        if 'llm' not in st.session_state:
            try:
                from utils import OllamaClient
                st.session_state.llm = OllamaClient()
            except Exception as e:
                st.error("LLM client not initialized. Ensure Ollama is running (ollama serve) and a model is pulled (e.g., ollama pull llama3.1). Error: " + str(e))
                return None

        # Step 1: Data Agent - Retrieve and validate data
        with st.spinner("Retrieving relevant data..."):
            data_context = st.session_state.data_agent.process_query(query)
        
        # Step 2: Vector search for unstructured data
        text_context = st.session_state.vector_store.search(query, k=3)
        
        # Build prompt and log it
        prompt = f"""User question:
{query}

Structured summary:
{data_context.get('summary', '') if isinstance(data_context, dict) else str(data_context)}

Docs:
{text_context}
"""
        with st.spinner("Querying LLM (Ollama)..."):
            llm_response = st.session_state.llm.generate(prompt)
        return llm_response

    except Exception as e:
        st.error(f"Error processing query: {str(e)}")
        return None
# ...existing code...

def main():
    st.set_page_config(
        page_title="Energy Management Assistant",
        page_icon="⚡",
        layout="wide"
    )
    
    st.title("⚡ Energy Demand & Supply Management Assistant")
    st.markdown("Multi-agent AI system for comprehensive energy data analysis and insights")
    
    # Initialize system
    if not st.session_state.initialized:
        with st.container():
            st.info("🚀 Welcome to the Energy Management AI System!")
            st.markdown("This system provides advanced analytics, real-time monitoring, and executive reporting capabilities.")
            if st.button("🔧 Initialize System", type="primary"):
                if initialize_system():
                    st.rerun()
        return
    
    # Navigation sidebar
    with st.sidebar:
        st.header("🔋 Energy Management AI")
        
        # Main navigation
        page = st.selectbox(
            "📍 Navigate to:",
            [
                "🏠 Dashboard", 
                "💬 Query Interface", 
                "📡 Live Monitoring", 
                "🔍 Data Explorer", 
                "📊 Advanced Analytics",
                "📋 Executive Reports",
                "⚙️ System Settings"
            ]
        )
        
        # Database status indicator
        if 'session_manager' in st.session_state:
            db_status = st.session_state.session_manager.get_database_status()
            if db_status['status'] == 'connected':
                st.success("🗄️ Database Connected")
            else:
                st.warning("🗄️ Database Issues")
        
        # Session management sidebar
        if 'session_manager' in st.session_state:
            st.session_state.session_manager.render_user_sidebar()
            st.session_state.session_manager.render_query_history_sidebar()
            st.session_state.session_manager.render_saved_analyses_sidebar()
    
    # Route to appropriate page
    if page == "🏠 Dashboard":
        render_dashboard()
    elif page == "💬 Query Interface":
        render_query_interface()
    elif page == "📡 Live Monitoring":
        render_live_monitoring()
    elif page == "🔍 Data Explorer":
        render_data_explorer()
    elif page == "📊 Advanced Analytics":
        render_advanced_analytics()
    elif page == "📋 Executive Reports":
        render_executive_reports()
    elif page == "⚙️ System Settings":
        render_system_settings()

def render_dashboard():
    """Render main dashboard with system overview"""
    st.header("🏠 System Dashboard")
    
    # System status overview
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("System Status", "🟢 Online")
    with col2:
        if hasattr(st.session_state, 'data_agent'):
            summary = st.session_state.data_agent.get_data_summary()
            st.metric("Data Points", f"{summary.get('total_records', 0):,}")
    with col3:
        db_status = st.session_state.session_manager.get_database_status()
        st.metric("Database", "🟢 Connected" if db_status['status'] == 'connected' else "🟠 Issues")
    with col4:
        user_info = st.session_state.session_manager.get_user_info()
        st.metric("Queries Today", user_info['query_count'] if user_info else 0)
    
    # Quick insights
    st.subheader("📊 Quick Insights")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if hasattr(st.session_state, 'data_manager'):
            consumption_data = st.session_state.data_manager.get_consumption_data()
            if not consumption_data.empty:
                # Recent demand trend
                recent_data = consumption_data.tail(168)  # Last week
                fig = px.line(
                    recent_data,
                    x='timestamp',
                    y='demand_mw',
                    title='Recent Demand Trend (Last Week)',
                    labels={'demand_mw': 'Demand (MW)', 'timestamp': 'Time'}
                )
                st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        if hasattr(st.session_state, 'data_manager'):
            outage_data = st.session_state.data_manager.get_outage_data()
            if not outage_data.empty:
                # Outage summary
                outage_by_region = outage_data['region'].value_counts()
                fig = px.pie(
                    values=outage_by_region.values,
                    names=outage_by_region.index,
                    title='Outages by Region'
                )
                st.plotly_chart(fig, use_container_width=True)
    
    # Sample queries for quick access
    st.subheader("🚀 Quick Actions")
    
    sample_queries = [
        "What was the peak demand this week?",
        "Show me outage patterns by region",
        "Correlate temperature with energy consumption",
        "Compare this month vs last month demand"
    ]
    
    cols = st.columns(2)
    for i, query in enumerate(sample_queries):
        with cols[i % 2]:
            if st.button(query, key=f"quick_{i}"):
                st.session_state.current_query = query
                # Switch to query interface
                st.session_state.page_redirect = "💬 Query Interface"
                st.rerun()

def render_query_interface():
    """Render the natural language query interface"""
    st.header("💬 Natural Language Query Interface")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("Ask Your Question")
        
        # Query input
        query = st.text_input(
            "Ask about energy demand, supply, or outages:",
            value=getattr(st.session_state, 'current_query', ''),
            placeholder="e.g., What was the peak demand during July 2025?"
        )
        
        if st.button("🔍 Submit Query", type="primary") and query:
            # Add to chat history
            st.session_state.chat_history.append({"role": "user", "content": query})
            
            # Track query start time
            start_time = time.time()
            
            # Process query
            response = process_query(query)
            
            if response:
                execution_time = time.time() - start_time
                st.session_state.chat_history.append({"role": "assistant", "content": response})
                
                # Save to persistent history
                st.session_state.session_manager.save_query_to_history(
                    query_text=query,
                    query_type="energy_analysis",
                    response_data={"response": response},
                    execution_time=execution_time
                )
        
        # Chat history
        st.subheader("💬 Conversation History")
        for i, message in enumerate(reversed(st.session_state.chat_history[-6:])):
            with st.expander(f"{message['role'].title()}: {message['content'][:50]}..."):
                st.write(message['content'])
    
    with col2:
        st.subheader("📊 Results & Visualizations")
        
        if st.session_state.chat_history:
            latest_response = st.session_state.chat_history[-1]
            if latest_response['role'] == 'assistant':
                # Display response
                st.markdown("### Analysis Results")
                st.write(latest_response['content'])
                
                # Generate visualizations based on the latest query
                if len(st.session_state.chat_history) >= 2:
                    latest_query = st.session_state.chat_history[-2]['content']
                    
                    # Generate relevant charts
                    try:
                        if any(word in latest_query.lower() for word in ['peak', 'demand', 'consumption']):
                            # Show demand chart
                            consumption_data = st.session_state.data_manager.get_consumption_data()
                            if not consumption_data.empty:
                                fig = px.line(
                                    consumption_data.head(168),  # Last week
                                    x='timestamp',
                                    y='demand_mw',
                                    title='Energy Demand Over Time',
                                    labels={'demand_mw': 'Demand (MW)', 'timestamp': 'Time'}
                                )
                                st.plotly_chart(fig, use_container_width=True)
                        
                        if any(word in latest_query.lower() for word in ['outage', 'outages']):
                            # Show outage analysis
                            outage_data = st.session_state.data_manager.get_outage_data()
                            if not outage_data.empty:
                                # Outages by cause
                                outage_summary = outage_data['cause'].value_counts()
                                fig = px.bar(
                                    x=outage_summary.index,
                                    y=outage_summary.values,
                                    title='Outages by Cause',
                                    labels={'x': 'Cause', 'y': 'Count'}
                                )
                                st.plotly_chart(fig, use_container_width=True)
                        
                    except Exception as e:
                        st.error(f"Error generating visualizations: {str(e)}")
        
        else:
            st.info("Submit a query to see results and visualizations here.")

def render_live_monitoring():
    """Render live data monitoring interface"""
    live_interface = LiveDataInterface(st.session_state.data_manager)
    live_interface.render_live_data_dashboard()
    live_interface.render_alert_configuration()
    live_interface.export_live_data()

def render_data_explorer():
    """Render SQL query builder and data exploration tools"""
    sql_builder = SQLQueryBuilder()
    
    tab1, tab2 = st.tabs(["🎯 Visual Query Builder", "💻 Direct SQL"])
    
    with tab1:
        sql_builder.render_visual_query_builder()
    
    with tab2:
        sql_builder.render_direct_sql_interface()

def render_advanced_analytics():
    """Render advanced analytics interfaces"""
    st.header("📊 Advanced Analytics")
    
    tab1, tab2 = st.tabs(["🌡️ Temperature Analysis", "🚨 Anomaly Detection"])
    
    with tab1:
        st.subheader("Temperature Correlation Analysis")
        
        if hasattr(st.session_state, 'data_manager'):
            consumption_data = st.session_state.data_manager.get_consumption_data()
            
            if not consumption_data.empty:
                temperature_analyzer = TemperatureAnalyzer()
                
                with st.spinner("Running temperature analysis..."):
                    analysis_result = temperature_analyzer.analyze_temperature_correlation(consumption_data)
                
                if analysis_result:
                    # Display correlation insights
                    st.write("### 🔍 Temperature Insights")
                    for insight in analysis_result.get('key_insights', []):
                        st.info(f"• {insight}")
                    
                    # Display charts
                    if 'visualizations' in analysis_result:
                        for viz in analysis_result['visualizations']:
                            st.plotly_chart(viz, use_container_width=True)
    
    with tab2:
        st.subheader("Anomaly Detection")
        
        if hasattr(st.session_state, 'data_manager'):
            consumption_data = st.session_state.data_manager.get_consumption_data()
            
            if not consumption_data.empty:
                anomaly_detector = AnomalyDetector()
                
                with st.spinner("Detecting anomalies..."):
                    detection_result = anomaly_detector.detect_anomalies(consumption_data)
                
                if detection_result:
                    # Display anomaly summary
                    summary = detection_result.get('summary', {})
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Anomalies Detected", summary.get('total_anomalies_detected', 0))
                    with col2:
                        st.metric("Anomaly Level", summary.get('anomaly_level', 'Unknown'))
                    with col3:
                        st.metric("Confidence", f"{summary.get('confidence_score', 0):.1%}")
                    
                    # Display charts
                    if 'visualizations' in detection_result:
                        for viz in detection_result['visualizations']:
                            st.plotly_chart(viz, use_container_width=True)

def render_executive_reports():
    """Render presentation and report generation interface"""
    presentation_interface = PresentationInterface()
    
    # Get recent analysis results for presentation
    analysis_results = {}
    
    if hasattr(st.session_state, 'data_manager'):
        # Gather analysis data
        consumption_data = st.session_state.data_manager.get_consumption_data()
        outage_data = st.session_state.data_manager.get_outage_data()
        
        if not consumption_data.empty:
            analysis_results['consumption_summary'] = {
                'record_count': len(consumption_data),
                'peak_demand': consumption_data['demand_mw'].max(),
                'avg_demand': consumption_data['demand_mw'].mean(),
                'total_generation': consumption_data['generation_mw'].sum() if 'generation_mw' in consumption_data.columns else None
            }
        
        if not outage_data.empty:
            analysis_results['outage_summary'] = {
                'total_outages': len(outage_data),
                'avg_duration': outage_data['duration_hours'].mean(),
                'total_downtime': outage_data['duration_hours'].sum()
            }
    
    # Render presentation interface
    presentation_interface.render_presentation_generator(
        analysis_results=analysis_results,
        query_context={'time_range': {'description': 'Recent Analysis Period'}}
    )

def render_system_settings():
    """Render system settings and configuration"""
    st.header("⚙️ System Settings")
    
    tab1, tab2, tab3 = st.tabs(["🔧 General", "🗄️ Database", "📊 Analytics"])
    
    with tab1:
        st.subheader("General Settings")
        
        # System status
        col1, col2 = st.columns(2)
        with col1:
            st.write("**System Status**")
            st.success("✅ Data Agent: Active")
            st.success("✅ Analysis Agent: Active")
            st.success("✅ Report Agent: Active")
        
        with col2:
            st.write("**Available Data**")
            if hasattr(st.session_state, 'data_agent'):
                summary = st.session_state.data_agent.get_data_summary()
                st.json(summary)
    
    with tab2:
        st.subheader("Database Configuration")
        
        # Database status
        if 'session_manager' in st.session_state:
            db_status = st.session_state.session_manager.get_database_status()
            
            if db_status['status'] == 'connected':
                st.success(f"✅ {db_status['message']}")
            else:
                st.error(f"❌ {db_status['message']}")
        
        # User analytics
        user_info = st.session_state.session_manager.get_user_info()
        if user_info:
            st.write("**User Session Info**")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("User ID", user_info['username'])
            with col2:
                st.metric("Total Queries", user_info['query_count'])
            with col3:
                st.metric("Saved Analyses", user_info['saved_analyses_count'])
    
    with tab3:
        st.subheader("Analytics Configuration")
        
        # Query analytics
        analytics = st.session_state.session_manager.get_query_analytics()
        if analytics and 'query_type_breakdown' in analytics:
            st.write("**Query Type Distribution**")
            type_data = analytics['query_type_breakdown']
            if type_data:
                df = pd.DataFrame(type_data)
                fig = px.pie(df, values='type_count', names='query_type', title='Query Types')
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.subheader("Vector Store")
            if hasattr(st.session_state, 'vector_store'):
                doc_count = st.session_state.vector_store.get_document_count()
                st.metric("Documents Indexed", doc_count)
                st.success("✅ ChromaDB: Connected")

if __name__ == "__main__":
    main()
