from sqlalchemy import Column, Integer, String, Float, Text
from database import Base


class ICPModelDB(Base):
    __tablename__ = "icp"

    id = Column(Integer, primary_key=True, index=True)
    company_size = Column(String)
    industry = Column(String)
    region = Column(String)
    budget_range = Column(String)
    use_case = Column(String)


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    overall_alignment = Column(Float)
    status = Column(String)
    root_cause = Column(Text)