"""
Sample data generator for the energy management system
Creates realistic energy consumption logs, outage events, and maintenance reports
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import os
from pathlib import Path

def generate_sample_data():
    """Generate all sample data files"""
    # Ensure data directory exists
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    
    # Generate consumption logs
    consumption_data = generate_consumption_data()
    consumption_data.to_csv(data_dir / "consumption_logs.csv", index=False)
    
    # Generate outage events
    outage_data = generate_outage_data()
    outage_data.to_csv(data_dir / "outage_events.csv", index=False)
    
    # Generate maintenance reports
    generate_maintenance_reports(data_dir / "maintenance_reports.txt")
    
    print("Sample data generated successfully!")
    return True

def generate_consumption_data(days=90, freq='H'):
    """Generate realistic energy consumption data"""
    # Create date range
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    timestamps = pd.date_range(start=start_date, end=end_date, freq=freq)
    
    # Define regions
    regions = ['North', 'South', 'East', 'West', 'Central']
    
    data = []
    
    for region in regions:
        # Base demand varies by region
        base_demand_map = {
            'North': 2500,
            'South': 3200,
            'East': 2800,
            'West': 3500,
            'Central': 4000
        }
        
        base_demand = base_demand_map[region]
        
        for timestamp in timestamps:
            # Add daily pattern (higher demand during business hours)
            hour = timestamp.hour
            if 8 <= hour <= 18:  # Business hours
                daily_factor = 1.2 + 0.1 * np.sin((hour - 8) * np.pi / 10)
            elif 19 <= hour <= 22:  # Evening peak
                daily_factor = 1.4 + 0.2 * np.sin((hour - 19) * np.pi / 4)
            else:  # Night/early morning
                daily_factor = 0.7 + 0.1 * np.sin(hour * np.pi / 12)
            
            # Add weekly pattern (lower on weekends)
            weekly_factor = 0.85 if timestamp.weekday() >= 5 else 1.0
            
            # Add seasonal pattern (higher in summer/winter)
            month = timestamp.month
            if month in [6, 7, 8]:  # Summer
                seasonal_factor = 1.3
            elif month in [12, 1, 2]:  # Winter
                seasonal_factor = 1.2
            else:
                seasonal_factor = 1.0
            
            # Add random noise
            noise_factor = 1 + np.random.normal(0, 0.05)
            
            # Calculate final demand
            demand = base_demand * daily_factor * weekly_factor * seasonal_factor * noise_factor
            
            # Ensure positive values
            demand = max(demand, 100)
            
            # Generate corresponding generation (usually slightly higher than demand)
            generation = demand * (1.02 + np.random.normal(0, 0.02))
            generation = max(generation, demand)
            
            # Add temperature data for correlation analysis
            # Simulate temperature effect on demand
            base_temp = 70  # Base temperature in Fahrenheit
            if month in [6, 7, 8]:  # Summer
                temp_variation = np.random.normal(85, 10)
            elif month in [12, 1, 2]:  # Winter
                temp_variation = np.random.normal(35, 15)
            else:  # Spring/Fall
                temp_variation = np.random.normal(base_temp, 12)
            
            data.append({
                'timestamp': timestamp,
                'region': region,
                'demand_mw': round(demand, 2),
                'generation_mw': round(generation, 2),
                'temperature_f': round(temp_variation, 1)
            })
    
    return pd.DataFrame(data)

def generate_outage_data(days=90):
    """Generate realistic outage event data"""
    # Define outage causes and their probabilities
    causes = {
        'Equipment Failure': 0.35,
        'Weather Related': 0.25,
        'Scheduled Maintenance': 0.20,
        'Human Error': 0.10,
        'Cyber Attack': 0.03,
        'Animal Interference': 0.07
    }
    
    # Define regions
    regions = ['North', 'South', 'East', 'West', 'Central']
    
    # Generate random number of outages (1-3 per day on average)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    num_outages = random.randint(days, days * 3)
    
    data = []
    
    for i in range(num_outages):
        # Random timestamp within the range
        random_days = random.randint(0, days)
        random_hours = random.randint(0, 23)
        random_minutes = random.randint(0, 59)
        
        timestamp = start_date + timedelta(days=random_days, hours=random_hours, minutes=random_minutes)
        
        # Select cause based on probabilities
        cause = np.random.choice(list(causes.keys()), p=list(causes.values()))
        
        # Duration varies by cause
        if cause == 'Scheduled Maintenance':
            duration = random.uniform(2, 8)  # 2-8 hours
        elif cause == 'Equipment Failure':
            duration = random.uniform(0.5, 12)  # 30 minutes to 12 hours
        elif cause == 'Weather Related':
            duration = random.uniform(1, 48)  # 1-48 hours
        elif cause == 'Human Error':
            duration = random.uniform(0.25, 6)  # 15 minutes to 6 hours
        elif cause == 'Cyber Attack':
            duration = random.uniform(2, 24)  # 2-24 hours
        else:  # Animal Interference
            duration = random.uniform(0.1, 2)  # 6 minutes to 2 hours
        
        # Select random region (some causes more likely in certain regions)
        if cause == 'Weather Related':
            # Weather events more common in certain regions
            region_weights = {'North': 0.3, 'South': 0.15, 'East': 0.25, 'West': 0.15, 'Central': 0.15}
        elif cause == 'Animal Interference':
            # More common in rural areas (North, West)
            region_weights = {'North': 0.4, 'South': 0.1, 'East': 0.1, 'West': 0.3, 'Central': 0.1}
        else:
            # Equal probability for other causes
            region_weights = {r: 0.2 for r in regions}
        
        region = np.random.choice(regions, p=list(region_weights.values()))
        
        # Customers affected varies by duration and region
        base_customers = {
            'North': 50000,
            'South': 75000,
            'East': 60000,
            'West': 80000,
            'Central': 90000
        }
        
        # More customers affected for longer outages
        affected_factor = min(1.0, duration / 10)  # Cap at 10 hours for full impact
        customers_affected = int(base_customers[region] * affected_factor * random.uniform(0.1, 0.8))
        
        data.append({
            'timestamp': timestamp,
            'region': region,
            'cause': cause,
            'duration_hours': round(duration, 2),
            'customers_affected': customers_affected,
            'estimated_cost': round(duration * customers_affected * 0.05, 2)  # $0.05 per customer per hour
        })
    
    # Sort by timestamp
    df = pd.DataFrame(data)
    return df.sort_values('timestamp').reset_index(drop=True)

def generate_maintenance_reports(file_path):
    """Generate realistic maintenance reports text file"""
    
    reports = [
        """MAINTENANCE REPORT - 2025-07-15
