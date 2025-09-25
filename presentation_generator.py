"""
Presentation Generator for Executive Reports
Creates PowerPoint presentations from energy analysis results
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import json
import base64
import io
import logging

# Note: In a full implementation, you would use python-pptx library
# For this demo, we'll create structured data that represents slides
class PresentationGenerator:
    """Generate executive presentations from analysis results"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.slide_templates = {
            'title': {
                'layout': 'title_slide',
                'elements': ['title', 'subtitle', 'date', 'logo']
            },
            'executive_summary': {
                'layout': 'content_slide',
                'elements': ['title', 'bullet_points', 'key_metrics']
            },
            'data_overview': {
                'layout': 'chart_slide',
                'elements': ['title', 'chart', 'summary']
            },
            'analysis_results': {
                'layout': 'two_column',
                'elements': ['title', 'chart', 'insights', 'recommendations']
            },
            'conclusions': {
                'layout': 'content_slide',
                'elements': ['title', 'bullet_points', 'next_steps']
            }
        }
    
    def create_executive_presentation(self, analysis_data, query_context=None):
        """Create a comprehensive executive presentation"""
        presentation = {
            'metadata': {
                'title': 'Energy Management Analysis Report',
                'created_at': datetime.now().isoformat(),
                'author': 'Energy Management AI System',
                'slide_count': 0
            },
            'slides': []
        }
        
        try:
            # Slide 1: Title Slide
            presentation['slides'].append(
                self._create_title_slide(query_context)
            )
            
            # Slide 2: Executive Summary
            presentation['slides'].append(
                self._create_executive_summary_slide(analysis_data)
            )
            
            # Slide 3: System Overview
            presentation['slides'].append(
                self._create_system_overview_slide(analysis_data)
            )
            
            # Slide 4: Key Findings
            presentation['slides'].append(
                self._create_key_findings_slide(analysis_data)
            )
            
            # Slide 5: Recommendations
            presentation['slides'].append(
                self._create_recommendations_slide(analysis_data)
            )
            
            presentation['metadata']['slide_count'] = len(presentation['slides'])
            
            return presentation
            
        except Exception as e:
            self.logger.error(f"Error creating presentation: {str(e)}")
            return None
    
    def _create_title_slide(self, query_context=None):
        """Create title slide"""
        return {
            'slide_number': 1,
            'slide_type': 'title',
            'title': 'Energy Demand & Supply Analysis',
            'subtitle': 'Executive Summary Report',
            'metadata': {
                'generated_date': datetime.now().strftime('%B %d, %Y'),
                'time_period': query_context.get('time_range', {}).get('description', 'Recent Period') if query_context else 'Recent Period',
                'system_version': 'Energy Management AI v1.0'
            }
        }
    
    def _create_executive_summary_slide(self, analysis_data):
        """Create executive summary slide"""
        key_points = []
        metrics = {}
        
        # Extract key insights from analysis data
        if 'consumption_summary' in analysis_data:
            summary = analysis_data['consumption_summary']
            peak_demand = summary.get('peak_demand', 0)
            avg_demand = summary.get('avg_demand', 0)
            
            key_points.append(f"Peak demand reached {peak_demand:.1f} MW")
            key_points.append(f"Average system demand: {avg_demand:.1f} MW")
            
            if peak_demand > 0 and avg_demand > 0:
                utilization = (avg_demand / peak_demand) * 100
                key_points.append(f"System utilization: {utilization:.1f}%")
            
            metrics['Peak Demand'] = f"{peak_demand:.1f} MW"
            metrics['Average Demand'] = f"{avg_demand:.1f} MW"
        
        if 'outage_summary' in analysis_data:
            outage_data = analysis_data['outage_summary']
            total_outages = outage_data.get('total_outages', 0)
            avg_duration = outage_data.get('avg_duration', 0)
            
            key_points.append(f"System experienced {total_outages} outage events")
            if avg_duration > 0:
                key_points.append(f"Average outage duration: {avg_duration:.1f} hours")
            
            metrics['Total Outages'] = str(total_outages)
            metrics['Avg Duration'] = f"{avg_duration:.1f} hrs"
        
        return {
            'slide_number': 2,
            'slide_type': 'executive_summary',
            'title': 'Executive Summary',
            'content': {
                'key_points': key_points[:5],  # Top 5 points
                'key_metrics': metrics,
                'overall_assessment': self._generate_overall_assessment(analysis_data)
            }
        }
    
    def _create_system_overview_slide(self, analysis_data):
        """Create system overview slide with key metrics"""
        metrics = {}
        status_indicators = {}
        
        # System performance metrics
        if 'consumption_summary' in analysis_data:
            summary = analysis_data['consumption_summary']
            metrics.update({
                'Data Points Analyzed': summary.get('record_count', 0),
                'Peak System Load': f"{summary.get('peak_demand', 0):.1f} MW",
                'Generation Capacity': f"{summary.get('total_generation', 0):.1f} MWh" if summary.get('total_generation') else "N/A"
            })
        
        # System reliability
        if 'outage_summary' in analysis_data:
            outage_data = analysis_data['outage_summary']
            total_downtime = outage_data.get('total_downtime', 0)
            reliability = max(0, 100 - (total_downtime / 720 * 100))  # Assume 30-day period
            
            status_indicators.update({
                'System Reliability': f"{reliability:.1f}%",
                'Total Downtime': f"{total_downtime:.1f} hours",
                'Service Quality': 'Excellent' if reliability > 99.5 else 'Good' if reliability > 95 else 'Needs Attention'
            })
        
        return {
            'slide_number': 3,
            'slide_type': 'data_overview',
            'title': 'System Performance Overview',
            'content': {
                'performance_metrics': metrics,
                'status_indicators': status_indicators,
                'chart_data': self._create_system_overview_chart_data(analysis_data)
            }
        }
    
    def _create_key_findings_slide(self, analysis_data):
        """Create key findings slide"""
        findings = []
        insights = []
        
        # Temperature analysis findings
        if 'temperature_analysis' in analysis_data:
            temp_data = analysis_data['temperature_analysis']
            if 'temperature_summary' in temp_data:
                temp_summary = temp_data['temperature_summary']
                findings.extend(temp_summary.get('key_insights', []))
        
        # Anomaly detection findings
        if 'anomaly_detection' in analysis_data:
            anomaly_data = analysis_data['anomaly_detection']
            if 'summary' in anomaly_data:
                anomaly_summary = anomaly_data['summary']
                anomaly_level = anomaly_summary.get('anomaly_level', 'Low')
                total_anomalies = anomaly_summary.get('total_anomalies_detected', 0)
                
                findings.append(f"Anomaly detection level: {anomaly_level}")
                findings.append(f"Total anomalies detected: {total_anomalies}")
        
        # Peak demand analysis
        if 'peak_analysis' in analysis_data:
            peak_data = analysis_data['peak_analysis']
            if 'peak_hours' in peak_data:
                peak_hours = peak_data['peak_hours'][:3]  # Top 3
                findings.append(f"Peak demand hours: {', '.join([f'{h}:00' for h in peak_hours])}")
        
        # Generate strategic insights
        insights = [
            "Energy demand patterns show clear temperature correlation",
            "System operates within normal parameters for most periods",
            "Preventive maintenance opportunities identified",
            "Load balancing improvements recommended during peak hours"
        ]
        
        return {
            'slide_number': 4,
            'slide_type': 'analysis_results',
            'title': 'Key Findings & Analysis',
            'content': {
                'findings': findings[:6],  # Top 6 findings
                'insights': insights[:4],   # Top 4 insights
                'chart_data': self._create_findings_chart_data(analysis_data)
            }
        }
    
    def _create_recommendations_slide(self, analysis_data):
        """Create recommendations slide"""
        recommendations = []
        priorities = {'High': [], 'Medium': [], 'Low': []}
        
        # Generate recommendations based on analysis
        if 'anomaly_summary' in analysis_data:
            anomaly_data = analysis_data['anomaly_summary']
            if anomaly_data.get('total_anomalies', 0) > 10:
                priorities['High'].append("Investigate anomaly patterns - elevated detection levels")
        
        if 'temperature_summary' in analysis_data:
            temp_data = analysis_data['temperature_summary']
            correlations = temp_data.get('correlations', {})
            if abs(correlations.get('linear', 0)) > 0.6:
                priorities['Medium'].append("Implement weather-responsive demand management")
        
        if 'outage_summary' in analysis_data:
            outage_data = analysis_data['outage_summary']
            if outage_data.get('total_outages', 0) > 5:
                priorities['High'].append("Review maintenance schedules to reduce outage frequency")
        
        # Add standard recommendations
        priorities['Medium'].extend([
            "Optimize load distribution during peak hours",
            "Enhance predictive maintenance programs"
        ])
        
        priorities['Low'].extend([
            "Continue monitoring system performance trends",
            "Evaluate energy efficiency improvement opportunities"
        ])
        
        # Combine all recommendations
        for priority, items in priorities.items():
            for item in items:
                recommendations.append({
                    'text': item,
                    'priority': priority,
                    'category': self._categorize_recommendation(item)
                })
        
        return {
            'slide_number': 5,
            'slide_type': 'conclusions',
            'title': 'Recommendations & Next Steps',
            'content': {
                'recommendations': recommendations[:8],  # Top 8
                'priority_breakdown': {k: len(v) for k, v in priorities.items()},
                'next_steps': [
                    "Implement high-priority recommendations within 30 days",
                    "Schedule quarterly system performance reviews", 
                    "Establish automated monitoring alerts",
                    "Develop weather-responsive operational procedures"
                ]
            }
        }
    
    def _generate_overall_assessment(self, analysis_data):
        """Generate overall system assessment"""
        score = 85  # Base score
        
        # Adjust based on outages
        if 'outage_summary' in analysis_data:
            outages = analysis_data['outage_summary'].get('total_outages', 0)
            if outages > 10:
                score -= 15
            elif outages > 5:
                score -= 8
        
        # Adjust based on anomalies
        if 'anomaly_summary' in analysis_data:
            anomaly_level = analysis_data['anomaly_summary'].get('anomaly_level', 'Low')
            if anomaly_level == 'High':
                score -= 20
            elif anomaly_level == 'Medium':
                score -= 10
        
        if score >= 90:
            return "Excellent - System performing optimally"
        elif score >= 80:
            return "Good - System stable with minor optimization opportunities"
        elif score >= 70:
            return "Fair - Some areas require attention"
        else:
            return "Needs Improvement - Immediate action required"
    
    def _categorize_recommendation(self, recommendation):
        """Categorize recommendation by type"""
        text_lower = recommendation.lower()
        
        if 'maintenance' in text_lower or 'outage' in text_lower:
            return 'Maintenance'
        elif 'anomaly' in text_lower or 'investigate' in text_lower:
            return 'Investigation'
        elif 'demand' in text_lower or 'load' in text_lower:
            return 'Load Management'
        elif 'weather' in text_lower or 'temperature' in text_lower:
            return 'Weather Response'
        else:
            return 'General'
    
    def _create_system_overview_chart_data(self, analysis_data):
        """Create chart data for system overview"""
        return {
            'chart_type': 'gauge',
            'title': 'System Performance Score',
            'data': {
                'value': 85,  # Mock system performance score
                'max_value': 100,
                'ranges': [
                    {'range': [0, 60], 'color': 'red', 'label': 'Poor'},
                    {'range': [60, 80], 'color': 'yellow', 'label': 'Fair'},
                    {'range': [80, 90], 'color': 'lightgreen', 'label': 'Good'},
                    {'range': [90, 100], 'color': 'green', 'label': 'Excellent'}
                ]
            }
        }
    
    def _create_findings_chart_data(self, analysis_data):
        """Create chart data for findings slide"""
        return {
            'chart_type': 'bar',
            'title': 'Analysis Categories',
            'data': {
                'categories': ['Peak Analysis', 'Temperature', 'Outages', 'Anomalies'],
                'values': [95, 78, 82, 88],  # Mock confidence scores
                'colors': ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728']
            }
        }

