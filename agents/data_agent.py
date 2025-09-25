import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging

class DataAgent:
    """
    Data Agent responsible for loading, cleaning, and processing energy data.
    Handles structured data from CSV files and provides data summaries.
    """
    
    def __init__(self, data_manager):
        self.data_manager = data_manager
        self.consumption_data = None
        self.outage_data = None
        self.logger = logging.getLogger(__name__)
    
    def load_data(self):
        """Load and validate all data sources"""
        try:
            self.consumption_data = self.data_manager.load_consumption_data()
            self.outage_data = self.data_manager.load_outage_data()
            
            # Validate data
            self._validate_data()
            
            self.logger.info("Data loaded successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error loading data: {str(e)}")
            return False
    
    def _validate_data(self):
        """Validate loaded data for completeness and consistency"""
        if self.consumption_data is not None:
            # Check for missing timestamps
            if self.consumption_data['timestamp'].isnull().any():
                self.logger.warning("Found missing timestamps in consumption data")
            
            # Check for negative values
            if (self.consumption_data['demand_mw'] < 0).any():
                self.logger.warning("Found negative demand values")
        
        if self.outage_data is not None:
            # Check for required columns
            required_cols = ['timestamp', 'region', 'cause', 'duration_hours']
            missing_cols = [col for col in required_cols if col not in self.outage_data.columns]
            if missing_cols:
                self.logger.warning(f"Missing columns in outage data: {missing_cols}")
    
    def process_query(self, query):
        """Process user query and return relevant data context"""
        query_lower = query.lower()
        context = {
            'query': query,
            'data_available': True,
            'consumption_summary': {},
            'outage_summary': {},
            'time_range': None
        }
        
        try:
            # Determine time range from query
            time_range = self._extract_time_range(query_lower)
            context['time_range'] = time_range
            
            # Filter data based on time range
            filtered_consumption = self._filter_by_time(self.consumption_data, time_range)
            filtered_outages = self._filter_by_time(self.outage_data, time_range)
            
            # Generate consumption summary
            if filtered_consumption is not None and not filtered_consumption.empty:
                context['consumption_summary'] = {
                    'peak_demand': filtered_consumption['demand_mw'].max(),
                    'avg_demand': filtered_consumption['demand_mw'].mean(),
                    'min_demand': filtered_consumption['demand_mw'].min(),
                    'total_generation': filtered_consumption['generation_mw'].sum() if 'generation_mw' in filtered_consumption.columns else None,
                    'record_count': len(filtered_consumption),
                    'date_range': {
                        'start': filtered_consumption['timestamp'].min(),
                        'end': filtered_consumption['timestamp'].max()
                    }
                }
                
                # Peak demand details
                peak_idx = filtered_consumption['demand_mw'].idxmax()
                context['consumption_summary']['peak_details'] = {
                    'timestamp': filtered_consumption.loc[peak_idx, 'timestamp'],
                    'region': filtered_consumption.loc[peak_idx, 'region'] if 'region' in filtered_consumption.columns else None
                }
            
            # Generate outage summary
            if filtered_outages is not None and not filtered_outages.empty:
                context['outage_summary'] = {
                    'total_outages': len(filtered_outages),
                    'avg_duration': filtered_outages['duration_hours'].mean(),
                    'total_downtime': filtered_outages['duration_hours'].sum(),
                    'top_causes': filtered_outages['cause'].value_counts().head(3).to_dict(),
                    'regions_affected': filtered_outages['region'].nunique(),
                    'most_affected_region': filtered_outages['region'].mode().iloc[0] if not filtered_outages.empty else None
                }
            
            # Store filtered data for analysis agent
            context['filtered_consumption'] = filtered_consumption
            context['filtered_outages'] = filtered_outages
            
        except Exception as e:
            self.logger.error(f"Error processing query: {str(e)}")
            context['data_available'] = False
            context['error'] = str(e)
        
        return context
    
    def _extract_time_range(self, query):
        """Extract time range from natural language query"""
        now = datetime.now()
        
        # Define time range mappings
        if any(word in query for word in ['last week', 'past week']):
            return {
                'start': now - timedelta(days=7),
                'end': now,
                'description': 'last week'
            }
        elif any(word in query for word in ['last month', 'past month']):
            return {
                'start': now - timedelta(days=30),
                'end': now,
                'description': 'last month'
            }
        elif any(word in query for word in ['yesterday']):
            return {
                'start': now - timedelta(days=1),
                'end': now,
                'description': 'yesterday'
            }
        elif 'july 2025' in query:
            return {
                'start': datetime(2025, 7, 1),
                'end': datetime(2025, 7, 31),
                'description': 'July 2025'
            }
        elif any(word in query for word in ['today']):
            return {
                'start': now.replace(hour=0, minute=0, second=0),
                'end': now,
                'description': 'today'
            }
        else:
            # Default to last 30 days
            return {
                'start': now - timedelta(days=30),
                'end': now,
                'description': 'last 30 days'
            }
    
    def _filter_by_time(self, data, time_range):
        """Filter dataframe by time range"""
        if data is None or time_range is None:
            return data
        
        try:
            # Ensure timestamp column is datetime
            if 'timestamp' in data.columns:
                data['timestamp'] = pd.to_datetime(data['timestamp'])
                
                # Filter by time range
                mask = (data['timestamp'] >= time_range['start']) & (data['timestamp'] <= time_range['end'])
                return data[mask].copy()
        except Exception as e:
            self.logger.error(f"Error filtering by time: {str(e)}")
        
        return data
    
    def get_data_summary(self):
        """Get overall data summary for system status"""
        summary = {
            'consumption_data': {
                'loaded': self.consumption_data is not None,
                'records': len(self.consumption_data) if self.consumption_data is not None else 0
            },
            'outage_data': {
                'loaded': self.outage_data is not None,
                'records': len(self.outage_data) if self.outage_data is not None else 0
            }
        }
        
        if self.consumption_data is not None and not self.consumption_data.empty:
            summary['consumption_data'].update({
                'date_range': f"{self.consumption_data['timestamp'].min()} to {self.consumption_data['timestamp'].max()}",
                'peak_demand': self.consumption_data['demand_mw'].max()
            })
        
        if self.outage_data is not None and not self.outage_data.empty:
            summary['outage_data'].update({
                'total_outages': len(self.outage_data),
                'avg_duration_hours': self.outage_data['duration_hours'].mean()
            })
        
        return summary
    
    def get_aggregated_data(self, time_period='hourly', metric='demand'):
        """Get aggregated data for analysis"""
        if self.consumption_data is None:
            return None
        
        try:
            # Set timestamp as index
            df = self.consumption_data.copy()
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df.set_index('timestamp', inplace=True)
            
            # Aggregate by specified period
            if time_period == 'hourly':
                aggregated = df.resample('H')[f'{metric}_mw'].agg(['mean', 'max', 'min'])
            elif time_period == 'daily':
                aggregated = df.resample('D')[f'{metric}_mw'].agg(['mean', 'max', 'min'])
            elif time_period == 'weekly':
                aggregated = df.resample('W')[f'{metric}_mw'].agg(['mean', 'max', 'min'])
            else:
                aggregated = df.resample('D')[f'{metric}_mw'].agg(['mean', 'max', 'min'])
            
            return aggregated.reset_index()
            
        except Exception as e:
            self.logger.error(f"Error aggregating data: {str(e)}")
            return None
