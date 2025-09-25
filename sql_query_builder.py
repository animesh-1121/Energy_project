"""
SQL Query Builder for Advanced Data Exploration
Provides visual query builder and direct SQL interface
"""

import streamlit as st
import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor
import os
import logging
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go

class SQLQueryBuilder:
    """Visual SQL query builder for energy data exploration"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.database_url = os.getenv('DATABASE_URL')
        
        # Define available tables and their schemas
        self.table_schemas = {
            'consumption_data': {
                'columns': ['timestamp', 'region', 'demand_mw', 'generation_mw', 'temperature_f'],
                'description': 'Historical energy consumption and generation data',
                'sample_data': True
            },
            'query_history': {
                'columns': ['query_id', 'user_id', 'query_text', 'query_type', 'created_at', 'execution_time'],
                'description': 'User query history and analytics',
                'sample_data': False
            },
            'saved_analyses': {
                'columns': ['analysis_id', 'user_id', 'analysis_name', 'analysis_type', 'created_at', 'tags'],
                'description': 'Saved analysis configurations',
                'sample_data': False
            }
        }
    
    def get_connection(self):
        """Get database connection"""
        try:
            return psycopg2.connect(self.database_url, cursor_factory=RealDictCursor)
        except Exception as e:
            self.logger.error(f"Database connection error: {str(e)}")
            return None
    
    def execute_query(self, query, params=None):
        """Execute SQL query safely"""
        # Basic SQL injection prevention
        dangerous_keywords = ['DROP', 'DELETE', 'INSERT', 'UPDATE', 'ALTER', 'CREATE', 'TRUNCATE']
        query_upper = query.upper()
        
        for keyword in dangerous_keywords:
            if keyword in query_upper:
                return None, f"Query contains potentially dangerous keyword: {keyword}"
        
        try:
            conn = self.get_connection()
            if not conn:
                return None, "Database connection failed"
            
            with conn.cursor() as cur:
                cur.execute(query, params)
                
                # Handle different query types
                if cur.description:  # SELECT query
                    results = cur.fetchall()
                    columns = [desc[0] for desc in cur.description]
                    df = pd.DataFrame(results, columns=columns)
                    return df, None
                else:  # Non-SELECT query
                    return pd.DataFrame(), "Query executed successfully (no results to display)"
                    
        except Exception as e:
            error_msg = f"Query execution error: {str(e)}"
            self.logger.error(error_msg)
            return None, error_msg
        finally:
            if conn:
                conn.close()
    
    def render_visual_query_builder(self):
        """Render visual query builder interface"""
        st.subheader("🎯 Visual Query Builder")
        
        # Step 1: Table Selection
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.write("**1. Select Data Source**")
            
            # For demo, we'll work with CSV data since we don't have the consumption data in PostgreSQL yet
            data_source = st.selectbox(
                "Choose data source",
                options=['CSV Files (Sample Data)', 'Database Tables (User Data)'],
                index=0
            )
            
            if data_source == 'CSV Files (Sample Data)':
                available_tables = ['consumption_logs', 'outage_events']
            else:
                available_tables = list(self.table_schemas.keys())
            
            selected_table = st.selectbox("Select table", available_tables)
        
        with col2:
            st.write("**2. Configure Query**")
            
            # Get table schema
            if data_source == 'CSV Files (Sample Data)':
                if selected_table == 'consumption_logs':
                    columns = ['timestamp', 'region', 'demand_mw', 'generation_mw', 'temperature_f']
                else:  # outage_events
                    columns = ['timestamp', 'region', 'cause', 'duration_hours', 'customers_affected']
            else:
                columns = self.table_schemas[selected_table]['columns']
            
            # Column selection
            selected_columns = st.multiselect(
                "Select columns",
                options=columns,
                default=columns[:3]  # Select first 3 by default
            )
        
        # Step 2: Filters
        st.write("**3. Add Filters**")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # Date range filter
            use_date_filter = st.checkbox("Date Range Filter")
            if use_date_filter:
                date_range = st.date_input(
                    "Select date range",
                    value=[datetime.now() - timedelta(days=30), datetime.now()],
                    max_value=datetime.now()
                )
        
        with col2:
            # Region filter (if applicable)
            if 'region' in columns:
                use_region_filter = st.checkbox("Region Filter")
                if use_region_filter:
                    regions = st.multiselect(
                        "Select regions",
                        options=['North', 'South', 'East', 'West', 'Central'],
                        default=['North', 'South']
                    )
        
        with col3:
            # Numerical range filter
            numerical_columns = ['demand_mw', 'generation_mw', 'temperature_f', 'duration_hours', 'customers_affected']
            available_numerical = [col for col in columns if col in numerical_columns]
            
            if available_numerical:
                use_numerical_filter = st.checkbox("Numerical Range Filter")
                if use_numerical_filter:
                    filter_column = st.selectbox("Column to filter", available_numerical)
                    min_val = st.number_input(f"Minimum {filter_column}", value=0.0)
                    max_val = st.number_input(f"Maximum {filter_column}", value=10000.0)
        
        # Step 3: Aggregation
        st.write("**4. Aggregation (Optional)**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            use_aggregation = st.checkbox("Enable Aggregation")
            if use_aggregation:
                group_by_column = st.selectbox("Group by", options=columns)
                
        with col2:
            if use_aggregation:
                agg_functions = st.multiselect(
                    "Aggregation functions",
                    options=['COUNT', 'SUM', 'AVG', 'MIN', 'MAX'],
                    default=['AVG']
                )
        
        # Step 4: Generate and Execute Query
        if st.button("🔍 Generate and Execute Query"):
            # Build query based on selections
            if data_source == 'CSV Files (Sample Data)':
                df = self._execute_csv_query(
                    selected_table, selected_columns, 
                    locals() if 'use_date_filter' in locals() and use_date_filter else None
                )
                if df is not None:
                    st.success(f"Query executed successfully! Found {len(df)} records.")
                    self._display_query_results(df)
                else:
                    st.error("Failed to execute query on CSV data")
            else:
                # Generate SQL query
                query = self._build_sql_query(
                    selected_table, selected_columns,
                    locals()  # Pass all local variables for filter conditions
                )
                
                st.code(query, language='sql')
                
                # Execute query
                df, error = self.execute_query(query)
                if error:
                    st.error(error)
                else:
                    st.success(f"Query executed successfully! Found {len(df)} records.")
                    self._display_query_results(df)
    
    def _execute_csv_query(self, table, columns, filters=None):
        """Execute query on CSV data"""
        try:
            # Load CSV data
            if table == 'consumption_logs':
                df = pd.read_csv('data/consumption_logs.csv')
            else:
                df = pd.read_csv('data/outage_events.csv')
            
            # Convert timestamp to datetime
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Apply filters
            if filters and 'use_date_filter' in filters and filters['use_date_filter']:
                if 'date_range' in filters and len(filters['date_range']) == 2:
                    start_date, end_date = filters['date_range']
                    df = df[(df['timestamp'].dt.date >= start_date) & (df['timestamp'].dt.date <= end_date)]
            
            # Select columns
            if columns:
                available_columns = [col for col in columns if col in df.columns]
                df = df[available_columns]
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error executing CSV query: {str(e)}")
            return None
    
    def _build_sql_query(self, table, columns, filters):
        """Build SQL query from visual selections"""
        # SELECT clause
        if columns:
            select_clause = ", ".join(columns)
        else:
            select_clause = "*"
        
        # FROM clause
        query = f"SELECT {select_clause} FROM {table}"
        
        # WHERE clause
        where_conditions = []
        
        if 'use_date_filter' in filters and filters['use_date_filter']:
            if 'date_range' in filters and len(filters['date_range']) == 2:
                start_date, end_date = filters['date_range']
                where_conditions.append(f"timestamp >= '{start_date}' AND timestamp <= '{end_date}'")
        
        if 'use_region_filter' in filters and filters['use_region_filter'] and 'regions' in filters:
            region_list = "', '".join(filters['regions'])
            where_conditions.append(f"region IN ('{region_list}')")
        
        if where_conditions:
            query += " WHERE " + " AND ".join(where_conditions)
        
        # GROUP BY clause
        if 'use_aggregation' in filters and filters['use_aggregation']:
            group_col = filters.get('group_by_column')
            if group_col:
                query += f" GROUP BY {group_col}"
        
        # LIMIT clause for safety
        query += " LIMIT 1000"
        
        return query
    
    def _display_query_results(self, df):
        """Display query results with visualizations"""
        if df.empty:
            st.info("No data found matching the query criteria.")
            return
        
        # Display data table
        st.subheader("📋 Query Results")
        st.dataframe(df.head(100))  # Show first 100 rows
        
        # Generate automatic visualizations
        st.subheader("📊 Automatic Visualizations")
        
        # Time series chart if timestamp column exists
        if 'timestamp' in df.columns:
            numeric_columns = df.select_dtypes(include=['number']).columns.tolist()
            if numeric_columns:
                chart_column = st.selectbox("Select column for time series", numeric_columns)
                
                fig = px.line(
                    df.sort_values('timestamp'),
                    x='timestamp',
                    y=chart_column,
                    title=f"{chart_column} Over Time",
                    color='region' if 'region' in df.columns else None
                )
                st.plotly_chart(fig, use_container_width=True)
        
        # Correlation heatmap for numerical columns
        numeric_df = df.select_dtypes(include=['number'])
        if len(numeric_df.columns) > 1:
            correlation_matrix = numeric_df.corr()
            
            fig = go.Figure(data=go.Heatmap(
                z=correlation_matrix.values,
                x=correlation_matrix.columns,
                y=correlation_matrix.columns,
                colorscale='RdBu',
                zmid=0
            ))
            fig.update_layout(title="Correlation Heatmap", height=500)
            st.plotly_chart(fig, use_container_width=True)
        
        # Data export
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📥 Download Results as CSV"):
                csv = df.to_csv(index=False)
                st.download_button(
                    "Download CSV",
                    csv,
                    f"query_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    "text/csv"
                )
        
        with col2:
            if st.button("💾 Save Query Configuration"):
                # This would save the query configuration for reuse
                st.info("Query configuration saved! (Feature coming soon)")
    
    def render_direct_sql_interface(self):
        """Render direct SQL query interface"""
        st.subheader("💻 Direct SQL Interface")
        
        # SQL query input
        query = st.text_area(
            "Enter your SQL query:",
            height=200,
            placeholder="""SELECT region, AVG(demand_mw) as avg_demand 