class PresentationInterface:
    """Streamlit interface for presentation generation"""
    
    def __init__(self):
        self.generator = PresentationGenerator()
        self.logger = logging.getLogger(__name__)
    
    def render_presentation_generator(self, analysis_results=None, query_context=None):
        """Render presentation generation interface"""
        st.subheader("📊 Executive Report Generator")
        
        # Presentation configuration
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.write("**Presentation Configuration**")
            
            # Basic settings
            presentation_title = st.text_input(
                "Report Title",
                value="Energy Management Analysis Report"
            )
            
            report_period = st.selectbox(
                "Reporting Period",
                options=["Last 30 Days", "Last 7 Days", "Custom Date Range", "Current Analysis"]
            )
            
            # Content options
            include_sections = st.multiselect(
                "Include Sections",
                options=[
                    "Executive Summary", 
                    "System Performance", 
                    "Temperature Analysis", 
                    "Anomaly Detection",
                    "Outage Analysis", 
                    "Recommendations"
                ],
                default=["Executive Summary", "System Performance", "Recommendations"]
            )
        
        with col2:
            st.write("**Export Options**")
            
            export_format = st.selectbox(
                "Format",
                options=["PowerPoint Outline", "PDF Summary", "JSON Data"]
            )
            
            include_charts = st.checkbox("Include Charts", value=True)
            include_data = st.checkbox("Include Raw Data", value=False)
        
        # Generate presentation button
        if st.button("🎯 Generate Executive Report"):
            if analysis_results:
                with st.spinner("Generating executive presentation..."):
                    presentation = self.generator.create_executive_presentation(
                        analysis_results, query_context
                    )
                    
                    if presentation:
                        self._display_presentation_preview(presentation)
                        self._offer_presentation_download(presentation, export_format)
                    else:
                        st.error("Failed to generate presentation")
            else:
                st.warning("No analysis results available. Please run an analysis first.")
    
    def _display_presentation_preview(self, presentation):
        """Display presentation preview"""
        st.subheader("📋 Presentation Preview")
        
        # Show presentation metadata
        metadata = presentation['metadata']
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Slides", metadata['slide_count'])
        with col2:
            st.metric("Generated", metadata['created_at'][:10])
        with col3:
            st.info(f"Author: {metadata['author']}")
        
        # Show slides preview
        for i, slide in enumerate(presentation['slides']):
            with st.expander(f"Slide {slide['slide_number']}: {slide['title']}", expanded=i == 0):
                self._render_slide_preview(slide)
    
    def _render_slide_preview(self, slide):
        """Render individual slide preview"""
        st.write(f"**Slide Type:** {slide['slide_type']}")
        
        if slide['slide_type'] == 'title':
            st.markdown(f"# {slide['title']}")
            st.markdown(f"## {slide['subtitle']}")
            st.write(f"Generated: {slide['metadata']['generated_date']}")
            st.write(f"Period: {slide['metadata']['time_period']}")
        
        elif slide['slide_type'] == 'executive_summary':
            st.markdown(f"### {slide['title']}")
            
            # Key points
            if 'key_points' in slide['content']:
                st.write("**Key Points:**")
                for point in slide['content']['key_points']:
                    st.write(f"• {point}")
            
            # Metrics
            if 'key_metrics' in slide['content']:
                st.write("**Key Metrics:**")
                metrics = slide['content']['key_metrics']
                cols = st.columns(len(metrics))
                for i, (metric, value) in enumerate(metrics.items()):
                    cols[i].metric(metric, value)
            
            # Overall assessment
            if 'overall_assessment' in slide['content']:
                st.info(f"**Overall Assessment:** {slide['content']['overall_assessment']}")
        
        elif slide['slide_type'] == 'analysis_results':
            st.markdown(f"### {slide['title']}")
            
            col1, col2 = st.columns(2)
            
            with col1:
                if 'findings' in slide['content']:
                    st.write("**Findings:**")
                    for finding in slide['content']['findings']:
                        st.write(f"• {finding}")
            
            with col2:
                if 'insights' in slide['content']:
                    st.write("**Insights:**")
                    for insight in slide['content']['insights']:
                        st.write(f"• {insight}")
        
        elif slide['slide_type'] == 'conclusions':
            st.markdown(f"### {slide['title']}")
            
            if 'recommendations' in slide['content']:
                st.write("**Recommendations:**")
                
                # Group by priority
                priorities = {}
                for rec in slide['content']['recommendations']:
                    priority = rec['priority']
                    if priority not in priorities:
                        priorities[priority] = []
                    priorities[priority].append(rec['text'])
                
                for priority in ['High', 'Medium', 'Low']:
                    if priority in priorities:
                        if priority == 'High':
                            st.error(f"**{priority} Priority:**")
                        elif priority == 'Medium':
                            st.warning(f"**{priority} Priority:**")
                        else:
                            st.info(f"**{priority} Priority:**")
                        
                        for rec in priorities[priority]:
                            st.write(f"• {rec}")
            
            if 'next_steps' in slide['content']:
                st.write("**Next Steps:**")
                for step in slide['content']['next_steps']:
                    st.write(f"• {step}")
    
    def _offer_presentation_download(self, presentation, format_type):
        """Offer presentation download options"""
        st.subheader("📥 Download Options")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # JSON download
            json_data = json.dumps(presentation, indent=2, default=str)
            st.download_button(
                "📄 Download JSON",
                json_data,
                f"energy_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                "application/json"
            )
        
        with col2:
            # Text summary download
            text_summary = self._generate_text_summary(presentation)
            st.download_button(
                "📝 Download Summary",
                text_summary,
                f"energy_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                "text/plain"
            )
        
        with col3:
            # PowerPoint outline download
            ppt_outline = self._generate_ppt_outline(presentation)
            st.download_button(
                "📊 Download PPT Outline",
                ppt_outline,
                f"energy_presentation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                "text/plain"
            )
    
    def _generate_text_summary(self, presentation):
        """Generate text summary of presentation"""
        summary = f"ENERGY MANAGEMENT ANALYSIS REPORT\n"
        summary += f"Generated: {presentation['metadata']['created_at'][:10]}\n"
        summary += f"Total Slides: {presentation['metadata']['slide_count']}\n\n"
        
        for slide in presentation['slides']:
            summary += f"SLIDE {slide['slide_number']}: {slide['title'].upper()}\n"
            summary += "=" * 50 + "\n"
            
            if slide['slide_type'] == 'executive_summary':
                content = slide['content']
                if 'key_points' in content:
                    summary += "Key Points:\n"
                    for point in content['key_points']:
                        summary += f"• {point}\n"
                
                if 'overall_assessment' in content:
                    summary += f"\nOverall Assessment: {content['overall_assessment']}\n"
            
            elif slide['slide_type'] == 'conclusions':
                content = slide['content']
                if 'recommendations' in content:
                    summary += "Recommendations:\n"
                    for rec in content['recommendations']:
                        summary += f"• [{rec['priority']}] {rec['text']}\n"
            
            summary += "\n"
        
        return summary
    
    def _generate_ppt_outline(self, presentation):
        """Generate PowerPoint outline format"""
        outline = "POWERPOINT PRESENTATION OUTLINE\n"
        outline += "=" * 40 + "\n\n"
        
        for slide in presentation['slides']:
            outline += f"Slide {slide['slide_number']}: {slide['title']}\n"
            outline += f"Layout: {slide['slide_type']}\n"
            
            if slide['slide_type'] == 'title':
                outline += f"  Title: {slide['title']}\n"
                outline += f"  Subtitle: {slide['subtitle']}\n"
            
            elif 'content' in slide:
                content = slide['content']
                if 'key_points' in content:
                    outline += "  Bullet Points:\n"
                    for point in content['key_points']:
                        outline += f"    • {point}\n"
            
            outline += "\n"
        
        outline += "NOTES:\n"
        outline += "- Use corporate template with company branding\n"
        outline += "- Include charts and visualizations as specified\n" 
        outline += "- Add speaker notes for presentation delivery\n"
        outline += "- Ensure consistent formatting across slides\n"
        
        return outline