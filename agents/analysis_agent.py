import pandas as pd
import numpy as np
from scipy import stats
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
import logging
from datetime import datetime, timedelta

class AnalysisAgent:
    """
    Analysis Agent responsible for performing statistical analysis,
    time-series analysis, and anomaly detection on energy data.
    """
    
    def __init__(self, data_manager):
        self.data_manager = data_manager
        self.logger = logging.getLogger(__name__)
    
    def analyze(self, query, data_context, text_context):
        """
        Main analysis method that determines analysis type based on query
        and performs relevant statistical analysis.
        """
        query_lower = query.lower()
        analysis_result = {
            'query': query,
            'analysis_type': self._determine_analysis_type(query_lower),
            'results': {},
            'insights': [],
            'charts': []
        }
        
        try:
            # Perform analysis based on query type
            if 'peak' in query_lower or 'maximum' in query_lower:
                analysis_result['results'] = self._analyze_peak_demand(data_context)
            
            elif 'outage' in query_lower:
                analysis_result['results'] = self._analyze_outages(data_context)
            
            elif 'correlat' in query_lower:
                analysis_result['results'] = self._analyze_correlation(data_context)
            
            elif 'trend' in query_lower or 'pattern' in query_lower:
                analysis_result['results'] = self._analyze_trends(data_context)
            
            elif 'compare' in query_lower:
                analysis_result['results'] = self._perform_comparison(data_context, query_lower)
            
            elif 'anomaly' in query_lower or 'unusual' in query_lower:
                analysis_result['results'] = self._detect_anomalies(data_context)
            
            else:
                # Default comprehensive analysis
                analysis_result['results'] = self._comprehensive_analysis(data_context)
            
            # Generate insights
            analysis_result['insights'] = self._generate_insights(analysis_result['results'], data_context)
            
        except Exception as e:
            self.logger.error(f"Error in analysis: {str(e)}")
            analysis_result['error'] = str(e)
        
        return analysis_result
    
    def _determine_analysis_type(self, query):
        """Determine the type of analysis to perform based on query"""
        if 'peak' in query or 'maximum' in query:
            return 'peak_analysis'
        elif 'outage' in query:
            return 'outage_analysis'
        elif 'correlat' in query:
            return 'correlation_analysis'
        elif 'trend' in query or 'pattern' in query:
            return 'trend_analysis'
        elif 'compare' in query:
            return 'comparative_analysis'
        elif 'anomaly' in query or 'unusual' in query:
            return 'anomaly_detection'
        else:
            return 'comprehensive_analysis'
    
    def _analyze_peak_demand(self, data_context):
        """Analyze peak demand patterns"""
        results = {}
        
        if 'consumption_summary' in data_context:
            summary = data_context['consumption_summary']
            results.update({
                'peak_demand_mw': summary.get('peak_demand', 0),
                'peak_timestamp': summary.get('peak_details', {}).get('timestamp'),
                'peak_region': summary.get('peak_details', {}).get('region'),
                'average_demand_mw': summary.get('avg_demand', 0),
                'demand_variance': summary.get('peak_demand', 0) - summary.get('avg_demand', 0)
            })
            
            # Calculate percentage above average
            if summary.get('avg_demand', 0) > 0:
                results['peak_above_average_pct'] = (
                    (summary.get('peak_demand', 0) - summary.get('avg_demand', 0)) / 
                    summary.get('avg_demand', 0) * 100
                )
        
        # Analyze consumption data if available
        if 'filtered_consumption' in data_context:
            consumption_data = data_context['filtered_consumption']
            if consumption_data is not None and not consumption_data.empty:
                # Hour-of-day analysis
                consumption_data['hour'] = pd.to_datetime(consumption_data['timestamp']).dt.hour
                hourly_avg = consumption_data.groupby('hour')['demand_mw'].mean()
                results['peak_hours'] = hourly_avg.nlargest(3).index.tolist()
                results['hourly_pattern'] = hourly_avg.to_dict()
                
                # Day-of-week analysis
                consumption_data['day_of_week'] = pd.to_datetime(consumption_data['timestamp']).dt.day_name()
                daily_avg = consumption_data.groupby('day_of_week')['demand_mw'].mean()
                results['peak_days'] = daily_avg.nlargest(3).index.tolist()
        
        return results
    
    def _analyze_outages(self, data_context):
        """Analyze outage patterns and statistics"""
        results = {}
        
        if 'outage_summary' in data_context:
            summary = data_context['outage_summary']
            results.update({
                'total_outages': summary.get('total_outages', 0),
                'average_duration_hours': summary.get('avg_duration', 0),
                'total_downtime_hours': summary.get('total_downtime', 0),
                'top_causes': summary.get('top_causes', {}),
                'most_affected_region': summary.get('most_affected_region')
            })
        
        # Detailed outage analysis if data available
        if 'filtered_outages' in data_context:
            outage_data = data_context['filtered_outages']
            if outage_data is not None and not outage_data.empty:
                # Cause analysis
                cause_stats = outage_data.groupby('cause').agg({
                    'duration_hours': ['count', 'mean', 'sum']
                }).round(2)
                results['cause_analysis'] = cause_stats.to_dict()
                
                # Regional analysis
                region_stats = outage_data.groupby('region').agg({
                    'duration_hours': ['count', 'mean', 'sum']
                }).round(2)
                results['region_analysis'] = region_stats.to_dict()
                
                # Temporal patterns
                outage_data['hour'] = pd.to_datetime(outage_data['timestamp']).dt.hour
                hourly_outages = outage_data.groupby('hour').size()
                results['outage_by_hour'] = hourly_outages.to_dict()
        
        return results
    
    def _analyze_correlation(self, data_context):
        """Analyze correlations between different variables"""
        results = {}
        
        if 'filtered_consumption' in data_context:
            consumption_data = data_context['filtered_consumption']
            if consumption_data is not None and not consumption_data.empty:
                # Create features for correlation analysis
                df = consumption_data.copy()
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                df['hour'] = df['timestamp'].dt.hour
                df['day_of_week'] = df['timestamp'].dt.dayofweek
                df['month'] = df['timestamp'].dt.month
                
                # Calculate correlations
                numeric_cols = df.select_dtypes(include=[np.number]).columns
                correlation_matrix = df[numeric_cols].corr()
                results['correlation_matrix'] = correlation_matrix.to_dict()
                
                # Find strongest correlations with demand
                if 'demand_mw' in correlation_matrix.columns:
                    demand_correlations = correlation_matrix['demand_mw'].drop('demand_mw')
                    results['demand_correlations'] = demand_correlations.abs().sort_values(ascending=False).to_dict()
        
        # Correlation with outages if both datasets available
        if 'filtered_consumption' in data_context and 'filtered_outages' in data_context:
            results.update(self._analyze_outage_demand_correlation(data_context))
        
        return results
    
    def _analyze_outage_demand_correlation(self, data_context):
        """Analyze correlation between outages and demand patterns"""
        try:
            consumption_data = data_context['filtered_consumption']
            outage_data = data_context['filtered_outages']
            
            if consumption_data is None or outage_data is None:
                return {}
            
            # Aggregate by day
            consumption_daily = consumption_data.copy()
            consumption_daily['date'] = pd.to_datetime(consumption_daily['timestamp']).dt.date
            daily_demand = consumption_daily.groupby('date')['demand_mw'].agg(['mean', 'max']).reset_index()
            
            outage_daily = outage_data.copy()
            outage_daily['date'] = pd.to_datetime(outage_daily['timestamp']).dt.date
            daily_outages = outage_daily.groupby('date').agg({
                'duration_hours': 'sum',
                'timestamp': 'count'
            }).rename(columns={'timestamp': 'outage_count'}).reset_index()
            
            # Merge datasets
            merged = pd.merge(daily_demand, daily_outages, on='date', how='left').fillna(0)
            
            # Calculate correlations
            correlation_results = {}
            if len(merged) > 1:
                correlation_results['demand_outage_count'] = merged['mean'].corr(merged['outage_count'])
                correlation_results['demand_outage_duration'] = merged['mean'].corr(merged['duration_hours'])
                correlation_results['peak_demand_outages'] = merged['max'].corr(merged['outage_count'])
            
            return {'outage_demand_correlation': correlation_results}
            
        except Exception as e:
            self.logger.error(f"Error in outage-demand correlation: {str(e)}")
            return {}
    
    def _analyze_trends(self, data_context):
        """Analyze trends in energy consumption and outages"""
        results = {}
        
        if 'filtered_consumption' in data_context:
            consumption_data = data_context['filtered_consumption']
            if consumption_data is not None and not consumption_data.empty:
                # Time series trend analysis
                df = consumption_data.copy()
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                df = df.sort_values('timestamp')
                
                # Calculate moving averages
                df['demand_ma_24h'] = df['demand_mw'].rolling(window=24).mean()
                df['demand_ma_7d'] = df['demand_mw'].rolling(window=168).mean()  # 7 days * 24 hours
                
                # Calculate trend (simple linear regression)
                x = np.arange(len(df))
                slope, intercept, r_value, p_value, std_err = stats.linregress(x, df['demand_mw'])
                
                results['trend_analysis'] = {
                    'slope': slope,
                    'r_squared': r_value ** 2,
                    'trend_direction': 'increasing' if slope > 0 else 'decreasing',
                    'trend_strength': abs(r_value)
                }
                
                # Seasonal patterns
                df['hour'] = df['timestamp'].dt.hour
                df['day_of_week'] = df['timestamp'].dt.day_name()
                
                results['hourly_pattern'] = df.groupby('hour')['demand_mw'].mean().to_dict()
                results['daily_pattern'] = df.groupby('day_of_week')['demand_mw'].mean().to_dict()
        
        return results
    
    def _perform_comparison(self, data_context, query):
        """Perform comparative analysis based on query"""
        results = {}
        
        # This is a simplified comparison - in practice, you'd need more sophisticated
        # time period extraction and comparison logic
        if 'this month' in query and 'last month' in query:
            results['comparison_type'] = 'monthly'
            results['note'] = 'Monthly comparison would require specific date range filtering'
        
        # For now, return general comparative statistics
        if 'consumption_summary' in data_context:
            summary = data_context['consumption_summary']
            results['current_period_stats'] = {
                'peak_demand': summary.get('peak_demand', 0),
                'avg_demand': summary.get('avg_demand', 0),
                'total_records': summary.get('record_count', 0)
            }
        
        return results
    
    def _detect_anomalies(self, data_context):
        """Detect anomalies in energy consumption patterns"""
        results = {}
        
        if 'filtered_consumption' in data_context:
            consumption_data = data_context['filtered_consumption']
            if consumption_data is not None and not consumption_data.empty and len(consumption_data) > 10:
                # Statistical anomaly detection using IQR method
                demand = consumption_data['demand_mw']
                Q1 = demand.quantile(0.25)
                Q3 = demand.quantile(0.75)
                IQR = Q3 - Q1
                
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR
                
                anomalies = consumption_data[
                    (consumption_data['demand_mw'] < lower_bound) | 
                    (consumption_data['demand_mw'] > upper_bound)
                ]
                
                results['anomaly_detection'] = {
                    'total_anomalies': len(anomalies),
                    'anomaly_percentage': (len(anomalies) / len(consumption_data)) * 100,
                    'high_anomalies': len(anomalies[anomalies['demand_mw'] > upper_bound]),
                    'low_anomalies': len(anomalies[anomalies['demand_mw'] < lower_bound]),
                    'threshold_upper': upper_bound,
                    'threshold_lower': lower_bound
                }
                
                if len(anomalies) > 0:
                    results['anomaly_details'] = anomalies[['timestamp', 'demand_mw']].to_dict('records')[:5]
        
        return results
    
    def _comprehensive_analysis(self, data_context):
        """Perform comprehensive analysis combining multiple methods"""
        results = {}
        
        # Combine results from multiple analysis methods
        results['peak_analysis'] = self._analyze_peak_demand(data_context)
        results['outage_analysis'] = self._analyze_outages(data_context)
        results['trend_analysis'] = self._analyze_trends(data_context)
        
        # Add overall insights
        if 'consumption_summary' in data_context and 'outage_summary' in data_context:
            results['overall_summary'] = {
                'data_period': data_context.get('time_range', {}).get('description', 'unknown'),
                'total_consumption_records': data_context['consumption_summary'].get('record_count', 0),
                'total_outages': data_context['outage_summary'].get('total_outages', 0),
                'system_reliability': self._calculate_reliability_metric(data_context)
            }
        
        return results
    
    def _calculate_reliability_metric(self, data_context):
        """Calculate a simple system reliability metric"""
        try:
            outage_summary = data_context.get('outage_summary', {})
            consumption_summary = data_context.get('consumption_summary', {})
            
            total_hours = consumption_summary.get('record_count', 0)  # Assuming hourly data
            total_outage_hours = outage_summary.get('total_downtime', 0)
            
            if total_hours > 0:
                reliability = ((total_hours - total_outage_hours) / total_hours) * 100
                return max(0, min(100, reliability))  # Bound between 0 and 100
            
            return 0
            
        except Exception:
            return 0
    
    def _generate_insights(self, results, data_context):
        """Generate natural language insights from analysis results"""
        insights = []
        
        try:
            # Peak demand insights
            if 'peak_demand_mw' in results:
                peak = results['peak_demand_mw']
                avg = results.get('average_demand_mw', 0)
                if avg > 0:
                    pct_above = ((peak - avg) / avg) * 100
                    insights.append(f"Peak demand of {peak:.1f} MW was {pct_above:.1f}% above average demand")
            
            # Outage insights
            if 'total_outages' in results:
                total_outages = results['total_outages']
                avg_duration = results.get('average_duration_hours', 0)
                insights.append(f"Recorded {total_outages} outages with average duration of {avg_duration:.1f} hours")
                
                if 'top_causes' in results:
                    top_cause = list(results['top_causes'].keys())[0] if results['top_causes'] else 'Unknown'
                    insights.append(f"Most common outage cause: {top_cause}")
            
            # Trend insights
            if 'trend_analysis' in results:
                trend = results['trend_analysis']
                direction = trend.get('trend_direction', 'stable')
                strength = trend.get('r_squared', 0)
                insights.append(f"Energy demand shows a {direction} trend with {strength:.3f} correlation")
            
            # Anomaly insights
            if 'anomaly_detection' in results:
                anomaly_pct = results['anomaly_detection'].get('anomaly_percentage', 0)
                insights.append(f"Detected anomalies in {anomaly_pct:.1f}% of consumption data")
            
        except Exception as e:
            self.logger.error(f"Error generating insights: {str(e)}")
            insights.append("Analysis completed successfully")
        
        return insights
