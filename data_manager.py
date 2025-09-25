import pandas as pd
import os
import logging
from pathlib import Path

class DataManager:
    """
    Data Manager responsible for loading, storing, and managing
    structured energy data from CSV files and databases.
    """
    
    def __init__(self, data_dir="data"):
        self.data_dir = Path(data_dir)
        self.consumption_data = None
        self.outage_data = None
        self.logger = logging.getLogger(__name__)
        
        # Ensure data directory exists
        self.data_dir.mkdir(exist_ok=True)
    
    def load_consumption_data(self):
        """Load energy consumption data from CSV file"""
        consumption_file = self.data_dir / "consumption_logs.csv"
        
        if not consumption_file.exists():
            self.logger.warning(f"Consumption data file not found: {consumption_file}")
            return pd.DataFrame()
        
        try:
            df = pd.read_csv(consumption_file)
            
            # Validate required columns
            required_cols = ['timestamp', 'demand_mw']
            missing_cols = [col for col in required_cols if col not in df.columns]
            
            if missing_cols:
                self.logger.error(f"Missing required columns in consumption data: {missing_cols}")
                return pd.DataFrame()
            
            # Convert timestamp to datetime
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Sort by timestamp
            df = df.sort_values('timestamp')
            
            # Basic data validation
            df = df.dropna(subset=['timestamp', 'demand_mw'])
            df = df[df['demand_mw'] >= 0]  # Remove negative demand values
            
            self.consumption_data = df
            self.logger.info(f"Loaded {len(df)} consumption records")
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error loading consumption data: {str(e)}")
            return pd.DataFrame()
    
    def load_outage_data(self):
        """Load outage event data from CSV file"""
        outage_file = self.data_dir / "outage_events.csv"
        
        if not outage_file.exists():
            self.logger.warning(f"Outage data file not found: {outage_file}")
            return pd.DataFrame()
        
        try:
            df = pd.read_csv(outage_file)
            
            # Validate required columns
            required_cols = ['timestamp', 'region', 'cause', 'duration_hours']
            missing_cols = [col for col in required_cols if col not in df.columns]
            
            if missing_cols:
                self.logger.error(f"Missing required columns in outage data: {missing_cols}")
                return pd.DataFrame()
            
            # Convert timestamp to datetime
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Sort by timestamp
            df = df.sort_values('timestamp')
            
            # Basic data validation
            df = df.dropna(subset=['timestamp', 'duration_hours'])
            df = df[df['duration_hours'] >= 0]  # Remove negative durations
            
            self.outage_data = df
            self.logger.info(f"Loaded {len(df)} outage records")
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error loading outage data: {str(e)}")
            return pd.DataFrame()
    
    def get_consumption_data(self, start_date=None, end_date=None, region=None):
        """Get consumption data with optional filtering"""
        if self.consumption_data is None:
            self.load_consumption_data()
        
        if self.consumption_data is None:
            return pd.DataFrame()
            
        df = self.consumption_data.copy()
        
        # Apply filters if specified
        if start_date:
            df = df[df['timestamp'] >= pd.to_datetime(start_date)]
        
        if end_date:
            df = df[df['timestamp'] <= pd.to_datetime(end_date)]
        
        if region and 'region' in df.columns:
            df = df[df['region'] == region]
        
        return df
    
    def get_outage_data(self, start_date=None, end_date=None, region=None):
        """Get outage data with optional filtering"""
        if self.outage_data is None:
            self.load_outage_data()
            
        if self.outage_data is None:
            return pd.DataFrame()
        
        df = self.outage_data.copy()
        
        # Apply filters if specified
        if start_date:
            df = df[df['timestamp'] >= pd.to_datetime(start_date)]
        
        if end_date:
            df = df[df['timestamp'] <= pd.to_datetime(end_date)]
        
        if region:
            df = df[df['region'] == region]
        
        return df
    
    def get_data_summary(self):
        """Get summary statistics for all loaded data"""
        summary = {}
        
        if self.consumption_data is not None and not self.consumption_data.empty:
            summary['consumption'] = {
                'total_records': len(self.consumption_data),
                'date_range': {
                    'start': self.consumption_data['timestamp'].min(),
                    'end': self.consumption_data['timestamp'].max()
                },
                'demand_stats': {
                    'min': self.consumption_data['demand_mw'].min(),
                    'max': self.consumption_data['demand_mw'].max(),
                    'mean': self.consumption_data['demand_mw'].mean(),
                    'std': self.consumption_data['demand_mw'].std()
                }
            }
            
            if 'region' in self.consumption_data.columns:
                summary['consumption']['regions'] = self.consumption_data['region'].nunique()
        
        if self.outage_data is not None and not self.outage_data.empty:
            summary['outages'] = {
                'total_events': len(self.outage_data),
                'date_range': {
                    'start': self.outage_data['timestamp'].min(),
                    'end': self.outage_data['timestamp'].max()
                },
                'duration_stats': {
                    'min': self.outage_data['duration_hours'].min(),
                    'max': self.outage_data['duration_hours'].max(),
                    'mean': self.outage_data['duration_hours'].mean(),
                    'total': self.outage_data['duration_hours'].sum()
                },
                'regions': self.outage_data['region'].nunique(),
                'causes': self.outage_data['cause'].nunique(),
                'top_causes': self.outage_data['cause'].value_counts().head(3).to_dict()
            }
        
        return summary
    
    def save_data(self, dataframe, filename, data_type='consumption'):
        """Save processed data back to CSV"""
        try:
            filepath = self.data_dir / filename
            dataframe.to_csv(filepath, index=False)
            self.logger.info(f"Saved {data_type} data to {filepath}")
            return True
        except Exception as e:
            self.logger.error(f"Error saving {data_type} data: {str(e)}")
            return False
    
    def validate_data_quality(self):
        """Validate data quality and return quality report"""
        quality_report = {
            'consumption_data': {},
            'outage_data': {},
            'overall_quality': 'Good'
        }
        
        # Check consumption data quality
        if self.consumption_data is not None:
            df = self.consumption_data
            quality_report['consumption_data'] = {
                'total_records': len(df),
                'missing_timestamps': df['timestamp'].isnull().sum(),
                'missing_demand': df['demand_mw'].isnull().sum(),
                'negative_demand': (df['demand_mw'] < 0).sum(),
                'duplicate_timestamps': df['timestamp'].duplicated().sum(),
                'data_completeness': (1 - df.isnull().sum().sum() / (len(df) * len(df.columns))) * 100
            }
        
        # Check outage data quality
        if self.outage_data is not None:
            df = self.outage_data
            quality_report['outage_data'] = {
                'total_records': len(df),
                'missing_timestamps': df['timestamp'].isnull().sum(),
                'missing_duration': df['duration_hours'].isnull().sum(),
                'negative_duration': (df['duration_hours'] < 0).sum(),
                'missing_regions': df['region'].isnull().sum(),
                'missing_causes': df['cause'].isnull().sum(),
                'data_completeness': (1 - df.isnull().sum().sum() / (len(df) * len(df.columns))) * 100
            }
        
        # Determine overall quality
        issues = 0
        for data_type in ['consumption_data', 'outage_data']:
            if data_type in quality_report:
                data_quality = quality_report[data_type]
                if data_quality.get('data_completeness', 100) < 95:
                    issues += 1
                if data_quality.get('missing_timestamps', 0) > 0:
                    issues += 1
                if data_quality.get('duplicate_timestamps', 0) > 0:
                    issues += 1
        
        if issues > 2:
            quality_report['overall_quality'] = 'Poor'
        elif issues > 0:
            quality_report['overall_quality'] = 'Fair'
        
        return quality_report
    
    def export_data_for_analysis(self, analysis_type='comprehensive'):
        """Export processed data in format suitable for analysis"""
        export_data = {}
        
        if self.consumption_data is not None:
            df = self.consumption_data.copy()
            
            # Add derived features for analysis
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.dayofweek
            df['month'] = df['timestamp'].dt.month
            df['is_weekend'] = df['day_of_week'].isin([5, 6])
            
            # Add rolling averages
            df['demand_24h_avg'] = df['demand_mw'].rolling(window=24, min_periods=1).mean()
            df['demand_7d_avg'] = df['demand_mw'].rolling(window=168, min_periods=1).mean()
            
            export_data['consumption'] = df
        
        if self.outage_data is not None:
            df = self.outage_data.copy()
            
            # Add derived features
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.dayofweek
            df['month'] = df['timestamp'].dt.month
            df['is_weekend'] = df['day_of_week'].isin([5, 6])
            
            export_data['outages'] = df
        
        return export_data
