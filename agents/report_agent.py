import json
from datetime import datetime
import logging

class ReportAgent:
    """
    Report Agent responsible for generating natural language reports
    and decision support summaries from analysis results.
    """
    
    def __init__(self, llm=None):
        self.logger = logging.getLogger(__name__)
        # Optional LLM client (e.g., Gemini). Must expose available() and generate(prompt) -> str
        self.llm = llm
    
    def generate_response(self, query, data_context, analysis_result):
        """
        Generate a comprehensive response based on analysis results.
        Converts technical analysis into decision-support language.
        """
        try:
            # If an LLM client is available (Ollama or Gemini), attempt LLM response first
            if getattr(self, 'llm', None) and hasattr(self.llm, 'available') and self.llm.available():
                try:
                    prompt = self._build_llm_prompt(query, data_context, analysis_result)
                    llm_text = self.llm.generate(prompt)
                    if llm_text:
                        return llm_text
                except Exception as llm_err:
                    self.logger.warning(f"LLM generation failed, falling back to template: {llm_err}")

            response = {
                'summary': self._generate_summary(query, analysis_result),
                'key_findings': self._extract_key_findings(analysis_result),
                'recommendations': self._generate_recommendations(analysis_result),
                'detailed_response': self._generate_detailed_response(query, data_context, analysis_result)
            }
            
            # Format as readable text
            formatted_response = self._format_response(response)
            return formatted_response
            
        except Exception as e:
            self.logger.error(f"Error generating response: {str(e)}")
            return f"I encountered an error while analyzing your query: {str(e)}"

    def _build_llm_prompt(self, query, data_context, analysis_result):
        """Create a concise LLM prompt grounded in the provided data context."""
        try:
            # Summarize structured context
            consumption_summary = data_context.get('consumption_summary', {}) if isinstance(data_context, dict) else {}
            outage_summary = data_context.get('outage_summary', {}) if isinstance(data_context, dict) else {}
            time_desc = data_context.get('time_range', {}).get('description', 'recent period') if isinstance(data_context, dict) else 'recent period'

            prompt = (
                "You are an energy analytics assistant. Answer using ONLY the provided data context.\n\n"
                f"User question: {query}\n"
                f"Time range: {time_desc}\n\n"
                "Structured context (JSON):\n"
                f"consumption_summary={consumption_summary}\n"
                f"outage_summary={outage_summary}\n\n"
                "Analysis result (JSON-like):\n"
                f"{analysis_result}\n\n"
                "Instructions:\n"
                "- Provide a short, factual answer grounded in the data (2-4 sentences).\n"
                "- List up to 3 key findings with specific numbers.\n"
                "- Give 1-2 actionable recommendations if applicable.\n"
            )
            return prompt
        except Exception:
            return f"User question: {query}\nContext: {data_context}\nAnalysis: {analysis_result}"
    
    def _generate_summary(self, query, analysis_result):
        """Generate a concise summary of the analysis"""
        analysis_type = analysis_result.get('analysis_type', 'general')
        results = analysis_result.get('results', {})
        
        if analysis_type == 'peak_analysis':
            return self._summarize_peak_analysis(results)
        elif analysis_type == 'outage_analysis':
            return self._summarize_outage_analysis(results)
        elif analysis_type == 'correlation_analysis':
            return self._summarize_correlation_analysis(results)
        elif analysis_type == 'trend_analysis':
            return self._summarize_trend_analysis(results)
        else:
            return self._summarize_general_analysis(results)
    
    def _summarize_peak_analysis(self, results):
        """Summarize peak demand analysis"""
        peak_demand = results.get('peak_demand_mw', 0)
        peak_timestamp = results.get('peak_timestamp')
        avg_demand = results.get('average_demand_mw', 0)
        
        summary = f"Peak demand analysis shows maximum consumption of {peak_demand:.1f} MW"
        
        if peak_timestamp:
            summary += f" occurring on {peak_timestamp}"
        
        if avg_demand > 0:
            pct_above = results.get('peak_above_average_pct', 0)
            summary += f", which is {pct_above:.1f}% above the average demand of {avg_demand:.1f} MW"
        
        return summary
    
    def _summarize_outage_analysis(self, results):
        """Summarize outage analysis"""
        total_outages = results.get('total_outages', 0)
        avg_duration = results.get('average_duration_hours', 0)
        top_causes = results.get('top_causes', {})
        
        summary = f"Outage analysis reveals {total_outages} events with average duration of {avg_duration:.1f} hours"
        
        if top_causes:
            top_cause = list(top_causes.keys())[0]
            cause_count = list(top_causes.values())[0]
            summary += f". Most frequent cause: {top_cause} ({cause_count} occurrences)"
        
        return summary
    
    def _summarize_correlation_analysis(self, results):
        """Summarize correlation analysis"""
        if 'outage_demand_correlation' in results:
            corr_data = results['outage_demand_correlation']
            demand_outage_corr = corr_data.get('demand_outage_count', 0)
            
            correlation_strength = self._interpret_correlation(demand_outage_corr)
            return f"Correlation analysis shows {correlation_strength} relationship between demand and outage frequency (r={demand_outage_corr:.3f})"
        
        return "Correlation analysis completed successfully"
    
    def _summarize_trend_analysis(self, results):
        """Summarize trend analysis"""
        trend_data = results.get('trend_analysis', {})
        direction = trend_data.get('trend_direction', 'stable')
        r_squared = trend_data.get('r_squared', 0)
        
        trend_strength = "strong" if r_squared > 0.7 else "moderate" if r_squared > 0.3 else "weak"
        
        return f"Trend analysis indicates a {trend_strength} {direction} pattern in energy demand (R²={r_squared:.3f})"
    
    def _summarize_general_analysis(self, results):
        """Summarize general comprehensive analysis"""
        summary_parts = []
        
        if 'peak_analysis' in results:
            peak_data = results['peak_analysis']
            if 'peak_demand_mw' in peak_data:
                summary_parts.append(f"Peak demand: {peak_data['peak_demand_mw']:.1f} MW")
        
        if 'outage_analysis' in results:
            outage_data = results['outage_analysis']
            if 'total_outages' in outage_data:
                summary_parts.append(f"Total outages: {outage_data['total_outages']}")
        
        if summary_parts:
            return "Analysis summary: " + ", ".join(summary_parts)
        else:
            return "Comprehensive analysis completed successfully"
    
    def _extract_key_findings(self, analysis_result):
        """Extract key findings from analysis results"""
        findings = []
        results = analysis_result.get('results', {})
        insights = analysis_result.get('insights', [])
        
        # Add insights as findings
        findings.extend(insights)
        
        # Extract specific numerical findings
        if 'peak_demand_mw' in results:
            findings.append(f"Peak demand recorded: {results['peak_demand_mw']:.1f} MW")
        
        if 'total_outages' in results:
            findings.append(f"System reliability events: {results['total_outages']} outages recorded")
        
        if 'anomaly_detection' in results:
            anomaly_pct = results['anomaly_detection'].get('anomaly_percentage', 0)
            if anomaly_pct > 5:  # Only report if significant
                findings.append(f"Unusual consumption patterns detected in {anomaly_pct:.1f}% of data")
        
        return findings[:5]  # Limit to top 5 findings
    
    def _generate_recommendations(self, analysis_result):
        """Generate actionable recommendations based on analysis"""
        recommendations = []
        results = analysis_result.get('results', {})
        analysis_type = analysis_result.get('analysis_type', 'general')
        
        # Peak demand recommendations
        if 'peak_demand_mw' in results:
            peak = results['peak_demand_mw']
            avg = results.get('average_demand_mw', 0)
            if avg > 0 and peak > avg * 1.2:  # Peak is >20% above average
                recommendations.append("Consider demand response programs during peak hours to reduce strain on the grid")
        
        # Outage recommendations
        if 'total_outages' in results and 'top_causes' in results:
            top_causes = results['top_causes']
            if top_causes:
                top_cause = list(top_causes.keys())[0]
                recommendations.append(f"Focus maintenance efforts on addressing {top_cause} to reduce outage frequency")
        
        # Peak hours recommendations
        if 'peak_hours' in results:
            peak_hours = results['peak_hours']
            if peak_hours:
                hours_str = ', '.join([f"{h}:00" for h in peak_hours])
                recommendations.append(f"Implement load balancing strategies during peak hours: {hours_str}")
        
        # Reliability recommendations
        if 'overall_summary' in results:
            reliability = results['overall_summary'].get('system_reliability', 0)
            if reliability < 95:
                recommendations.append("System reliability below 95% - recommend infrastructure assessment")
        
        # Default recommendation if none specific
        if not recommendations:
            recommendations.append("Continue monitoring energy patterns and system performance")
        
        return recommendations[:3]  # Limit to top 3 recommendations
    
    def _generate_detailed_response(self, query, data_context, analysis_result):
        """Generate detailed technical response"""
        detailed_info = []
        
        # Add data context information
        time_range = data_context.get('time_range', {}).get('description', 'specified period')
        detailed_info.append(f"Analysis period: {time_range}")
        
        # Add data availability info
        consumption_records = data_context.get('consumption_summary', {}).get('record_count', 0)
        outage_count = data_context.get('outage_summary', {}).get('total_outages', 0)
        
        detailed_info.append(f"Data processed: {consumption_records} consumption records, {outage_count} outage events")
        
        # Add specific analysis details based on type
        analysis_type = analysis_result.get('analysis_type', 'general')
        results = analysis_result.get('results', {})
        
        if analysis_type == 'peak_analysis':
            if 'hourly_pattern' in results:
                peak_hours = [k for k, v in sorted(results['hourly_pattern'].items(), key=lambda x: x[1], reverse=True)[:3]]
                detailed_info.append(f"Peak consumption hours: {', '.join(map(str, peak_hours))}")
        
        elif analysis_type == 'outage_analysis':
            if 'region_analysis' in results:
                detailed_info.append("Regional outage patterns analyzed for optimization opportunities")
        
        return "; ".join(detailed_info)
    
    def _format_response(self, response_data):
        """Format the response into readable text"""
        formatted = []
        
        # Add summary
        formatted.append(f"**Analysis Summary:**\n{response_data['summary']}")
        
        # Add key findings
        if response_data['key_findings']:
            formatted.append("\n**Key Findings:**")
            for i, finding in enumerate(response_data['key_findings'], 1):
                formatted.append(f"{i}. {finding}")
        
        # Add recommendations
        if response_data['recommendations']:
            formatted.append("\n**Recommendations:**")
            for i, rec in enumerate(response_data['recommendations'], 1):
                formatted.append(f"{i}. {rec}")
        
        # Add detailed information
        if response_data['detailed_response']:
            formatted.append(f"\n**Technical Details:**\n{response_data['detailed_response']}")
        
        return "\n".join(formatted)
    
    def _interpret_correlation(self, correlation_value):
        """Interpret correlation coefficient"""
        abs_corr = abs(correlation_value)
        if abs_corr >= 0.7:
            return "strong"
        elif abs_corr >= 0.3:
            return "moderate"
        else:
            return "weak"
    
    def generate_summary_report(self, query_history, analysis_history):
        """Generate a summary report for multiple queries"""
        report = {
            'title': 'Energy Management Analysis Report',
            'generated_at': datetime.now().isoformat(),
            'queries_processed': len(query_history),
            'summary': 'Multi-query analysis session summary',
            'key_insights': [],
            'recommendations': []
        }
        
        # This would aggregate insights from multiple analyses
        # For now, return a basic structure
        return report
    
    def export_to_powerpoint_format(self, analysis_result):
        """Format analysis results for PowerPoint export"""
        slides = []
        
        # Title slide
        slides.append({
            'slide_type': 'title',
            'title': 'Energy Management Analysis',
            'subtitle': f'Generated on {datetime.now().strftime("%Y-%m-%d %H:%M")}'
        })
        
        # Summary slide
        slides.append({
            'slide_type': 'content',
            'title': 'Analysis Summary',
            'content': self._generate_summary("", analysis_result)
        })
        
        # Key findings slide
        findings = self._extract_key_findings(analysis_result)
        if findings:
            slides.append({
                'slide_type': 'bullet_points',
                'title': 'Key Findings',
                'points': findings
            })
        
        # Recommendations slide
        recommendations = self._generate_recommendations(analysis_result)
        if recommendations:
            slides.append({
                'slide_type': 'bullet_points',
                'title': 'Recommendations',
                'points': recommendations
            })
        
        return slides
