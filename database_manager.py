"""
Database Manager for User Persistence and Session Management
Handles user sessions, query history, and saved analyses
"""

import psycopg2
from psycopg2.extras import RealDictCursor, Json
import os
import logging
from datetime import datetime
import uuid
import json
import hashlib

class DatabaseManager:
    """Manages PostgreSQL database connections and operations"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.connection = None
        self.database_url = os.getenv('DATABASE_URL')
        
        if not self.database_url:
            self.logger.error("DATABASE_URL environment variable not found")
            raise ValueError("Database configuration missing")
        
        self._initialize_database()
    
    def _get_connection(self):
        """Get database connection"""
        try:
            if self.connection is None or self.connection.closed:
                self.connection = psycopg2.connect(
                    self.database_url,
                    cursor_factory=RealDictCursor
                )
            return self.connection
        except Exception as e:
            self.logger.error(f"Database connection error: {str(e)}")
            raise
    
    def _initialize_database(self):
        """Create database tables if they don't exist"""
        try:
            conn = self._get_connection()
            with conn.cursor() as cur:
                # Create users table with proper UUID handling
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        user_id UUID PRIMARY KEY,
                        username VARCHAR(100) UNIQUE,
                        email VARCHAR(255),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        preferences JSONB DEFAULT '{}',
                        session_data JSONB DEFAULT '{}'
                    )
                """)
                
                # Create query_history table with proper UUID handling
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS query_history (
                        query_id UUID PRIMARY KEY,
                        user_id UUID REFERENCES users(user_id) ON DELETE CASCADE,
                        session_id VARCHAR(255),
                        query_text TEXT NOT NULL,
                        query_type VARCHAR(100),
                        response_data JSONB,
                        analysis_results JSONB,
                        execution_time FLOAT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        query_hash VARCHAR(64)
                    )
                """)
                
                # Create saved_analyses table with proper UUID handling
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS saved_analyses (
                        analysis_id UUID PRIMARY KEY,
                        user_id UUID REFERENCES users(user_id) ON DELETE CASCADE,
                        analysis_name VARCHAR(255) NOT NULL,
                        analysis_type VARCHAR(100),
                        data_context JSONB,
                        analysis_results JSONB,
                        visualization_config JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        is_favorite BOOLEAN DEFAULT FALSE,
                        tags TEXT[]
                    )
                """)
                
                # Create user_sessions table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS user_sessions (
                        session_id VARCHAR(255) PRIMARY KEY,
                        user_id UUID REFERENCES users(user_id) ON DELETE CASCADE,
                        ip_address INET,
                        user_agent TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        is_active BOOLEAN DEFAULT TRUE,
                        session_data JSONB DEFAULT '{}'
                    )
                """)
                
                # Create system_metrics table for monitoring
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS system_metrics (
                        metric_id UUID PRIMARY KEY,
                        metric_name VARCHAR(100) NOT NULL,
                        metric_value NUMERIC,
                        metric_data JSONB,
                        recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        category VARCHAR(50)
                    )
                """)
                
                # Create indexes for better performance
                cur.execute("CREATE INDEX IF NOT EXISTS idx_query_history_user_id ON query_history(user_id)")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_query_history_session_id ON query_history(session_id)")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_query_history_created_at ON query_history(created_at)")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_saved_analyses_user_id ON saved_analyses(user_id)")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_user_sessions_user_id ON user_sessions(user_id)")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_system_metrics_name_time ON system_metrics(metric_name, recorded_at)")
                
                conn.commit()
                self.logger.info("Database tables initialized successfully")
                
        except Exception as e:
            self.logger.error(f"Database initialization error: {str(e)}")
            raise

class UserManager:
    """Manages user accounts and sessions"""
    
    def __init__(self, db_manager):
        self.db = db_manager
        self.logger = logging.getLogger(__name__)
    
    def get_or_create_user(self, session_id, username=None, email=None):
        """Get existing user or create new anonymous user"""
        try:
            conn = self.db._get_connection()
            with conn.cursor() as cur:
                # First try to find user by session
                if username:
                    cur.execute(
                        "SELECT * FROM users WHERE username = %s",
                        (username,)
                    )
                    user = cur.fetchone()
                    if user:
                        return dict(user)
                
                # Create new user
                user_data = {
                    'user_id': str(uuid.uuid4()),
                    'username': username or f"user_{session_id[:8]}",
                    'email': email,
                    'session_data': json.dumps({'session_id': session_id})
                }
                
                cur.execute("""
                    INSERT INTO users (user_id, username, email, session_data)
                    VALUES (%(user_id)s, %(username)s, %(email)s, %(session_data)s)
                    ON CONFLICT (username) DO UPDATE SET
                        last_active = CURRENT_TIMESTAMP,
                        session_data = %(session_data)s
                    RETURNING *
                """, user_data)
                
                user = cur.fetchone()
                conn.commit()
                
                self.logger.info(f"Created/updated user: {user['username']}")
                return dict(user)
                
        except Exception as e:
            self.logger.error(f"Error managing user: {str(e)}")
            return None
    
    def create_session(self, user_id, session_id, ip_address=None, user_agent=None):
        """Create new user session"""
        try:
            conn = self.db._get_connection()
            with conn.cursor() as cur:
                session_data = {
                    'session_id': session_id,
                    'user_id': str(user_id),
                    'ip_address': ip_address,
                    'user_agent': user_agent,
                    'session_data': json.dumps({
                        'preferences': {},
                        'current_analysis': None
                    })
                }
                
                cur.execute("""
                    INSERT INTO user_sessions (session_id, user_id, ip_address, user_agent, session_data)
                    VALUES (%(session_id)s, %(user_id)s, %(ip_address)s, %(user_agent)s, %(session_data)s)
                    ON CONFLICT (session_id) DO UPDATE SET
                        last_activity = CURRENT_TIMESTAMP,
                        is_active = TRUE
                    RETURNING *
                """, session_data)
                
                session = cur.fetchone()
                conn.commit()
                
                return dict(session) if session else None
                
        except Exception as e:
            self.logger.error(f"Error creating session: {str(e)}")
            return None
    
    def update_user_preferences(self, user_id, preferences):
        """Update user preferences"""
        try:
            conn = self.db._get_connection()
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE users SET 
                        preferences = %s,
                        last_active = CURRENT_TIMESTAMP
                    WHERE user_id = %s
                    RETURNING *
                """, (Json(preferences), user_id))
                
                user = cur.fetchone()
                conn.commit()
                
                return dict(user) if user else None
                
        except Exception as e:
            self.logger.error(f"Error updating user preferences: {str(e)}")
            return None

