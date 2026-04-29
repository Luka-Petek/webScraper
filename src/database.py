import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql://scraper:scraper@postgres:5432/webscraper"
)

engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_recycle=3600,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def query(sql, params=None):
    """
    Izvaja SQL ukaze. Avtomatsko zazna, ali gre za SELECT (vrne podatke)
    ali za INSERT/UPDATE (izvede COMMIT).
    """
    with SessionLocal() as session:
        try:
            statement = text(sql)
            
            if params:
                if isinstance(params, list) and len(params) > 0:
                    result = session.execute(statement, params[0] if len(params) == 1 else params)
                else:
                    result = session.execute(statement, params)
            else:
                result = session.execute(statement)

            if sql.strip().upper().startswith("SELECT"):
                return [dict(row._mapping) for row in result.fetchall()]
            
            session.commit()
            
            try:
                last_id = result.scalar()
                return [{"id": last_id}] if last_id else {"status": "success"}
            except:
                return {"status": "success"}

        except Exception as e:
            session.rollback() 
            print(f"SQL NAPAKA: {e}")
            raise e

def check_database():
    """Preveri, če baza diha."""
    try:
        res = query("SELECT now() AS current_time")
        return res[0] if res else None
    except:
        return None