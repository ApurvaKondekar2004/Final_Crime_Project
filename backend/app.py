from flask import Flask, render_template, request, redirect, url_for, session 
from database import init_db, Session 
from models import User 
from utils import upload_crime_csv, generate_crime_map, generate_crime_report, notify_high_risk_area 
from werkzeug.security import generate_password_hash, check_password_hash 
import os 
from ml_model import predict_new_crime_areas
import folium

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEMPLATE_DIR = os.path.join(BASE_DIR, "frontend", "templates")
STATIC_DIR = os.path.join(BASE_DIR, "frontend", "static")

app = Flask(__name__, template_folder=TEMPLATE_DIR, static_folder=STATIC_DIR)
app.secret_key = "supersecretkey"

# Initialize DB 
init_db() 

# Simple in-memory session simulation 
users = { "admin@example.com": {"password": generate_password_hash("admin123"), "role": "Admin"}, 
         "analyst@example.com": {"password": generate_password_hash("analyst123"), "role": "Analyst"}, 
         "guest@example.com": {"password": generate_password_hash("guest123"), "role": "Guest"} }

from datetime import datetime

@app.context_processor
def inject_globals():
    return dict(current_year=datetime.now().year)
 

@app.route("/", methods=["GET", "POST"]) 
def login(): 
    if request.method == "POST": 
        email = request.form["email"] 
        password = request.form["password"] 
        user = users.get(email) 
        if user and check_password_hash(user["password"], password): 
            session['user'] = email 
            return redirect(url_for("dashboard")) 
        return "Invalid credentials" 
    return render_template("login.html") 

@app.route("/dashboard")
def dashboard(): 
    if 'user' not in session: 
        return redirect(url_for("login"))
    return render_template("dashboard.html", role=users[session['user']]['role']) 

@app.route("/upload", methods=["GET", "POST"])
def upload():
    from database import Session
    from models import Crime

    if 'user' not in session or users[session['user']]['role'] != "Admin":
        return "Access Denied"

    session_db = Session()
    record_count = session_db.query(Crime).count()
    session_db.close()

    # If data already exists, disable upload page
    if record_count > 0:
        return """
        <h2>Data already loaded.</h2>
        <p>The crime dataset is already available in the database.</p>
        <a href='/map'>Go to Map View</a> | <a href='/dashboard'>Dashboard</a>
        """

    # Otherwise, allow upload
    if request.method == "POST":
        file = request.files['file']
        file_path = os.path.join("data", "crime_data_updated.csv")
        file.save(file_path)
        upload_crime_csv(file_path)
        return redirect(url_for("map_view"))

    return render_template("upload.html")


    
@app.route("/map", methods=["GET"])
def map_view():
    from utils import generate_crime_map
    from database import Session
    from models import Crime

    if 'user' not in session:
        return redirect(url_for("login"))

    city = request.args.get("city")
    crime_type = request.args.get("crime_type")
    year = request.args.get("year")
    time_range = request.args.get("time_range")

    print(f"🎯 Filters received → city={city}, type={crime_type}, year={year}, time={time_range}")

    # Generate the filtered map
    generate_crime_map(city=city, crime_type=crime_type, year=year, time_range=time_range, limit=5000)

    session_db = Session()
    crimes = session_db.query(Crime).limit(1000).all()
    session_db.close()

    # Render map_view.html (wrapper)
    return render_template("map_view.html", crimes=crimes, filters={
        "city": city,
        "crime_type": crime_type,
        "year": year,
        "time_range": time_range
    })





@app.route("/report") 
def report_view(): 
    report_file = generate_crime_report()
    notify_high_risk_area() 
    return render_template("report.html") 



@app.route("/predict")
def predict_view():
    if 'user' not in session:
        return redirect(url_for("login"))
    
    # Optional: role restriction
    if users[session['user']]['role'] not in ['Admin', 'Analyst']:
        return "Access Denied"

    # Run the ML prediction
    cluster_df = predict_new_crime_areas()

    if cluster_df is None or cluster_df.empty:
        return "No prediction available — not enough data."

    # Generate interactive hotspot map
    base_map = folium.Map(location=[20.0, 78.0], zoom_start=4)

    for _, row in cluster_df.iterrows():
        folium.CircleMarker(
            location=[row["Latitude"], row["Longitude"]],
            radius=8,
            color="red",
            fill=True,
            fill_opacity=0.7,
            popup=(
                f"<b>Top Crime:</b> {row['Top_Crime_Type']}<br>"
                f"<b>Crimes:</b> {row['Crime_Count']}<br>"
                f"<b>Peak Hour:</b> {row['Peak_Hour']}<br>"
                f"<b>Peak Day:</b> {row['Peak_DayOfWeek']}<br>"
                f"<b>Peak Week:</b> {row['Peak_Week']}"
            )
        ).add_to(base_map)

    # Save the map as an HTML file
    prediction_file = os.path.join("frontend", "templates", "prediction.html")
    base_map.save(prediction_file)

    print(f"Crime hotspot map saved at {prediction_file}")
    return render_template("prediction.html")

@app.route("/add_crime", methods=["GET", "POST"])
def add_crime():
    if 'user' not in session:
        return redirect(url_for("login"))

    # Restrict access to Admin & Analyst only
    user_role = users[session['user']]['role']
    if user_role not in ['Admin', 'Analyst']:
        return "Access Denied: Only Admin or Analyst can add new records."

    from database import Session
    from models import Crime
    import datetime

    if request.method == "POST":
        session_db = Session()

        try:
            new_crime = Crime(
                case_number=request.form.get("case_number"),
                date=datetime.datetime.strptime(request.form.get("date"), "%Y-%m-%dT%H:%M"),
                block=request.form.get("block"),
                iucr=request.form.get("iucr"),
                primary_type=request.form.get("primary_type"),
                description=request.form.get("description"),
                location_description=request.form.get("location_description"),
                location_category=request.form.get("location_category"),
                arrest='arrest' in request.form,
                domestic='domestic' in request.form,
                beat=request.form.get("beat"),
                district=request.form.get("district"),
                fbi_code=request.form.get("fbi_code"),
                latitude=float(request.form.get("latitude")),
                longitude=float(request.form.get("longitude")),
                year=datetime.datetime.strptime(request.form.get("date"), "%Y-%m-%dT%H:%M").year
            )

            session_db.add(new_crime)
            session_db.commit()

            #Regenerate map so the new record appears immediately
            from utils import generate_crime_map
            generate_crime_map()
            print("Crime map regenerated after adding new record.")

            message = "Crime record added successfully."
            
           
        except Exception as e:
            session_db.rollback()
            message = f"Error: {str(e)}"
        finally:
            session_db.close()

        return f"""
        <h3>{message}</h3>
        <a href='/dashboard'>Back to Dashboard</a> | 
        <a href='/map'>View Map</a>
        """

    return render_template("add_crime.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))






if __name__ == "__main__": 
    app.run(debug=True)