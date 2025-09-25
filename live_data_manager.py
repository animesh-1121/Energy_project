"""
Live Data Manager for Real-time Energy Monitoring
Provides live data streaming, alerts, and real-time visualization updates
"""

import pandas as pd
import numpy as np
import streamlit as st
import time
from datetime import datetime, timedelta
import logging
import random
from threading import Thread
import asyncio

class LiveDataStreamer:
    """Simulates live energy data streaming"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.is_streaming = False
        self.alert_thresholds = {
            'high_demand': 4500,  # MW
            'low_demand': 1000,   # MW
            'temperature_extreme_hot': 95,  # °F
            'temperature_extreme_cold': 20,  # °F
            'rapid_demand_change': 500  # MW change in 1 hour
        }
    
    def generate_live_data_point(self, base_data=None):
        """Generate a single live data point"""
        now = datetime.now()
        
        # Use base data if provided, otherwise generate realistic values
        if base_data is not None and not base_data.empty:
            recent_data = base_data.tail(24)  # Last 24 hours
            base_demand = recent_data['demand_mw'].mean()
            base_temp = recent_data['temperature_f'].mean() if 'temperature_f' in recent_data.columns else 70
        else:
            base_demand = 3000  # Default base demand
            base_temp = 70      # Default temperature
        
        # Add realistic variations
        hour = now.hour
        day_of_week = now.weekday()
        
        # Time-based demand variation
        if 8 <= hour <= 18:  # Business hours
            demand_factor = 1.3 + 0.1 * np.sin((hour - 8) * np.pi / 10)
        elif 19 <= hour <= 22:  # Evening peak
            demand_factor = 1.5 + 0.2 * np.sin((hour - 19) * np.pi / 4)
        else:  # Night/early morning
            demand_factor = 0.7 + 0.1 * np.sin(hour * np.pi / 12)
        
        # Weekend reduction
        if day_of_week >= 5:  # Weekend
            demand_factor *= 0.85
        
        # Add random noise
        noise = 1 + np.random.normal(0, 0.05)
        
        # Calculate current values
        current_demand = base_demand * demand_factor * noise
        current_temp = base_temp + np.random.normal(0, 3)
        current_generation = current_demand * (1.02 + np.random.normal(0, 0.02))
        
        # Select random region
        regions = ['North', 'South', 'East', 'West', 'Central']
        region = np.random.choice(regions)
        
        return {
            'timestamp': now,
            'region': region,
            'demand_mw': max(current_demand, 100),
            'generation_mw': max(current_generation, current_demand),
            'temperature_f': current_temp,
            'is_live': True
        }
    
    def check_alerts(self, data_point, previous_data=None):
        """Check for alert conditions in live data"""
        alerts = []
        
        # High demand alert
        if data_point['demand_mw'] > self.alert_thresholds['high_demand']:
            alerts.append({
                'type': 'HIGH_DEMAND',
                'severity': 'warning',
                'message': f"High demand detected: {data_point['demand_mw']:.1f} MW in {data_point['region']}",
                'timestamp': data_point['timestamp'],
                'value': data_point['demand_mw']
            })
        
        # Low demand alert (potential system issue)
        if data_point['demand_mw'] < self.alert_thresholds['low_demand']:
            alerts.append({
                'type': 'LOW_DEMAND',
                'severity': 'warning',
                'message': f"Unusually low demand: {data_point['demand_mw']:.1f} MW in {data_point['region']}",
                'timestamp': data_point['timestamp'],
                'value': data_point['demand_mw']
            })
        
        # Temperature extremes
        if data_point['temperature_f'] > self.alert_thresholds['temperature_extreme_hot']:
            alerts.append({
                'type': 'EXTREME_HEAT',
                'severity': 'warning',
                'message': f"Extreme heat warning: {data_point['temperature_f']:.1f}°F - expect increased cooling demand",
                'timestamp': data_point['timestamp'],
                'value': data_point['temperature_f']
            })
        
        if data_point['temperature_f'] < self.alert_thresholds['temperature_extreme_cold']:
            alerts.append({
                'type': 'EXTREME_COLD',
                'severity': 'warning',
                'message': f"Extreme cold warning: {data_point['temperature_f']:.1f}°F - expect increased heating demand",
                'timestamp': data_point['timestamp'],
                'value': data_point['temperature_f']
            })
        
        # Rapid demand change
        if previous_data is not None and len(previous_data) > 0:
            recent_demand = previous_data['demand_mw'].iloc[-1] if not previous_data.empty else data_point['demand_mw']
            demand_change = abs(data_point['demand_mw'] - recent_demand)
            
            if demand_change > self.alert_thresholds['rapid_demand_change']:
                alerts.append({
                    'type': 'RAPID_CHANGE',
                    'severity': 'alert',
                    'message': f"Rapid demand change: {demand_change:.1f} MW change detected",
                    'timestamp': data_point['timestamp'],
                    'value': demand_change
                })
        
        return alerts

class LiveDataInterface:
    """Streamlit interface for live data monitoring"""
    
    def __init__(self, data_manager):
        self.data_manager = data_manager
        self.streamer = LiveDataStreamer()
        self.logger = logging.getLogger(__name__)
    
    def render_live_data_dashboard(self):
        """Render the live data monitoring dashboard"""
        st.header("📡 Live Data Monitoring")
        
        # Control panel
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            auto_refresh = st.checkbox("Auto-refresh (30 seconds)", value=False)
            
        with col2:
            refresh_interval = st.selectbox("Refresh Rate", [10, 30, 60, 120], index=1)
            
        with col3:
            if st.button("Manual Refresh"):
                st.rerun()
        
        # Get base data for realistic simulation
        base_data = self.data_manager.get_consumption_data()
        
        # Generate live data point
        live_data = self.streamer.generate_live_data_point(base_data)
        
        # Store in session state for persistence
        if 'live_data_history' not in st.session_state:
            st.session_state.live_data_history = []
        
        # Add current data point
        st.session_state.live_data_history.append(live_data)
        
        # Keep only last 100 points
        if len(st.session_state.live_data_history) > 100:
            st.session_state.live_data_history = st.session_state.live_data_history[-100:]
        
        # Convert to DataFrame for analysis
        live_df = pd.DataFrame(st.session_state.live_data_history)
        
        # Check for alerts
        previous_data = live_df[:-1] if len(live_df) > 1 else None
        alerts = self.streamer.check_alerts(live_data, previous_data)
        
        # Display alerts
        if alerts:
            st.subheader("🚨 Active Alerts")
            for alert in alerts:
                if alert['severity'] == 'alert':
                    st.error(f"**{alert['type']}**: {alert['message']}")
                else:
                    st.warning(f"**{alert['type']}**: {alert['message']}")
        
        # Live metrics dashboard
        st.subheader("📊 Current System Status")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "Current Demand",
                f"{live_data['demand_mw']:.1f} MW",
                delta=f"{live_data['demand_mw'] - live_df['demand_mw'].iloc[-2]:.1f}" if len(live_df) > 1 else None
            )
        
        with col2:
            st.metric(
                "Generation",
                f"{live_data['generation_mw']:.1f} MW",
                delta=f"{live_data['generation_mw'] - live_data['demand_mw']:.1f}"
            )
        
        with col3:
            st.metric(
                "Temperature",
                f"{live_data['temperature_f']:.1f}°F",
                delta=f"{live_data['temperature_f'] - live_df['temperature_f'].iloc[-2]:.1f}" if len(live_df) > 1 else None
            )
        
        with col4:
            system_status = "Normal"
            if alerts:
                severity_levels = [alert['severity'] for alert in alerts]
                if 'alert' in severity_levels:
                    system_status = "Alert"
                else:
                    system_status = "Warning"
            
            status_color = {"Normal": "green", "Warning": "orange", "Alert": "red"}[system_status]
            st.markdown(f"**System Status**: <span style='color:{status_color}'>{system_status}</span>", unsafe_allow_html=True)
        
        # Live charts
        if len(live_df) > 1:
            st.subheader("📈 Live Trends")
            
            # Demand trend
            fig_demand = px.line(
                live_df.tail(50), 
                x='timestamp', 
                y='demand_mw',
                title='Live Demand Trend (Last 50 Updates)',
                labels={'demand_mw': 'Demand (MW)', 'timestamp': 'Time'}
            )
            fig_demand.update_layout(height=400)
            st.plotly_chart(fig_demand, use_container_width=True)
            
            # Temperature vs Demand correlation
            fig_scatter = px.scatter(
                live_df.tail(30),
                x='temperature_f',
                y='demand_mw',
                color='region',
                title='Temperature vs Demand (Live Correlation)',
                labels={'temperature_f': 'Temperature (°F)', 'demand_mw': 'Demand (MW)'}
            )
            st.plotly_chart(fig_scatter, use_container_width=True)
        
        # Auto-refresh implementation
        if auto_refresh:
            time.sleep(refresh_interval)
            st.rerun()
    
    def render_alert_configuration(self):
        """Render alert threshold configuration"""
        st.subheader("⚙️ Alert Configuration")
        
        with st.expander("Alert Thresholds", expanded=False):
            col1, col2 = st.columns(2)
            
            with col1:
                high_demand = st.number_input(
                    "High Demand Threshold (MW)",
                    value=self.streamer.alert_thresholds['high_demand'],
                    min_value=1000
                )
                
                low_demand = st.number_input(
                    "Low Demand Threshold (MW)",
                    value=self.streamer.alert_thresholds['low_demand'],
                    min_value=100
                )
                
                extreme_hot = st.number_input(
                    "Extreme Heat Threshold (°F)",
                    value=self.streamer.alert_thresholds['temperature_extreme_hot'],
                    min_value=80
                )
            
            with col2:
                extreme_cold = st.number_input(
                    "Extreme Cold Threshold (°F)",
                    value=self.streamer.alert_thresholds['temperature_extreme_cold'],
                    max_value=40
                )
                
                rapid_change = st.number_input(
                    "Rapid Change Threshold (MW)",
                    value=self.streamer.alert_thresholds['rapid_demand_change'],
                    min_value=100
                )
            
            if st.button("Update Alert Thresholds"):
                self.streamer.alert_thresholds.update({
                    'high_demand': high_demand,
                    'low_demand': low_demand,
                    'temperature_extreme_hot': extreme_hot,
                    'temperature_extreme_cold': extreme_cold,
                    'rapid_demand_change': rapid_change
                })
                st.success("Alert thresholds updated!")
    
    def export_live_data(self):
        """Export current live data session"""
        if 'live_data_history' in st.session_state and st.session_state.live_data_history:
            df = pd.DataFrame(st.session_state.live_data_history)
            csv = df.to_csv(index=False)
            
            st.download_button(
                label="📥 Download Live Data Session",
                data=csv,
                file_name=f"live_energy_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )