# Energy Management Multi-Agent System

## Overview

This is an intelligent energy management system that uses a multi-agent architecture to analyze and report on energy consumption, outage events, and maintenance operations. The system combines structured data analysis (CSV/database) with unstructured document processing (maintenance reports) to provide comprehensive insights and decision support for power sector operations.

The application features a Streamlit-based web interface where users can query energy data using natural language, receive automated analysis, and view interactive visualizations. The system processes time-series consumption data, outage events, and maintenance reports to identify patterns, anomalies, and correlations.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Multi-Agent Architecture
The system implements a specialized agent pattern where three distinct agents handle different aspects of energy data processing:

- **Data Agent**: Manages data loading, cleaning, and validation for structured energy data (consumption logs, outage events)
- **Analysis Agent**: Performs statistical analysis, time-series analysis, anomaly detection, and correlation analysis
- **Report Agent**: Converts technical analysis results into natural language summaries and recommendations

This separation allows for specialized processing while maintaining clean interfaces between components.

### Data Processing Pipeline
The system handles both structured and unstructured data through separate but coordinated pipelines:

- **Structured Data**: CSV files containing consumption logs and outage events are processed through pandas DataFrames with validation and cleaning
- **Unstructured Data**: Text-based maintenance reports are processed through ChromaDB vector storage for semantic search and retrieval

### Frontend Architecture
Built on Streamlit for rapid deployment and interactive data visualization:
- Real-time chart generation using Plotly Express and Plotly Graph Objects
- Session state management for multi-step interactions
- Integrated chat interface for natural language queries

### Data Storage Strategy
Hybrid approach combining file-based and vector storage:
- **CSV Files**: Primary storage for structured time-series data in the `data/` directory
- **ChromaDB**: Vector database for embedding and searching unstructured maintenance documents
- **Session State**: Temporary storage for loaded data and analysis results during user sessions

### Sample Data Generation
Includes a comprehensive sample data generator that creates realistic energy consumption patterns, outage events, and maintenance reports for demonstration and testing purposes. The generator creates time-series data with realistic seasonal patterns, regional variations, and correlated outage events.

### Analysis Capabilities
The system provides multiple analysis types based on query content:
- Peak demand analysis and load profiling
- Outage correlation analysis with consumption patterns
- Time-series trend analysis and seasonality detection
- Anomaly detection for unusual consumption patterns
- Regional comparison and performance metrics

### Natural Language Processing
Query interpretation system that parses user requests and routes them to appropriate analysis functions:
- Time expression parsing (e.g., "last week", "past 30 days")
- Analysis type detection based on keywords
- Context-aware response generation

## External Dependencies

### Core Framework Dependencies
- **Streamlit**: Web application framework for the user interface and data visualization dashboard
- **Pandas**: Primary data manipulation and analysis library for structured energy data
- **NumPy**: Numerical computing support for statistical calculations and array operations

### Visualization and Analysis
- **Plotly Express & Graph Objects**: Interactive charting and visualization for energy consumption trends, outage patterns, and analytical results
- **SciPy**: Statistical analysis functions including correlation analysis and hypothesis testing
- **Scikit-learn**: Machine learning utilities for clustering, anomaly detection, and data preprocessing

### Vector Database and Search
- **ChromaDB**: Vector database for storing and semantically searching unstructured maintenance reports and incident documentation
- **Embeddings**: Text embedding capabilities for semantic similarity search in maintenance documents

### Data Processing and Utilities
- **Pathlib**: File system path management for cross-platform compatibility
- **Logging**: System-wide logging for debugging and monitoring agent interactions
- **DateTime/Timedelta**: Time-series data handling and temporal analysis capabilities

### Sample Data Dependencies
- **Random/NumPy Random**: Realistic sample data generation for consumption patterns, outage simulation, and maintenance report creation

The system is designed to be self-contained with minimal external API dependencies, making it suitable for deployment in environments with limited internet connectivity or strict security requirements.