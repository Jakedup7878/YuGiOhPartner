from sqlmodel import SQLModel, create_engine, Session

DATABSE_URL = "sqlite:///./cards.db"

engine = create_engine(
    DATABSE_URL, 
    connect_args={"check_same_thread": False},
    )

def create_db():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session

