from sqlalchemy import Column, Integer,String,Text,DateTime, Boolean,Float
from sqlalchemy.ext.declarative import declarative_base

Base=declarative_base()

class User(Base):
    __tablename__="users"
    id=Column(Integer,primary_key=True)
    name=Column(String,nullable=False)
    email=Column(String,unique=True,nullable=False)
    role=Column(String,nullable=False)
    password=Column(String,nullable=False)
    
    
class Crime(Base):
    __tablename__="crimes"
    id = Column(Integer, primary_key=True)
    case_number = Column(String)
    date = Column(DateTime)
    block = Column(String)
    iucr = Column(String)
    primary_type = Column(String)
    description = Column(String)
    location_description = Column(String)
    location_category = Column(String)  
    arrest = Column(Boolean)
    domestic = Column(Boolean)
    beat = Column(Integer)
    district = Column(Float)
    fbi_code = Column(String)
    x_coordinate = Column(Float)
    y_coordinate = Column(Float)
    year = Column(Integer)
    updated_on = Column(DateTime)
    latitude = Column(Float)
    longitude = Column(Float)
    
     