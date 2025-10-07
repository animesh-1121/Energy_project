"""
Utility functions for the energy management system
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import re
import logging
import os

try:
	import google.generativeai as genai
except Exception:
	genai = None

try:
	from langchain_community.llms import Ollama as LangchainOllama
except Exception:
	LangchainOllama = None


class GeminiClient:
	"""Thin wrapper around Google Generative AI client."""

	def __init__(self, api_key: str | None = None, model_name: str = "gemini-1.5-pro"):
		self.logger = logging.getLogger(__name__)
		self.api_key = api_key or os.getenv("GEMINI_API_KEY")
		self.model_name = model_name
		self._model = None
		self._configured = False
		self._configure()

	def _configure(self) -> None:
		if not self.api_key or not genai:
			self.logger.warning("Gemini not configured: missing api key or package")
			return
		try:
			genai.configure(api_key=self.api_key)
			self._model = genai.GenerativeModel(self.model_name)
			self._configured = True
		except Exception as e:
			self.logger.error(f"Failed to configure Gemini: {e}")

	def available(self) -> bool:
		return bool(self._configured and self._model)

	def generate(self, prompt: str) -> str:
		if not self.available():
			return ""
		try:
			resp = self._model.generate_content(prompt)
			return getattr(resp, "text", "") or ""
		except Exception as e:
			self.logger.error(f"Gemini generation error: {e}")
			return ""


class OllamaClient:
	"""Thin wrapper around a local Ollama model via LangChain community LLM."""

	def __init__(self, model_name: str = None, base_url: str | None = None, temperature: float = 0.2):
		self.logger = logging.getLogger(__name__)
		self.model_name = model_name or os.getenv("OLLAMA_MODEL", "llama3.1")
		self.base_url = base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
		self.temperature = temperature
		self._llm = None
		self._configured = False
		self._configure()

	def _configure(self) -> None:
		if not LangchainOllama:
			self.logger.warning("Ollama client not available: langchain_community not installed")
			return
		try:
			self._llm = LangchainOllama(model=self.model_name, base_url=self.base_url, temperature=self.temperature)
			self._configured = True
		except Exception as e:
			self.logger.error(f"Failed to configure Ollama client: {e}")

	def available(self) -> bool:
		return bool(self._configured and self._llm)

	def generate(self, prompt: str) -> str:
		if not self.available():
			return ""
		try:
			return self._llm.invoke(prompt)  # LangChain LLM interface
		except Exception as e:
			self.logger.error(f"Ollama generation error: {e}")
			return ""


def setup_logging(level=logging.INFO):
    """Set up logging configuration"""
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('energy_system.log')
        ]
    )

def parse_time_expression(text):
    """
    Parse natural language time expressions into datetime objects
    """
    text_lower = text.lower().strip()
    now = datetime.now()
    
    time_patterns = {
        r'last (\d+) days?': lambda m: now - timedelta(days=int(m.group(1))),
        r'past (\d+) days?': lambda m: now - timedelta(days=int(m.group(1))),
        r'last week': lambda m: now - timedelta(weeks=1),
        r'past week': lambda m: now - timedelta(weeks=1),
        r'last month': lambda m: now - timedelta(days=30),
        r'past month': lambda m: now - timedelta(days=30),
        r'yesterday': lambda m: now - timedelta(days=1),
        r'today': lambda m: now.replace(hour=0, minute=0, second=0, microsecond=0),
        r'this week': lambda m: now - timedelta(days=now.weekday()),
        r'this month': lambda m: now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    }
    
    for pattern, func in time_patterns.items():
        match = re.search(pattern, text_lower)
        if match:
            return func(match)
    
    # Try to parse specific dates
    date_patterns = [
        r'(\d{4})-(\d{1,2})-(\d{1,2})',  # YYYY-MM-DD
        r'(\d{1,2})/(\d{1,2})/(\d{4})',  # MM/DD/YYYY
        r'(\w+) (\d{4})'  # Month Year (e.g., "July 2025")
    ]
    
    for pattern in date_patterns:
        match = re.search(pattern, text_lower)
        if match:
            try:
                if pattern == date_patterns[0]:  # YYYY-MM-DD
                    return datetime(int(match.group(1)), int(match.group(2)), int(match.group(3)))
                elif pattern == date_patterns[1]:  # MM/DD/YYYY
                    return datetime(int(match.group(3)), int(match.group(1)), int(match.group(2)))
                elif pattern == date_patterns[2]:  # Month Year
                    month_name = match.group(1).capitalize()
                    year = int(match.group(2))
                    month_map = {
                        'January': 1, 'February': 2, 'March': 3, 'April': 4,
                        'May': 5, 'June': 6, 'July': 7, 'August': 8,
                        'September': 9, 'October': 10, 'November': 11, 'December': 12
                    }
                    if month_name in month_map:
                        return datetime(year, month_map[month_name], 1)
            except ValueError:
                continue
    
    return None

def extract_energy_metrics(text):
    """
    Extract energy-related metrics and units from text
    """
    metrics = {}
    
    # Patterns for different energy metrics
    patterns = {
        'demand': r'(\d+(?:\.\d+)?)\s*(?:MW|mw|megawatts?)',
        'generation': r'generation.*?(\d+(?:\.\d+)?)\s*(?:MW|mw|megawatts?)',
        'consumption': r'consumption.*?(\d+(?:\.\d+)?)\s*(?:MWh|mwh|kwh|KWh)',
        'outage_duration': r'duration.*?(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)',
        'percentage': r'(\d+(?:\.\d+)?)\s*%'
    }
    
    text_lower = text.lower()
    
    for metric, pattern in patterns.items():
        matches = re.findall(pattern, text_lower)
        if matches:
            # Convert to float and take the first match
            try:
                metrics[metric] = float(matches[0])
            except ValueError:
                continue
    
    return metrics

def format_energy_value(value, unit='MW', precision=1):
    """
    Format energy values with appropriate units and precision
    """
    if value is None:
        return "N/A"
    
    try:
        value = float(value)
        return f"{value:.{precision}f} {unit}"
    except (ValueError, TypeError):
        return str(value)

def calculate_energy_statistics(data, column='demand_mw'):
    """
    Calculate comprehensive statistics for energy data
    """
    if data is None or data.empty or column not in data.columns:
        return {}
    
    series = data[column].dropna()
    
    if len(series) == 0:
        return {}
    
    stats = {
        'count': len(series),
        'mean': series.mean(),
        'median': series.median(),
        'std': series.std(),
        'min': series.min(),
        'max': series.max(),
        'q25': series.quantile(0.25),
        'q75': series.quantile(0.75),
        'range': series.max() - series.min(),
        'coefficient_of_variation': series.std() / series.mean() if series.mean() != 0 else 0
    }
    
    return stats

def detect_outliers(data, column, method='iqr', threshold=1.5):
    """
    Detect outliers in energy data using various methods
    """
    if data is None or data.empty or column not in data.columns:
        return pd.DataFrame()
    
    series = data[column].dropna()
    
    if method == 'iqr':
        Q1 = series.quantile(0.25)
        Q3 = series.quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - threshold * IQR
        upper_bound = Q3 + threshold * IQR
        
        outlier_mask = (series < lower_bound) | (series > upper_bound)
        
    elif method == 'zscore':
        z_scores = np.abs((series - series.mean()) / series.std())
        outlier_mask = z_scores > threshold
        
    else:
        raise ValueError("Method must be 'iqr' or 'zscore'")
    
    return data[outlier_mask]

def aggregate_by_period(data, timestamp_col='timestamp', value_col='demand_mw', period='H'):
    """
    Aggregate time series data by specified period
    """
    if data is None or data.empty:
        return pd.DataFrame()
    
    try:
        df = data.copy()
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        df = df.set_index(timestamp_col)
        
        # Aggregate by period
        aggregated = df[value_col].resample(period).agg(['mean', 'max', 'min', 'count'])
        
        return aggregated.reset_index()
        
    except Exception as e:
        logging.error(f"Error in aggregation: {str(e)}")
        return pd.DataFrame()

def calculate_load_factor(data, demand_col='demand_mw'):
    """
    Calculate load factor (average load / peak load)
    """
    if data is None or data.empty or demand_col not in data.columns:
        return None
    
    series = data[demand_col].dropna()
    
    if len(series) == 0 or series.max() == 0:
        return None
    
    return series.mean() / series.max()

def identify_peak_periods(data, timestamp_col='timestamp', demand_col='demand_mw', top_n=10):
    """
    Identify peak demand periods
    """
    if data is None or data.empty:
        return pd.DataFrame()
    
    try:
        df = data.copy()
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        # Sort by demand and get top N
        peak_periods = df.nlargest(top_n, demand_col)
        
        return peak_periods[[timestamp_col, demand_col]].sort_values(timestamp_col)
        
    except Exception as e:
        logging.error(f"Error identifying peak periods: {str(e)}")
        return pd.DataFrame()

def calculate_demand_diversity(data, region_col='region', demand_col='demand_mw'):
    """
    Calculate demand diversity across regions
    """
    if data is None or data.empty or region_col not in data.columns:
        return {}
    
    try:
        regional_stats = data.groupby(region_col)[demand_col].agg(['mean', 'max', 'std'])
        
        diversity_metrics = {
            'regional_means': regional_stats['mean'].to_dict(),
            'regional_peaks': regional_stats['max'].to_dict(),
            'regional_volatility': regional_stats['std'].to_dict(),
            'diversity_factor': regional_stats['mean'].std() / regional_stats['mean'].mean()
        }
        
        return diversity_metrics
        
    except Exception as e:
        logging.error(f"Error calculating demand diversity: {str(e)}")
        return {}

def format_duration(hours):
    """
    Format duration in hours to human-readable format
    """
    if hours is None:
        return "N/A"
    
    try:
        hours = float(hours)
        
        if hours < 1:
            minutes = hours * 60
            return f"{minutes:.0f} minutes"
        elif hours < 24:
            return f"{hours:.1f} hours"
        else:
            days = hours / 24
            remaining_hours = hours % 24
            if remaining_hours < 1:
                return f"{days:.1f} days"
            else:
                return f"{days:.0f} days, {remaining_hours:.1f} hours"
                
    except (ValueError, TypeError):
        return str(hours)

def validate_data_consistency(consumption_data, outage_data):
    """
    Validate consistency between consumption and outage datasets
    """
    issues = []
    
    # Check timestamp ranges
    if consumption_data is not None and not consumption_data.empty:
        cons_start = consumption_data['timestamp'].min()
        cons_end = consumption_data['timestamp'].max()
        
        if outage_data is not None and not outage_data.empty:
            outage_start = outage_data['timestamp'].min()
            outage_end = outage_data['timestamp'].max()
            
            # Check for gaps in data coverage
            if outage_start > cons_end or outage_end < cons_start:
                issues.append("No overlap between consumption and outage data time ranges")
            
            # Check for reasonable outage durations vs data frequency
            if 'duration_hours' in outage_data.columns:
                max_outage = outage_data['duration_hours'].max()
                data_span = (cons_end - cons_start).total_seconds() / 3600  # Convert to hours
                
                if max_outage > data_span:
                    issues.append("Outage duration exceeds total data time span")
    
    # Check for reasonable values
    if consumption_data is not None and 'demand_mw' in consumption_data.columns:
        negative_demand = (consumption_data['demand_mw'] < 0).sum()
        if negative_demand > 0:
            issues.append(f"Found {negative_demand} records with negative demand")
        
        # Check for extremely high values (potential data errors)
        demand_99th = consumption_data['demand_mw'].quantile(0.99)
        extreme_values = (consumption_data['demand_mw'] > demand_99th * 5).sum()
        if extreme_values > 0:
            issues.append(f"Found {extreme_values} potentially erroneous extreme demand values")
    
    return issues

def generate_data_quality_score(consumption_data, outage_data):
    """
    Generate an overall data quality score (0-100)
    """
    score = 100
    deductions = 0
    
    # Check consumption data quality
    if consumption_data is not None and not consumption_data.empty:
        # Completeness check
        missing_demand = consumption_data['demand_mw'].isnull().sum()
        missing_timestamp = consumption_data['timestamp'].isnull().sum()
        total_records = len(consumption_data)
        
        completeness = 1 - (missing_demand + missing_timestamp) / (total_records * 2)
        deductions += (1 - completeness) * 30
        
        # Consistency check
        negative_values = (consumption_data['demand_mw'] < 0).sum()
        if negative_values > 0:
            deductions += min(20, (negative_values / total_records) * 100)
    
    # Check outage data quality
    if outage_data is not None and not outage_data.empty:
        missing_duration = outage_data['duration_hours'].isnull().sum()
        missing_cause = outage_data['cause'].isnull().sum()
        total_outages = len(outage_data)
        
        completeness = 1 - (missing_duration + missing_cause) / (total_outages * 2)
        deductions += (1 - completeness) * 20
        
        # Check for reasonable durations
        negative_durations = (outage_data['duration_hours'] < 0).sum()
        if negative_durations > 0:
            deductions += min(10, (negative_durations / total_outages) * 50)
    
    final_score = max(0, score - deductions)
    return round(final_score, 1)