Region: North
Equipment: Transformer T-450
Technician: John Smith
Status: COMPLETED

Scheduled maintenance on primary transformer T-450. Replaced oil filters and performed insulation resistance testing. All parameters within normal limits. Oil analysis shows good condition with no signs of degradation. Transformer returned to service at 14:30.

Recommendations:
- Continue quarterly oil sampling
- Schedule next maintenance for October 2025
- Monitor temperature readings closely during summer peak

Next Action: Schedule follow-up inspection in 30 days.
""",

        """INCIDENT REPORT - 2025-07-22
Region: East
Equipment: Distribution Line DL-240
Reported by: Sarah Johnson
Status: RESOLVED

Power outage affecting approximately 15,000 customers in the east region. Initial investigation revealed tree contact with overhead distribution line during high wind conditions. Emergency crews dispatched at 09:15.

Actions Taken:
- Isolated affected section at 09:45
- Removed tree debris from conductor
- Inspected line for damage - minor conductor scoring observed
- Temporary repairs completed
- Full restoration achieved at 12:30

Root Cause: Insufficient vegetation clearance in right-of-way.
Corrective Action: Enhanced vegetation management program implementation.
""",

        """MAINTENANCE REPORT - 2025-08-05
Region: Central
Equipment: Gas Turbine GT-3
Technician: Mike Davis
Status: IN PROGRESS

