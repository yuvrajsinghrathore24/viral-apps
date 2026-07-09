import os
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime
from urllib.parse import urlparse

DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql://postgres:yuvraj%402003@localhost:5432/viral-apps"
)

def get_connection():
    """Establish and return a database connection."""
    try:
        conn = psycopg2.connect(DATABASE_URL, connect_timeout=5)
        return conn
    except Exception as e:
        # If database does not exist, try to initialize it first
        if "does not exist" in str(e):
            print("[DATABASE] Database does not exist. Running auto-initialization...")
            init_db()
            try:
                conn = psycopg2.connect(DATABASE_URL, connect_timeout=5)
                return conn
            except Exception as retry_e:
                print(f"[DATABASE WARNING] Failed to connect to PostgreSQL on retry: {retry_e}")
        else:
            print(f"[DATABASE WARNING] Failed to connect to PostgreSQL: {e}")
        return None

def init_db():
    """Automatically create the database and verify table schema."""
    # 1. Connect to default 'postgres' database to ensure the target database exists
    try:
        parsed = urlparse(DATABASE_URL)
        # Reconstruct connection string for default postgres database
        postgres_db_url = parsed._replace(path='/postgres').geturl()
        
        # Connect to postgres db (needs autocommit to run CREATE DATABASE)
        tmp_conn = psycopg2.connect(postgres_db_url, connect_timeout=5)
        tmp_conn.autocommit = True
        
        target_db = parsed.path.lstrip('/')
        if not target_db:
            target_db = "viral-apps"
            
        with tmp_conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (target_db,))
            exists = cur.fetchone()
            if not exists:
                print(f"[DATABASE] Creating database '{target_db}'...")
                cur.execute(f'CREATE DATABASE "{target_db}"')
                print(f"[DATABASE] Database '{target_db}' created successfully.")
        tmp_conn.close()
    except Exception as e:
        print(f"[DATABASE WARNING] Could not verify/create database '{DATABASE_URL}': {e}")

    # 2. Establish normal connection and create the table
    conn = get_connection()
    if not conn:
        print("[DATABASE WARNING] Skipping table initialization due to connection failure.")
        return
        
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS predictions (
                    id SERIAL PRIMARY KEY,
                    app_id VARCHAR(255) NOT NULL,
                    app_name VARCHAR(255) NOT NULL,
                    platform VARCHAR(50) NOT NULL,
                    install_tier VARCHAR(100) NOT NULL,
                    will_hit_1m BOOLEAN NOT NULL,
                    confidence REAL NOT NULL,
                    positive_pct REAL NOT NULL,
                    neutral_pct REAL NOT NULL,
                    negative_pct REAL NOT NULL,
                    overall_sentiment VARCHAR(50) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.commit()
            print("[DATABASE] Predictions table verified/created successfully.")
    except Exception as e:
        print(f"[DATABASE ERROR] Failed to initialize table: {e}")
        conn.rollback()
    finally:
        conn.close()

def log_prediction(app_id: str, app_name: str, platform: str, ml_res: dict, sent_res: dict) -> bool:
    """Insert prediction details into PostgreSQL."""
    conn = get_connection()
    if not conn:
        return False
        
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO predictions (
                    app_id, app_name, platform, install_tier, will_hit_1m, confidence, 
                    positive_pct, neutral_pct, negative_pct, overall_sentiment
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                app_id,
                app_name,
                platform,
                ml_res.get("tier_label", "Unknown"),
                bool(ml_res.get("will_hit_1m", False)),
                float(ml_res.get("confidence", 0.0)) / 100.0, # Convert % back to decimal
                float(sent_res.get("positive_pct", 0.0)),
                float(sent_res.get("neutral_pct", 0.0)),
                float(sent_res.get("negative_pct", 0.0)),
                sent_res.get("overall", "Neutral")
            ))
            conn.commit()
            print(f"[DATABASE] Logged prediction for {app_id} successfully.")
            return True
    except Exception as e:
        print(f"[DATABASE ERROR] Failed to log prediction: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()
