"""
Advanced Analytics Module for Energy Management System
Provides temperature analysis, prediction, and anomaly detection capabilities
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error
from scipy import stats
import logging

class TemperatureAnalyzer:
    """Advanced temperature pattern analysis and prediction"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.scaler = StandardScaler()
        self.prediction_model = LinearRegression()
        
    def analyze_temperature_patterns(self, consumption_data):
        """Comprehensive temperature pattern analysis"""
        if consumption_data.empty or 'temperature_f' not in consumption_data.columns:
            return {}
            
        try:
            df = consumption_data.copy()
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.dayofweek
            df['month'] = df['timestamp'].dt.month
            df['season'] = df['month'].apply(self._get_season)
            
            analysis = {
                'temperature_stats': self._calculate_temperature_stats(df),
                'seasonal_patterns': self._analyze_seasonal_patterns(df),
                'hourly_patterns': self._analyze_hourly_patterns(df),
                'demand_temperature_correlation': self._analyze_demand_correlation(df),
                'extreme_weather_impact': self._analyze_extreme_weather(df),
                'predictions': self._predict_temperature_demand(df)
            }
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Error in temperature analysis: {str(e)}")
            return {}
    
    def _get_season(self, month):
        """Map month to season"""
        if month in [12, 1, 2]:
            return 'Winter'
        elif month in [3, 4, 5]:
            return 'Spring'
        elif month in [6, 7, 8]:
            return 'Summer'
        else:
            return 'Fall'
    
    def _calculate_temperature_stats(self, df):
        """Calculate comprehensive temperature statistics"""
        temp_series = df['temperature_f']
        
        stats = {
            'mean': temp_series.mean(),
            'median': temp_series.median(),
            'std': temp_series.std(),
            'min': temp_series.min(),
            'max': temp_series.max(),
            'range': temp_series.max() - temp_series.min(),
            'q25': temp_series.quantile(0.25),
            'q75': temp_series.quantile(0.75),
            'extreme_hot_days': len(df[df['temperature_f'] > 90]),
            'extreme_cold_days': len(df[df['temperature_f'] < 32]),
            'comfortable_days': len(df[(df['temperature_f'] >= 65) & (df['temperature_f'] <= 75)])
        }
        
        return stats
    
    def _analyze_seasonal_patterns(self, df):
        """Analyze temperature and demand patterns by season"""
        seasonal_analysis = {}
        
        for season in ['Winter', 'Spring', 'Summer', 'Fall']:
            season_data = df[df['season'] == season]
            if not season_data.empty:
                seasonal_analysis[season] = {
                    'avg_temperature': season_data['temperature_f'].mean(),
                    'avg_demand': season_data['demand_mw'].mean(),
                    'peak_demand': season_data['demand_mw'].max(),
                    'temperature_range': {
                        'min': season_data['temperature_f'].min(),
                        'max': season_data['temperature_f'].max()
                    },
                    'demand_volatility': season_data['demand_mw'].std()
                }
        
        return seasonal_analysis
    
    def _analyze_hourly_patterns(self, df):
        """Analyze temperature and demand patterns by hour"""
        hourly_patterns = {}
        
        for hour in range(24):
            hour_data = df[df['hour'] == hour]
            if not hour_data.empty:
                hourly_patterns[hour] = {
                    'avg_temperature': hour_data['temperature_f'].mean(),
                    'avg_demand': hour_data['demand_mw'].mean(),
                    'temperature_volatility': hour_data['temperature_f'].std(),
                    'demand_volatility': hour_data['demand_mw'].std()
                }
        
        return hourly_patterns
    
    def _analyze_demand_correlation(self, df):
        """Analyze correlation between temperature and energy demand"""
        try:
            # Basic correlation
            basic_correlation = df['temperature_f'].corr(df['demand_mw'])
            
            # Temperature bins for detailed analysis
            df['temp_bin'] = pd.cut(df['temperature_f'], bins=10, labels=False)
            temp_bin_analysis = df.groupby('temp_bin').agg({
                'temperature_f': 'mean',
                'demand_mw': 'mean'
            }).reset_index()
            
            # Cooling and heating degree days
            df['cooling_degree_days'] = np.maximum(df['temperature_f'] - 65, 0)
            df['heating_degree_days'] = np.maximum(65 - df['temperature_f'], 0)
            
            cooling_correlation = df['cooling_degree_days'].corr(df['demand_mw'])
            heating_correlation = df['heating_degree_days'].corr(df['demand_mw'])
            
            # Non-linear relationship analysis
            temp_squared = df['temperature_f'] ** 2
            nonlinear_correlation = temp_squared.corr(df['demand_mw'])
            
            return {
                'linear_correlation': basic_correlation,
                'cooling_correlation': cooling_correlation,
                'heating_correlation': heating_correlation,
                'nonlinear_correlation': nonlinear_correlation,
                'temp_bin_analysis': temp_bin_analysis.to_dict('records'),
                'correlation_strength': self._interpret_correlation(basic_correlation)
            }
            
        except Exception as e:
            self.logger.error(f"Error in correlation analysis: {str(e)}")
            return {}
    
    def _analyze_extreme_weather(self, df):
        """Analyze impact of extreme weather events on demand"""
        try:
            # Define extreme weather thresholds
            hot_threshold = df['temperature_f'].quantile(0.95)
            cold_threshold = df['temperature_f'].quantile(0.05)
            
            extreme_hot = df[df['temperature_f'] >= hot_threshold]
            extreme_cold = df[df['temperature_f'] <= cold_threshold]
            normal_weather = df[(df['temperature_f'] > cold_threshold) & 
                              (df['temperature_f'] < hot_threshold)]
            
            analysis = {
                'extreme_hot_impact': {
                    'avg_demand': extreme_hot['demand_mw'].mean() if not extreme_hot.empty else 0,
                    'peak_demand': extreme_hot['demand_mw'].max() if not extreme_hot.empty else 0,
                    'events_count': len(extreme_hot),
                    'demand_increase_vs_normal': 0
                },
                'extreme_cold_impact': {
                    'avg_demand': extreme_cold['demand_mw'].mean() if not extreme_cold.empty else 0,
                    'peak_demand': extreme_cold['demand_mw'].max() if not extreme_cold.empty else 0,
                    'events_count': len(extreme_cold),
                    'demand_increase_vs_normal': 0
                },
                'normal_weather_baseline': {
                    'avg_demand': normal_weather['demand_mw'].mean() if not normal_weather.empty else 0,
                    'peak_demand': normal_weather['demand_mw'].max() if not normal_weather.empty else 0
                }
            }
            
            # Calculate demand increases
            if analysis['normal_weather_baseline']['avg_demand'] > 0:
                analysis['extreme_hot_impact']['demand_increase_vs_normal'] = (
                    (analysis['extreme_hot_impact']['avg_demand'] - 
                     analysis['normal_weather_baseline']['avg_demand']) /
                    analysis['normal_weather_baseline']['avg_demand'] * 100
                )
                
                analysis['extreme_cold_impact']['demand_increase_vs_normal'] = (
                    (analysis['extreme_cold_impact']['avg_demand'] - 
                     analysis['normal_weather_baseline']['avg_demand']) /
                    analysis['normal_weather_baseline']['avg_demand'] * 100
                )
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Error in extreme weather analysis: {str(e)}")
            return {}
    
    def _predict_temperature_demand(self, df):
        """Predict energy demand based on temperature patterns"""
        try:
            if len(df) < 50:  # Need sufficient data for prediction
                return {}
            
            # Prepare features
            features = ['temperature_f', 'hour', 'day_of_week', 'month']
            X = df[features].copy()
            y = df['demand_mw'].copy()
            
            # Add derived features
            X['temp_squared'] = X['temperature_f'] ** 2
            X['cooling_degree_days'] = np.maximum(X['temperature_f'] - 65, 0)
            X['heating_degree_days'] = np.maximum(65 - X['temperature_f'], 0)
            X['is_weekend'] = X['day_of_week'].isin([5, 6]).astype(int)
            X['is_summer'] = X['month'].isin([6, 7, 8]).astype(int)
            X['is_winter'] = X['month'].isin([12, 1, 2]).astype(int)
            
            # Split data for validation
            split_idx = int(len(X) * 0.8)
            X_train, X_test = X[:split_idx], X[split_idx:]
            y_train, y_test = y[:split_idx], y[split_idx:]
            
            # Scale features
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # Train model
            self.prediction_model.fit(X_train_scaled, y_train)
            
            # Make predictions
            y_pred = self.prediction_model.predict(X_test_scaled)
            
            # Calculate metrics
            mae = mean_absolute_error(y_test, y_pred)
            rmse = np.sqrt(mean_squared_error(y_test, y_pred))
            r2_score = self.prediction_model.score(X_test_scaled, y_test)
            
            # Feature importance (coefficients)
            feature_names = ['temperature', 'hour', 'day_of_week', 'month', 
                           'temp_squared', 'cooling_dd', 'heating_dd', 
                           'is_weekend', 'is_summer', 'is_winter']
            
            feature_importance = dict(zip(feature_names, 
                                        abs(self.prediction_model.coef_)))
            
            # Generate future predictions for different temperature scenarios
            future_scenarios = self._generate_temperature_scenarios(df)
            
            return {
                'model_performance': {
                    'mae': mae,
                    'rmse': rmse,
                    'r2_score': r2_score,
                    'accuracy': 'Good' if r2_score > 0.7 else 'Moderate' if r2_score > 0.4 else 'Poor'
                },
                'feature_importance': feature_importance,
                'future_scenarios': future_scenarios,
                'prediction_ready': True
            }
            
        except Exception as e:
            self.logger.error(f"Error in prediction model: {str(e)}")
            return {'prediction_ready': False, 'error': str(e)}
    
    def _generate_temperature_scenarios(self, df):
        """Generate demand predictions for different temperature scenarios"""
        try:
            # Get typical values for other features
            typical_hour = 14  # 2 PM peak hour
            typical_day = 2    # Wednesday
            typical_month = 7  # July
            
            scenarios = {}
            temperatures = [32, 50, 65, 75, 85, 95, 105]  # Various temperature scenarios
            
            for temp in temperatures:
                # Create scenario data
                scenario_data = pd.DataFrame({
                    'temperature_f': [temp],
                    'hour': [typical_hour],
                    'day_of_week': [typical_day],
                    'month': [typical_month],
                })
                
                # Add derived features
                scenario_data['temp_squared'] = scenario_data['temperature_f'] ** 2
                scenario_data['cooling_degree_days'] = np.maximum(scenario_data['temperature_f'] - 65, 0)
                scenario_data['heating_degree_days'] = np.maximum(65 - scenario_data['temperature_f'], 0)
                scenario_data['is_weekend'] = scenario_data['day_of_week'].isin([5, 6]).astype(int)
                scenario_data['is_summer'] = scenario_data['month'].isin([6, 7, 8]).astype(int)
                scenario_data['is_winter'] = scenario_data['month'].isin([12, 1, 2]).astype(int)
                
                # Make prediction
                scaled_data = self.scaler.transform(scenario_data)
                predicted_demand = self.prediction_model.predict(scaled_data)[0]
                
                scenarios[f'{temp}°F'] = {
                    'temperature': temp,
                    'predicted_demand': predicted_demand,
                    'scenario_type': self._classify_temperature(temp)
                }
            
            return scenarios
            
        except Exception as e:
            self.logger.error(f"Error generating scenarios: {str(e)}")
            return {}
    
    def _classify_temperature(self, temp):
        """Classify temperature into scenarios"""
        if temp < 32:
            return 'Extreme Cold'
        elif temp < 50:
            return 'Cold'
        elif temp < 65:
            return 'Cool'
        elif temp < 75:
            return 'Comfortable'
        elif temp < 85:
            return 'Warm'
        elif temp < 95:
            return 'Hot'
        else:
            return 'Extreme Hot'
    
    def _interpret_correlation(self, correlation):
        """Interpret correlation strength"""
        abs_corr = abs(correlation)
        if abs_corr >= 0.8:
            return 'Very Strong'
        elif abs_corr >= 0.6:
            return 'Strong'
        elif abs_corr >= 0.4:
            return 'Moderate'
        elif abs_corr >= 0.2:
            return 'Weak'
        else:
            return 'Very Weak'