class QueryHistoryManager:
    """Manages query history and analytics"""
    
    def __init__(self, db_manager):
        self.db = db_manager
        self.logger = logging.getLogger(__name__)
    
    def save_query(self, user_id, session_id, query_text, query_type=None, 
                   response_data=None, analysis_results=None, execution_time=None):
        """Save query and its results to history"""
        try:
            conn = self.db._get_connection()
            with conn.cursor() as cur:
                # Generate query hash for deduplication
                query_hash = hashlib.md5(query_text.encode()).hexdigest()
                
                query_data = {
                    'query_id': str(uuid.uuid4()),
                    'user_id': user_id,
                    'session_id': session_id,
                    'query_text': query_text,
                    'query_type': query_type or 'general',
                    'response_data': Json(response_data) if response_data else None,
                    'analysis_results': Json(analysis_results) if analysis_results else None,
                    'execution_time': execution_time,
                    'query_hash': query_hash
                }
                
                cur.execute("""
                    INSERT INTO query_history 
                    (query_id, user_id, session_id, query_text, query_type, response_data, 
                     analysis_results, execution_time, query_hash)
                    VALUES (%(query_id)s, %(user_id)s, %(session_id)s, %(query_text)s, %(query_type)s,
                            %(response_data)s, %(analysis_results)s, %(execution_time)s, %(query_hash)s)
                    RETURNING *
                """, query_data)
                
                query_record = cur.fetchone()
                conn.commit()
                
                self.logger.info(f"Saved query to history: {query_record['query_id']}")
                return dict(query_record) if query_record else None
                
        except Exception as e:
            self.logger.error(f"Error saving query: {str(e)}")
            return None
    
    def get_user_query_history(self, user_id, limit=50, query_type=None):
        """Get user's query history"""
        try:
            conn = self.db._get_connection()
            with conn.cursor() as cur:
                if query_type:
                    cur.execute("""
                        SELECT * FROM query_history 
                        WHERE user_id = %s AND query_type = %s
                        ORDER BY created_at DESC 
                        LIMIT %s
                    """, (user_id, query_type, limit))
                else:
                    cur.execute("""
                        SELECT * FROM query_history 
                        WHERE user_id = %s
                        ORDER BY created_at DESC 
                        LIMIT %s
                    """, (user_id, limit))
                
                history = cur.fetchall()
                return [dict(record) for record in history]
                
        except Exception as e:
            self.logger.error(f"Error getting query history: {str(e)}")
            return []
    
    def get_query_analytics(self, user_id):
        """Get analytics about user's queries"""
        try:
            conn = self.db._get_connection()
            with conn.cursor() as cur:
                # Query statistics
                cur.execute("""
                    SELECT 
                        COUNT(*) as total_queries,
                        COUNT(DISTINCT query_type) as unique_query_types,
                        AVG(execution_time) as avg_execution_time,
                        MIN(created_at) as first_query,
                        MAX(created_at) as last_query,
                        query_type,
                        COUNT(*) as type_count
                    FROM query_history 
                    WHERE user_id = %s
                    GROUP BY query_type
                    ORDER BY type_count DESC
                """, (user_id,))
                
                analytics = cur.fetchall()
                
                # Recent activity
                cur.execute("""
                    SELECT DATE(created_at) as query_date, COUNT(*) as daily_count
                    FROM query_history 
                    WHERE user_id = %s AND created_at >= NOW() - INTERVAL '30 days'
                    GROUP BY DATE(created_at)
                    ORDER BY query_date DESC
                """, (user_id,))
                
                daily_activity = cur.fetchall()
                
                return {
                    'query_type_breakdown': [dict(record) for record in analytics],
                    'daily_activity': [dict(record) for record in daily_activity]
                }
                
        except Exception as e:
            self.logger.error(f"Error getting query analytics: {str(e)}")
            return {}

