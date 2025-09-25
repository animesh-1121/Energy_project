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
from sample_data_generator import generate_sample_data
from session_manager import StreamlitSessionManager
from advanced_analytics import TemperatureAnalyzer, AnomalyDetector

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

def process_query(query):
    """Process user query through the multi-agent system"""
    try:
        # Step 1: Data Agent - Retrieve and validate data
        with st.spinner("Retrieving relevant data..."):
            data_context = st.session_state.data_agent.process_query(query)
        
        # Step 2: Vector search for unstructured data
        text_context = st.session_state.vector_store.search(query, k=3)
        
        # Step 3: Analysis Agent - Perform analysis
        with st.spinner("Analyzing data..."):
            analysis_result = st.session_state.analysis_agent.analyze(
                query, data_context, text_context
            )
        
        # Step 4: Report Agent - Generate response
        with st.spinner("Generating report..."):
            response = st.session_state.report_agent.generate_response(
                query, data_context, analysis_result
            )
        
        return response
        
    except Exception as e:
        st.error(f"Error processing query: {str(e)}")
        return None

def main():
    st.set_page_config(
        page_title="Energy Management Assistant",
        page_icon="⚡",
        layout="wide"
    )
    
    st.title("⚡ Energy Demand & Supply Management Assistant")
    st.markdown("Multi-agent AI system for energy data analysis and insights")
    
    # Initialize system
    if not st.session_state.initialized:
        if st.button("Initialize System"):
            if initialize_system():
                st.rerun()
        return
    
    # Sidebar with system status
    with st.sidebar:
        st.header("System Status")
        st.success("✅ System Online")
        
        st.header("Available Data")
        if hasattr(st.session_state, 'data_agent'):
            summary = st.session_state.data_agent.get_data_summary()
            st.json(summary)
        
        st.header("Sample Queries")
        sample_queries = [
            "What was the peak demand last week?",
            "Show me outage patterns by region",
            "Correlate temperature with energy consumption",
            "List top 3 outage causes",
            "Compare this month vs last month demand"
        ]
        
        for query in sample_queries:
            if st.button(query, key=f"sample_{hash(query)}"):
                st.session_state.current_query = query
    
    # Main interface
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.header("Query Interface")
        
        # Query input
        query = st.text_input(
            "Ask about energy demand, supply, or outages:",
            value=getattr(st.session_state, 'current_query', ''),
            placeholder="e.g., What was the peak demand during July 2025?"
        )
        
        if st.button("Submit Query") and query:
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
        st.header("Conversation History")
        for i, message in enumerate(reversed(st.session_state.chat_history[-6:])):
            with st.expander(f"{message['role'].title()}: {message['content'][:50]}..."):
                st.write(message['content'])
    
    with col2:
        st.header("Results & Visualizations")
        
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
                                
                                # Outages by region
                                region_summary = outage_data['region'].value_counts()
                                fig = px.pie(
                                    values=region_summary.values,
                                    names=region_summary.index,
                                    title='Outages by Region'
                                )
                                st.plotly_chart(fig, use_container_width=True)
                        
                    except Exception as e:
                        st.error(f"Error generating visualizations: {str(e)}")
        
        else:
            st.info("Submit a query to see results and visualizations here.")
    
    # Data overview section
    st.header("📊 Data Overview")
    
    tab1, tab2, tab3 = st.tabs(["Consumption Data", "Outage Events", "System Metrics"])
    
    with tab1:
        if hasattr(st.session_state, 'data_manager'):
            consumption_data = st.session_state.data_manager.get_consumption_data()
            if not consumption_data.empty:
                st.dataframe(consumption_data.head(50))
                
                # Quick stats
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Records", len(consumption_data))
                with col2:
                    st.metric("Peak Demand (MW)", f"{consumption_data['demand_mw'].max():.1f}")
                with col3:
                    st.metric("Avg Demand (MW)", f"{consumption_data['demand_mw'].mean():.1f}")
                with col4:
                    st.metric("Date Range", f"{(consumption_data['timestamp'].max() - consumption_data['timestamp'].min()).days} days")
    
    with tab2:
        if hasattr(st.session_state, 'data_manager'):
            outage_data = st.session_state.data_manager.get_outage_data()
            if not outage_data.empty:
                st.dataframe(outage_data.head(50))
                
                # Quick stats
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Outages", len(outage_data))
                with col2:
                    st.metric("Avg Duration (hrs)", f"{outage_data['duration_hours'].mean():.1f}")
                with col3:
                    st.metric("Most Common Cause", outage_data['cause'].mode().iloc[0] if not outage_data.empty else "N/A")
                with col4:
                    st.metric("Most Affected Region", outage_data['region'].mode().iloc[0] if not outage_data.empty else "N/A")
    
    with tab3:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Agent Status")
            st.success("✅ Data Agent: Active")
            st.success("✅ Analysis Agent: Active")
            st.success("✅ Report Agent: Active")
        
        with col2:
            st.subheader("Vector Store")
            if hasattr(st.session_state, 'vector_store'):
                doc_count = st.session_state.vector_store.get_document_count()
                st.metric("Documents Indexed", doc_count)
                st.success("✅ ChromaDB: Connected")

if __name__ == "__main__":
    main()