class AnomalyDetector:
    """Advanced anomaly detection for energy demand patterns"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.isolation_forest = IsolationForest(contamination=0.1, random_state=42)
        self.scaler = StandardScaler()
        
    def detect_demand_anomalies(self, consumption_data):
        """Detect anomalous patterns in energy demand"""
        if consumption_data.empty:
            return {}
            
        try:
            df = consumption_data.copy()
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.sort_values('timestamp')
            
            # Feature engineering for anomaly detection
            features_df = self._create_anomaly_features(df)
            
            # Multiple anomaly detection methods
            results = {
                'statistical_anomalies': self._statistical_anomaly_detection(df),
                'ml_anomalies': self._ml_anomaly_detection(features_df),
                'time_series_anomalies': self._time_series_anomaly_detection(df),
                'pattern_anomalies': self._pattern_anomaly_detection(df),
                'summary': {}
            }
            
            # Create comprehensive summary
            results['summary'] = self._summarize_anomalies(results)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error in anomaly detection: {str(e)}")
            return {}
    
    def _create_anomaly_features(self, df):
        """Create features for ML-based anomaly detection"""
        features_df = df.copy()
        
        # Time-based features
        features_df['hour'] = features_df['timestamp'].dt.hour
        features_df['day_of_week'] = features_df['timestamp'].dt.dayofweek
        features_df['month'] = features_df['timestamp'].dt.month
        features_df['day_of_year'] = features_df['timestamp'].dt.dayofyear
        features_df['is_weekend'] = features_df['day_of_week'].isin([5, 6]).astype(int)
        
        # Demand-based features
        features_df['demand_lag_1'] = features_df['demand_mw'].shift(1)
        features_df['demand_lag_24'] = features_df['demand_mw'].shift(24)
        features_df['demand_ma_24'] = features_df['demand_mw'].rolling(24).mean()
        features_df['demand_std_24'] = features_df['demand_mw'].rolling(24).std()
        
        # Temperature-based features if available
        if 'temperature_f' in features_df.columns:
            features_df['temp_demand_ratio'] = features_df['temperature_f'] / features_df['demand_mw']
            features_df['temp_deviation'] = abs(features_df['temperature_f'] - features_df['temperature_f'].rolling(24).mean())
        
        # Rate of change features
        features_df['demand_change'] = features_df['demand_mw'].diff()
        features_df['demand_change_rate'] = features_df['demand_change'] / features_df['demand_mw'].shift(1) * 100
        
        return features_df.dropna()
    
    def _statistical_anomaly_detection(self, df):
        """Statistical methods for anomaly detection"""
        anomalies = []
        
        # IQR method
        Q1 = df['demand_mw'].quantile(0.25)
        Q3 = df['demand_mw'].quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 2.0 * IQR  # More sensitive threshold
        upper_bound = Q3 + 2.0 * IQR
        
        iqr_anomalies = df[(df['demand_mw'] < lower_bound) | (df['demand_mw'] > upper_bound)]
        
        # Z-Score method
        z_scores = np.abs(stats.zscore(df['demand_mw']))
        zscore_anomalies = df[z_scores > 2.5]
        
        # Modified Z-Score using median
        median = df['demand_mw'].median()
        mad = np.median(np.abs(df['demand_mw'] - median))
        modified_z_scores = 0.6745 * (df['demand_mw'] - median) / mad
        modified_zscore_anomalies = df[np.abs(modified_z_scores) > 2.5]
        
        return {
            'iqr_anomalies': len(iqr_anomalies),
            'iqr_details': iqr_anomalies[['timestamp', 'demand_mw', 'region']].head(10).to_dict('records'),
            'zscore_anomalies': len(zscore_anomalies),
            'zscore_details': zscore_anomalies[['timestamp', 'demand_mw', 'region']].head(10).to_dict('records'),
            'modified_zscore_anomalies': len(modified_zscore_anomalies),
            'thresholds': {
                'iqr_lower': lower_bound,
                'iqr_upper': upper_bound,
                'zscore_threshold': 2.5
            }
        }
    
    def _ml_anomaly_detection(self, features_df):
        """Machine learning based anomaly detection"""
        try:
            # Select features for ML model
            ml_features = ['demand_mw', 'hour', 'day_of_week', 'month', 'is_weekend']
            
            # Add available lagged features
            available_features = []
            for feature in ['demand_lag_1', 'demand_lag_24', 'demand_ma_24', 'temp_demand_ratio']:
                if feature in features_df.columns:
                    available_features.append(feature)
            
            ml_features.extend(available_features)
            
            # Prepare data
            X = features_df[ml_features].dropna()
            
            if len(X) < 50:
                return {'error': 'Insufficient data for ML anomaly detection'}
            
            # Scale features
            X_scaled = self.scaler.fit_transform(X)
            
            # Fit isolation forest
            anomaly_predictions = self.isolation_forest.fit_predict(X_scaled)
            anomaly_scores = self.isolation_forest.decision_function(X_scaled)
            
            # Get anomalous samples
            anomaly_mask = anomaly_predictions == -1
            anomalous_indices = X.index[anomaly_mask]
            anomalous_data = features_df.loc[anomalous_indices]
            
            return {
                'total_anomalies': len(anomalous_data),
                'anomaly_percentage': (len(anomalous_data) / len(X)) * 100,
                'anomaly_details': anomalous_data[['timestamp', 'demand_mw', 'region']].head(15).to_dict('records'),
                'average_anomaly_score': np.mean(anomaly_scores[anomaly_mask]) if len(anomaly_scores[anomaly_mask]) > 0 else 0,
                'features_used': ml_features
            }
            
        except Exception as e:
            self.logger.error(f"Error in ML anomaly detection: {str(e)}")
            return {'error': str(e)}
    
    def _time_series_anomaly_detection(self, df):
        """Time series specific anomaly detection"""
        try:
            # Sort by timestamp
            df_sorted = df.sort_values('timestamp')
            
            # Calculate moving statistics
            window = min(24, len(df_sorted) // 4)  # Adaptive window size
            df_sorted['moving_avg'] = df_sorted['demand_mw'].rolling(window).mean()
            df_sorted['moving_std'] = df_sorted['demand_mw'].rolling(window).std()
            
            # Detect sudden spikes/drops
            df_sorted['demand_change'] = df_sorted['demand_mw'].diff()
            df_sorted['change_zscore'] = np.abs(stats.zscore(df_sorted['demand_change'].dropna()))
            
            sudden_changes = df_sorted[df_sorted['change_zscore'] > 2.0].dropna()
            
            # Detect trend anomalies
            df_sorted['trend_deviation'] = abs(df_sorted['demand_mw'] - df_sorted['moving_avg'])
            df_sorted['trend_threshold'] = df_sorted['moving_std'] * 2.5
            
            trend_anomalies = df_sorted[
                (df_sorted['trend_deviation'] > df_sorted['trend_threshold']) & 
                (~df_sorted['trend_threshold'].isna())
            ]
            
            return {
                'sudden_changes': len(sudden_changes),
                'sudden_change_details': sudden_changes[['timestamp', 'demand_mw', 'demand_change']].head(10).to_dict('records'),
                'trend_anomalies': len(trend_anomalies),
                'trend_anomaly_details': trend_anomalies[['timestamp', 'demand_mw', 'trend_deviation']].head(10).to_dict('records'),
                'analysis_window': window
            }
            
        except Exception as e:
            self.logger.error(f"Error in time series anomaly detection: {str(e)}")
            return {'error': str(e)}
    
    def _pattern_anomaly_detection(self, df):
        """Detect anomalous patterns in daily/weekly cycles"""
        try:
            df_patterns = df.copy()
            df_patterns['hour'] = df_patterns['timestamp'].dt.hour
            df_patterns['day_of_week'] = df_patterns['timestamp'].dt.day_name()
            
            # Analyze hourly patterns
            hourly_normal = df_patterns.groupby('hour')['demand_mw'].agg(['mean', 'std'])
            
            pattern_anomalies = []
            
            # Check each record against expected hourly pattern
            for _, row in df_patterns.iterrows():
                hour = row['hour']
                demand = row['demand_mw']
                
                expected_mean = hourly_normal.loc[hour, 'mean']
                expected_std = hourly_normal.loc[hour, 'std']
                
                if pd.notna(expected_std) and expected_std > 0:
                    z_score = abs((demand - expected_mean) / expected_std)
                    if z_score > 2.5:
                        pattern_anomalies.append({
                            'timestamp': row['timestamp'],
                            'demand_mw': demand,
                            'expected_demand': expected_mean,
                            'deviation_score': z_score,
                            'pattern_type': 'hourly'
                        })
            
            # Weekly pattern analysis
            weekly_normal = df_patterns.groupby('day_of_week')['demand_mw'].agg(['mean', 'std'])
            
            return {
                'hourly_pattern_anomalies': len([a for a in pattern_anomalies if a['pattern_type'] == 'hourly']),
                'pattern_anomaly_details': sorted(pattern_anomalies, key=lambda x: x['deviation_score'], reverse=True)[:15],
                'hourly_patterns': hourly_normal.to_dict('index'),
                'weekly_patterns': weekly_normal.to_dict('index')
            }
            
        except Exception as e:
            self.logger.error(f"Error in pattern anomaly detection: {str(e)}")
            return {'error': str(e)}
    
    def _summarize_anomalies(self, results):
        """Create comprehensive anomaly summary"""
        total_anomalies = 0
        severity_levels = {'high': 0, 'medium': 0, 'low': 0}
        
        # Count anomalies from different methods
        if 'statistical_anomalies' in results:
            stat_anomalies = results['statistical_anomalies'].get('iqr_anomalies', 0)
            total_anomalies += stat_anomalies
            severity_levels['high'] += stat_anomalies
        
        if 'ml_anomalies' in results and 'total_anomalies' in results['ml_anomalies']:
            ml_anomalies = results['ml_anomalies']['total_anomalies']
            total_anomalies += ml_anomalies
            severity_levels['medium'] += ml_anomalies
        
        if 'time_series_anomalies' in results:
            ts_anomalies = results['time_series_anomalies'].get('sudden_changes', 0)
            total_anomalies += ts_anomalies
            severity_levels['high'] += ts_anomalies
        
        if 'pattern_anomalies' in results:
            pattern_anomalies = results['pattern_anomalies'].get('hourly_pattern_anomalies', 0)
            total_anomalies += pattern_anomalies
            severity_levels['low'] += pattern_anomalies
        
        # Determine overall anomaly level
        if total_anomalies > 100:
            anomaly_level = 'High'
        elif total_anomalies > 20:
            anomaly_level = 'Medium'
        else:
            anomaly_level = 'Low'
        
        return {
            'total_anomalies_detected': total_anomalies,
            'anomaly_level': anomaly_level,
            'severity_breakdown': severity_levels,
            'detection_methods_used': len([k for k in results.keys() if k != 'summary']),
            'recommendations': self._generate_anomaly_recommendations(anomaly_level, total_anomalies)
        }
    
    def _generate_anomaly_recommendations(self, level, count):
        """Generate recommendations based on anomaly detection results"""
        recommendations = []
        
        if level == 'High':
            recommendations.extend([
                "Immediate investigation required - high number of anomalies detected",
                "Review equipment status and maintenance schedules",
                "Check for data quality issues or sensor malfunctions",
                "Consider implementing real-time anomaly alerts"
            ])
        elif level == 'Medium':
            recommendations.extend([
                "Regular monitoring recommended - moderate anomaly levels detected",
                "Review recent operational changes or weather events",
                "Consider seasonal adjustments to normal operating ranges"
            ])
        else:
            recommendations.extend([
                "System operating within normal parameters",
                "Continue regular monitoring for trend changes",
                "Current anomaly detection settings appear appropriate"
            ])
        
        return recommendations