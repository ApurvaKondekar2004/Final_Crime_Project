# ml_model.py (Updated)
from database import Session
from models import Crime
import pandas as pd
import numpy as np
from sklearn.cluster import MiniBatchKMeans

def predict_new_crime_areas(n_clusters=50, top_n_hotspots=50):

    session = Session()
    crimes=session.query(Crime).limit(2000).all()
    
    data = [{
        "Latitude": c.latitude,
        "Longitude": c.longitude,
        "Date": c.date,
        "Primary_Type": c.primary_type,
        "District": c.district
    } for c in crimes]
    session.close()
    
    df = pd.DataFrame(data)
    
    if df.empty:
        return None
    
    
    df = df.dropna(subset=['Latitude', 'Longitude', 'Date'])
    df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
    df = df.dropna(subset=['Date'])  # remove invalid dates
    
    df['Hour'] = df['Date'].dt.hour
    df['DayOfWeek'] = df['Date'].dt.dayofweek
    df['Week'] = df['Date'].dt.isocalendar().week.astype('int16')
    
    
    coords = df[['Latitude', 'Longitude']].values
    kmeans = MiniBatchKMeans(n_clusters=n_clusters, batch_size=5000, random_state=42)
    df['Cluster'] = kmeans.fit_predict(coords)
    
    
    cluster_stats = []
    for cluster_id, group in df.groupby('Cluster'):
        peak_hour = group['Hour'].mode()[0]
        peak_day = group['DayOfWeek'].mode()[0]
        peak_week = group['Week'].mode()[0]
        top_crime = group['Primary_Type'].mode()[0]
        avg_lat = group['Latitude'].mean()
        avg_long = group['Longitude'].mean()
        cluster_stats.append({
            "Cluster_ID": cluster_id,
            "Latitude": avg_lat,
            "Longitude": avg_long,
            "Peak_Hour": int(peak_hour),
            "Peak_DayOfWeek": int(peak_day),
            "Peak_Week": int(peak_week),
            "Top_Crime_Type": top_crime,
            "Crime_Count": len(group)
        })
    
    cluster_df = pd.DataFrame(cluster_stats)
    
    
    hotspots = cluster_df.sort_values('Crime_Count', ascending=False).head(top_n_hotspots).reset_index(drop=True)
    
    return hotspots


if __name__ == "__main__":
    hotspots = predict_new_crime_areas()
    if hotspots is not None:
        print("Top hotspots:")
        print(hotspots.head())
    else:
        print("No data available.")
