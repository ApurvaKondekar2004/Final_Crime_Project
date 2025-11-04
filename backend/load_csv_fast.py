from database import Session
from models import Crime
import pandas as pd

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


def upload_crime_csv_fast(file_path, chunksize=5000):
    session = Session()
    total_inserted = 0

    for chunk in pd.read_csv(file_path, chunksize=chunksize):

        # Fix datetime
        chunk["Date"] = pd.to_datetime(chunk.get("Date"), errors="coerce")
        chunk["Updated On"] = pd.to_datetime(chunk.get("Updated On"), errors="coerce")

        # Add location category column using vectorized apply
        chunk["location_category"] = chunk["Location Description"].apply(categorize_location)

        crimes = [
            Crime(
                case_number=row.get('Case Number'),
                date=row.get('Date'),
                block=row.get('Block'),
                iucr=row.get('IUCR'),
                primary_type=row.get('Primary Type'),
                description=row.get('Description', ''),
                location_description=row.get('Location Description', ''),
                location_category=row.get('location_category', 'Unknown'),
                arrest=row.get('Arrest', False),
                domestic=row.get('Domestic', False),
                beat=row.get('Beat'),
                district=row.get('District'),
                fbi_code=row.get('FBI Code'),
                x_coordinate=row.get('X Coordinate'),
                y_coordinate=row.get('Y Coordinate'),
                year=row.get('Year'),
                updated_on=row.get('Updated On'),
                latitude=row.get('Latitude'),
                longitude=row.get('Longitude')
            )
            for _, row in chunk.iterrows()
        ]

        session.bulk_save_objects(crimes)
        session.commit()
        total_inserted += len(crimes)

        print(f"Inserted {total_inserted} records...")

    session.close()
    print(f"Finished loading CSV. Total records inserted: {total_inserted}")


if __name__ == "__main__":
    import os
    FILE_PATH = os.path.join("data", "crime_data_updated.csv")
    upload_crime_csv_fast(FILE_PATH)
