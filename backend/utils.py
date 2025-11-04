import pandas as pd 
from models import Crime 
from database import Session
import folium 
from folium.plugins import HeatMap 
import os 
import matplotlib.pyplot as plt 
from database import Session

#Crime Data Upload 
def categorize_location(place: str) -> str:
    if not place or not isinstance(place, str):
        return "Unknown"
    
    place = place.upper()

    if any(word in place for word in ["RESIDENCE", "HOME", "HOUSE", "APARTMENT", "GARAGE"]):
        return "Residential"
    if any(word in place for word in ["STREET", "SIDEWALK", "PARK", "ALLEY", "BLOCK"]):
        return "Public Space"
    if any(word in place for word in ["STORE", "SHOP", "BANK", "OFFICE", "MALL"]):
        return "Commercial"
    if any(word in place for word in ["SCHOOL", "COLLEGE", "UNIVERSITY"]):
        return "Educational"
    if any(word in place for word in ["BUS", "TRAIN", "STATION", "CTA", "METRO", "AIRPORT"]):
        return "Transport"
    if any(word in place for word in ["POLICE", "COURT", "GOVERNMENT", "CITY HALL"]):
        return "Government"
    
    return "Unknown"

def upload_crime_csv(file_path):
    df = pd.read_csv(file_path)
    
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Updated On"] = pd.to_datetime(df.get("Updated On", pd.NaT), errors="coerce")
    
    session = Session()

    crimes = []
    for _, row in df.iterrows():
        location_desc = row.get('Location Description', '')
        category = categorize_location(location_desc)

        crimes.append(
            Crime(
                case_number=row['Case Number'],
                date=row['Date'],
                block=row['Block'],
                iucr=row['IUCR'],
                primary_type=row['Primary Type'],
                description=row.get('Description', ''),
                location_description=location_desc,
                location_category=category, 
                arrest=row['Arrest'],
                domestic=row['Domestic'],
                beat=row.get('Beat'),
                district=row.get('District'),
                fbi_code=row.get('FBI Code'),
                x_coordinate=row.get('X Coordinate'),
                y_coordinate=row.get('Y Coordinate'),
                year=row.get('Year'),
                updated_on=row.get('Updated On'),
                latitude=row['Latitude'],
                longitude=row['Longitude']
            )
        )

    session.bulk_save_objects(crimes)
    session.commit()
    session.close()

    print(f"Successfully uploaded {len(crimes)} crimes into the database.") 
        
# Crime Map Generation 
def generate_crime_map(city=None, year=None, crime_type=None, time_range=None, limit=3000):
    from folium import Map, Marker, Icon
    from folium.plugins import MarkerCluster, HeatMap
    from sqlalchemy import func
    import os

    session = Session()

    # --- Build query with optional filters ---
    query = session.query(Crime)

    if city:
        query = query.filter(Crime.block.ilike(f"%{city}%"))  # city filter (using Block)
    if year:
        query = query.filter(Crime.year == year)
    if crime_type:
        query = query.filter(Crime.primary_type == crime_type)
    if time_range:
        try:
            start_hour, end_hour = map(int, time_range.split('-'))
            query = query.filter(func.extract('hour', Crime.date).between(start_hour, end_hour))
        except Exception as e:
            print(f"Invalid time range format: {time_range} → {e}")

    # --- Fetch records ---
    crimes = query.order_by(Crime.id.desc()).limit(limit).all()

    # Include latest crime explicitly (like Pune)
    # Include latest crime ONLY if it matches filters
    latest = session.query(Crime).order_by(Crime.id.desc()).first()
    if latest:
        include_latest = True
        if year and latest.year != int(year):
            include_latest = False
        if crime_type and latest.primary_type != crime_type:
            include_latest = False
        if include_latest and latest not in crimes:
            crimes.append(latest)


    print(f"Loaded crimes: {len(crimes)}")
    for c in crimes[-5:]:
        print(c.id, c.primary_type, c.latitude, c.longitude)

    # --- Map setup ---
    crime_map = Map(location=[20.0, 78.0], zoom_start=3)
    cluster = MarkerCluster().add_to(crime_map)

    lat_lngs = []
    for c in crimes:
        if c.latitude and c.longitude:
            lat_lngs.append([c.latitude, c.longitude])
            # Red marker if in India
            if 8 <= c.latitude <= 37 and 68 <= c.longitude <= 97:
                Marker(
                    [c.latitude, c.longitude],
                    popup=f"🇮🇳 {c.primary_type} ({c.year})",
                    icon=Icon(color="red", icon="exclamation-sign")
                ).add_to(crime_map)
            else:
                Marker(
                    [c.latitude, c.longitude],
                    popup=f"{c.primary_type} ({c.year})"
                ).add_to(cluster)

    if lat_lngs:
        crime_map.fit_bounds(lat_lngs)

    HeatMap(lat_lngs, radius=8, blur=10, max_zoom=1).add_to(crime_map)

    map_file = os.path.join("frontend", "static", "map.html")
    crime_map.save(map_file)
    session.close()

    print(f"Crime map generated with {len(crimes)} records → {map_file}")



        
# Crime Trend Analysis 
def generate_crime_report(): 
    session = Session() 
    crimes = session.query(Crime).all() 
    data = [{ "Year": c.year, "Primary Type": c.primary_type } for c in crimes] 
    df = pd.DataFrame(data) 
    report = df.groupby(['Year', 'Primary Type']).size().unstack(fill_value=0) 
    report_file = os.path.join("frontend/templates/report.html") 
    report.to_html(report_file) 
    session.close() 
    return report_file

# Notification Simulation 
def notify_high_risk_area():
    print("Notification: High-risk areas detected. Check crime map and report.")
    
    
if __name__=="__main__":
    generate_crime_map()