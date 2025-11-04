from database import Session
from models import Crime

s = Session()
crimes = s.query(Crime).order_by(Crime.id.desc()).limit(5).all()
for c in crimes:
    print(c.id, c.primary_type, c.latitude, c.longitude)
s.close()