class SavedAnalysisManager:
    """Manages saved analyses and bookmarks"""
    
    def __init__(self, db_manager):
        self.db = db_manager
        self.logger = logging.getLogger(__name__)
    
    def save_analysis(self, user_id, analysis_name, analysis_type, data_context, 
                     analysis_results, visualization_config=None, tags=None):
        """Save analysis for later retrieval"""
        try:
            conn = self.db._get_connection()
            with conn.cursor() as cur:
                analysis_data = {
                    'analysis_id': str(uuid.uuid4()),
                    'user_id': user_id,
                    'analysis_name': analysis_name,
                    'analysis_type': analysis_type or 'general',
                    'data_context': Json(data_context) if data_context else None,
                    'analysis_results': Json(analysis_results) if analysis_results else None,
                    'visualization_config': Json(visualization_config) if visualization_config else None,
                    'tags': tags or []
                }
                
                cur.execute("""
                    INSERT INTO saved_analyses 
                    (analysis_id, user_id, analysis_name, analysis_type, data_context, 
                     analysis_results, visualization_config, tags)
                    VALUES (%(analysis_id)s, %(user_id)s, %(analysis_name)s, %(analysis_type)s, 
                            %(data_context)s, %(analysis_results)s, %(visualization_config)s, %(tags)s)
                    RETURNING *
                """, analysis_data)
                
                saved_analysis = cur.fetchone()
                conn.commit()
                
                self.logger.info(f"Saved analysis: {saved_analysis['analysis_name']}")
                return dict(saved_analysis) if saved_analysis else None
                
        except Exception as e:
            self.logger.error(f"Error saving analysis: {str(e)}")
            return None
    
    def get_user_saved_analyses(self, user_id, limit=20):
        """Get user's saved analyses"""
        try:
            conn = self.db._get_connection()
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT analysis_id, analysis_name, analysis_type, created_at, 
                           updated_at, is_favorite, tags
                    FROM saved_analyses 
                    WHERE user_id = %s
                    ORDER BY updated_at DESC 
                    LIMIT %s
                """, (user_id, limit))
                
                analyses = cur.fetchall()
                return [dict(record) for record in analyses]
                
        except Exception as e:
            self.logger.error(f"Error getting saved analyses: {str(e)}")
            return []
    
    def get_saved_analysis(self, analysis_id, user_id):
        """Get specific saved analysis"""
        try:
            conn = self.db._get_connection()
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT * FROM saved_analyses 
                    WHERE analysis_id = %s AND user_id = %s
                """, (analysis_id, user_id))
                
                analysis = cur.fetchone()
                return dict(analysis) if analysis else None
                
        except Exception as e:
            self.logger.error(f"Error getting saved analysis: {str(e)}")
            return None

class SystemMetricsManager:
    """Manages system performance and usage metrics"""
    
    def __init__(self, db_manager):
        self.db = db_manager
        self.logger = logging.getLogger(__name__)
    
    def record_metric(self, metric_name, metric_value=None, metric_data=None, category=None):
        """Record a system metric"""
        try:
            conn = self.db._get_connection()
            with conn.cursor() as cur:
                metric_id = str(uuid.uuid4())
                cur.execute("""
                    INSERT INTO system_metrics (metric_id, metric_name, metric_value, metric_data, category)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING *
                """, (metric_id, metric_name, metric_value, Json(metric_data) if metric_data else None, category))
                
                metric = cur.fetchone()
                conn.commit()
                
                return dict(metric) if metric else None
                
        except Exception as e:
            self.logger.error(f"Error recording metric: {str(e)}")
            return None
    
    def get_system_metrics(self, metric_name=None, hours=24):
        """Get system metrics for monitoring"""
        try:
            conn = self.db._get_connection()
            with conn.cursor() as cur:
                if metric_name:
                    cur.execute("""
                        SELECT * FROM system_metrics 
                        WHERE metric_name = %s AND recorded_at >= NOW() - INTERVAL '%s hours'
                        ORDER BY recorded_at DESC
                    """, (metric_name, hours))
                else:
                    cur.execute("""
                        SELECT metric_name, AVG(metric_value) as avg_value, COUNT(*) as count
                        FROM system_metrics 
                        WHERE recorded_at >= NOW() - INTERVAL '%s hours'
                        GROUP BY metric_name
                        ORDER BY count DESC
                    """, (hours,))
                
                metrics = cur.fetchall()
                return [dict(record) for record in metrics]
                
        except Exception as e:
            self.logger.error(f"Error getting system metrics: {str(e)}")
            return []