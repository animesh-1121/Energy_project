"""
Session Manager for Streamlit Energy Management Application
Integrates user persistence with Streamlit session state
"""

import streamlit as st
import uuid
import time
import logging
from datetime import datetime
from database_manager import DatabaseManager, UserManager, QueryHistoryManager, SavedAnalysisManager

class StreamlitSessionManager:
    """Manages user sessions in Streamlit application"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Initialize database components
        try:
            self.db_manager = DatabaseManager()
            self.user_manager = UserManager(self.db_manager)
            self.query_manager = QueryHistoryManager(self.db_manager)
            self.analysis_manager = SavedAnalysisManager(self.db_manager)
            
            self._initialize_session()
            
        except Exception as e:
            self.logger.error(f"Failed to initialize session manager: {str(e)}")
            self.db_manager = None
            st.error("Database connection failed. Running in read-only mode.")
    
    def _initialize_session(self):
        """Initialize session state with user management"""
        # Generate session ID if not exists
        if 'session_id' not in st.session_state:
            st.session_state.session_id = str(uuid.uuid4())
        
        # Initialize user if not exists
        if 'user_id' not in st.session_state and self.db_manager:
            user = self.user_manager.get_or_create_user(
                session_id=st.session_state.session_id
            )
            
            if user:
                st.session_state.user_id = user['user_id']
                st.session_state.username = user['username']
                st.session_state.user_preferences = user.get('preferences', {})
                
                # Create session record
                self.user_manager.create_session(
                    user_id=st.session_state.user_id,
                    session_id=st.session_state.session_id
                )
        
        # Initialize query history if not exists
        if 'persistent_query_history' not in st.session_state:
            st.session_state.persistent_query_history = []
            self._load_query_history()
        
        # Initialize saved analyses if not exists
        if 'saved_analyses' not in st.session_state:
            st.session_state.saved_analyses = []
            self._load_saved_analyses()
    
    def _load_query_history(self):
        """Load user's query history from database"""
        if self.db_manager and 'user_id' in st.session_state:
            try:
                history = self.query_manager.get_user_query_history(
                    user_id=st.session_state.user_id,
                    limit=20
                )
                
                # Convert to format compatible with existing chat history
                for record in history:
                    st.session_state.persistent_query_history.append({
                        'query_id': record['query_id'],
                        'timestamp': record['created_at'],
                        'query': record['query_text'],
                        'query_type': record['query_type'],
                        'execution_time': record['execution_time']
                    })
                
            except Exception as e:
                self.logger.error(f"Error loading query history: {str(e)}")
    
    def _load_saved_analyses(self):
        """Load user's saved analyses from database"""
        if self.db_manager and 'user_id' in st.session_state:
            try:
                analyses = self.analysis_manager.get_user_saved_analyses(
                    user_id=st.session_state.user_id
                )
                st.session_state.saved_analyses = analyses
                
            except Exception as e:
                self.logger.error(f"Error loading saved analyses: {str(e)}")
    
    def save_query_to_history(self, query_text, query_type=None, response_data=None, 
                             analysis_results=None, execution_time=None):
        """Save query and response to persistent history"""
        if not self.db_manager or 'user_id' not in st.session_state:
            return None
        
        try:
            record = self.query_manager.save_query(
                user_id=st.session_state.user_id,
                session_id=st.session_state.session_id,
                query_text=query_text,
                query_type=query_type,
                response_data=response_data,
                analysis_results=analysis_results,
                execution_time=execution_time
            )
            
            # Add to session state for immediate display
            if record:
                st.session_state.persistent_query_history.insert(0, {
                    'query_id': record['query_id'],
                    'timestamp': record['created_at'],
                    'query': query_text,
                    'query_type': query_type,
                    'execution_time': execution_time
                })
            
            return record
            
        except Exception as e:
            self.logger.error(f"Error saving query to history: {str(e)}")
            return None
    
    def save_analysis(self, analysis_name, analysis_type, data_context, 
                     analysis_results, visualization_config=None, tags=None):
        """Save analysis for later retrieval"""
        if not self.db_manager or 'user_id' not in st.session_state:
            return None
        
        try:
            saved_analysis = self.analysis_manager.save_analysis(
                user_id=st.session_state.user_id,
                analysis_name=analysis_name,
                analysis_type=analysis_type,
                data_context=data_context,
                analysis_results=analysis_results,
                visualization_config=visualization_config,
                tags=tags
            )
            
            # Update session state
            if saved_analysis:
                st.session_state.saved_analyses.insert(0, saved_analysis)
            
            return saved_analysis
            
        except Exception as e:
            self.logger.error(f"Error saving analysis: {str(e)}")
            return None
    
    def get_query_analytics(self):
        """Get analytics about user's query patterns"""
        if not self.db_manager or 'user_id' not in st.session_state:
            return {}
        
        try:
            return self.query_manager.get_query_analytics(
                user_id=st.session_state.user_id
            )
        except Exception as e:
            self.logger.error(f"Error getting query analytics: {str(e)}")
            return {}
    
    def update_user_preferences(self, preferences):
        """Update user preferences"""
        if not self.db_manager or 'user_id' not in st.session_state:
            return None
        
        try:
            updated_user = self.user_manager.update_user_preferences(
                user_id=st.session_state.user_id,
                preferences=preferences
            )
            
            if updated_user:
                st.session_state.user_preferences = updated_user['preferences']
            
            return updated_user
            
        except Exception as e:
            self.logger.error(f"Error updating user preferences: {str(e)}")
            return None
    
    def get_user_info(self):
        """Get current user information"""
        if 'user_id' not in st.session_state:
            return None
        
        return {
            'user_id': st.session_state.get('user_id'),
            'username': st.session_state.get('username'),
            'session_id': st.session_state.get('session_id'),
            'preferences': st.session_state.get('user_preferences', {}),
            'query_count': len(st.session_state.get('persistent_query_history', [])),
            'saved_analyses_count': len(st.session_state.get('saved_analyses', []))
        }
    
    def render_user_sidebar(self):
        """Render user information and controls in sidebar"""
        st.sidebar.header("👤 User Profile")
        
        user_info = self.get_user_info()
        if user_info:
            st.sidebar.write(f"**User:** {user_info['username']}")
            st.sidebar.write(f"**Queries:** {user_info['query_count']}")
            st.sidebar.write(f"**Saved:** {user_info['saved_analyses_count']}")
            
            # User preferences
            with st.sidebar.expander("⚙️ Preferences"):
                # Theme preference
                theme_pref = st.selectbox(
                    "Theme",
                    options=["auto", "light", "dark"],
                    index=0 if user_info['preferences'].get('theme', 'auto') == 'auto' else 
                          1 if user_info['preferences'].get('theme') == 'light' else 2
                )
                
                # Default analysis depth
                analysis_depth = st.selectbox(
                    "Analysis Depth",
                    options=["basic", "standard", "comprehensive"],
                    index=1 if user_info['preferences'].get('analysis_depth', 'standard') == 'standard' else
                          0 if user_info['preferences'].get('analysis_depth') == 'basic' else 2
                )
                
                # Auto-save queries
                auto_save = st.checkbox(
                    "Auto-save queries",
                    value=user_info['preferences'].get('auto_save_queries', True)
                )
                
                if st.button("Save Preferences"):
                    new_preferences = {
                        'theme': theme_pref,
                        'analysis_depth': analysis_depth,
                        'auto_save_queries': auto_save
                    }
                    self.update_user_preferences(new_preferences)
                    st.success("Preferences saved!")
        else:
            st.sidebar.warning("User session not available")
    
    def render_query_history_sidebar(self):
        """Render query history in sidebar"""
        st.sidebar.header("📜 Query History")
        
        history = st.session_state.get('persistent_query_history', [])
        
        if history:
            # Show recent queries
            for i, query_record in enumerate(history[:10]):  # Show last 10 queries
                with st.sidebar.expander(
                    f"Query {i+1}: {query_record['query'][:30]}...",
                    expanded=False
                ):
                    st.write(f"**Type:** {query_record.get('query_type', 'general')}")
                    st.write(f"**Time:** {query_record['timestamp']}")
                    if query_record.get('execution_time'):
                        st.write(f"**Duration:** {query_record['execution_time']:.2f}s")
                    
                    # Button to rerun query
                    if st.button(f"Rerun", key=f"rerun_{query_record.get('query_id', i)}"):
                        st.session_state.current_query = query_record['query']
                        st.rerun()
        else:
            st.sidebar.info("No query history available")
    
    def render_saved_analyses_sidebar(self):
        """Render saved analyses in sidebar"""
        st.sidebar.header("💾 Saved Analyses")
        
        analyses = st.session_state.get('saved_analyses', [])
        
        if analyses:
            for analysis in analyses[:5]:  # Show first 5
                with st.sidebar.expander(
                    f"{analysis['analysis_name'][:25]}...",
                    expanded=False
                ):
                    st.write(f"**Type:** {analysis['analysis_type']}")
                    st.write(f"**Created:** {analysis['created_at']}")
                    if analysis.get('tags'):
                        st.write(f"**Tags:** {', '.join(analysis['tags'])}")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("Load", key=f"load_{analysis['analysis_id']}"):
                            # Load saved analysis (implement loading logic)
                            st.info("Analysis loading feature coming soon!")
                    
                    with col2:
                        if analysis.get('is_favorite'):
                            st.write("⭐")
        else:
            st.sidebar.info("No saved analyses")
    
    def get_database_status(self):
        """Get database connection status"""
        if self.db_manager:
            try:
                conn = self.db_manager._get_connection()
                if conn and not conn.closed:
                    return {
                        'status': 'connected',
                        'message': 'Database connected successfully'
                    }
                else:
                    return {
                        'status': 'disconnected',
                        'message': 'Database connection closed'
                    }
            except Exception as e:
                return {
                    'status': 'error',
                    'message': f'Database error: {str(e)}'
                }
        else:
            return {
                'status': 'unavailable',
                'message': 'Database not initialized'
            }