FROM consumption_data 
WHERE timestamp >= '2025-07-01'
GROUP BY region 
ORDER BY avg_demand DESC;"""
        )
        
        # Query help
        with st.expander("📚 Query Examples & Help"):
            st.markdown("""
            **Example Queries:**
            
            ```sql
            -- Basic data exploration
            SELECT * FROM consumption_data LIMIT 10;
            
            -- Average demand by region
            SELECT region, AVG(demand_mw) as avg_demand 
            FROM consumption_data 
            GROUP BY region;
            
            -- Peak demand analysis
            SELECT timestamp, region, demand_mw 
            FROM consumption_data 
            WHERE demand_mw = (SELECT MAX(demand_mw) FROM consumption_data);
            
            -- Temperature correlation
            SELECT temperature_f, demand_mw, region 
            FROM consumption_data 
            WHERE temperature_f > 90 OR temperature_f < 32;
            ```
            
            **Available Tables:**
            - `consumption_data`: Energy consumption and generation data
            - `query_history`: User query history
            - `saved_analyses`: Saved analysis configurations
            """)
        
        # Execute button
        if st.button("▶️ Execute Query") and query.strip():
            with st.spinner("Executing query..."):
                df, error = self.execute_query(query)
                
                if error:
                    st.error(error)
                else:
                    st.success(f"Query executed successfully!")
                    self._display_query_results(df)