Major overhaul of Gas Turbine GT-3 as part of scheduled maintenance program. Hot gas path inspection revealed normal wear patterns consistent with operating hours. 

Completed Activities:
- Combustion inspection - within tolerance
- Turbine blade inspection - 2 blades require replacement
- Compressor cleaning completed
- Control system calibration performed

Pending Activities:
- Blade replacement (scheduled for next week)
- Performance testing
- Return to service

Expected completion: August 12, 2025
Estimated generation impact: 350 MW for 7 days
""",

        """OUTAGE INVESTIGATION - 2025-08-18
Region: West
Equipment: Substation WS-12
Investigator: Lisa Wang
Status: COMPLETED

Unplanned outage at West Substation 12 caused by equipment failure in main transformer. Outage duration: 6.5 hours affecting 42,000 customers.

Failure Analysis:
- Transformer differential protection operated at 11:22
- Internal fault detected in HV winding
- Dissolved gas analysis confirms electrical fault
- Transformer offline pending replacement

Temporary Solution:
- Load transferred to adjacent substations
- Mobile transformer deployed for critical loads
- Full restoration using backup equipment

Long-term Action:
- Order replacement transformer (12-week lead time)
- Review protection settings
- Enhanced monitoring of similar equipment
""",

        """MAINTENANCE REPORT - 2025-09-02
Region: South
Equipment: Solar Farm SF-A
Technician: Carlos Rodriguez
Status: COMPLETED

Quarterly maintenance performed on 50MW Solar Farm SF-A. Weather conditions favorable for maintenance activities.

Activities Completed:
- Visual inspection of 2,500 panels - 12 panels showing minor defects
- Cleaning of panels in sections 3 and 7
- Inverter performance analysis - all within specifications
- String voltage measurements - 3 strings showing low output
- Replaced 12 defective panels and 2 string fuses

Performance Impact:
- Generation efficiency improved by 2.3%
- Estimated additional revenue: $15,000/month
- No safety issues identified

Next scheduled maintenance: December 2025
""",

        """EMERGENCY RESPONSE REPORT - 2025-09-15
Region: North
Equipment: Multiple
Coordinator: Emergency Operations Center
Status: CLOSED

Severe weather event impacted north region operations. High winds and lightning resulted in multiple equipment trips and customer outages.

Event Timeline:
14:30 - Storm front approaches, crews positioned
15:15 - First outages reported (lightning strike at NS-15)
15:45 - Multiple distribution lines trip due to wind
16:30 - Peak outages: 85,000 customers affected
18:00 - Weather conditions improve, restoration begins
22:45 - 95% restoration achieved
23:30 - Final customers restored

Lessons Learned:
- Pre-positioning crews reduced restoration time by 2 hours
- Communication systems performed well
- Additional vegetation management needed in storm-prone areas
- Mobile generators effectively supported critical facilities

Total Cost: $1.2M
Customer Minutes Lost: 850,000
""",

        """MAINTENANCE REPORT - 2025-09-20
Region: East
Equipment: Wind Farm WF-B
Technician: Amanda Taylor
Status: COMPLETED

Preventive maintenance on 25 wind turbines at Wind Farm WF-B. All turbines inspected and serviced according to manufacturer specifications.

Key Findings:
- Turbine WTG-15 gearbox oil contamination detected
- WTG-07 blade lightning damage repaired
- Generator temperature sensors calibrated on all units
- SCADA system updates installed

Maintenance Statistics:
- Average turbine availability: 97.2%
- No major component failures
- Minor repairs completed on 4 turbines
- Oil changes performed on 8 gearboxes

Economic Impact:
- Prevented estimated $200,000 in potential failures
- Maintained optimal generation efficiency
- Extended equipment life by following maintenance schedule
"""
    ]
    
    # Write all reports to file
    with open(file_path, 'w', encoding='utf-8') as f:
        for i, report in enumerate(reports):
            f.write(report)
            if i < len(reports) - 1:
                f.write("\n" + "="*80 + "\n\n")
    
    print(f"Generated {len(reports)} maintenance reports in {file_path}")

if __name__ == "__main__":
    generate_sample_data()
