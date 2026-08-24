import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

try:
    conn = psycopg2.connect(dbname="postgres", user="postgres", password="", host="127.0.0.1", port=5432)
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    print("Connected as postgres user.")
    cur = conn.cursor()
    
    # Create user if not exists
    cur.execute("SELECT 1 FROM pg_roles WHERE rolname='kavan_user'")
    if not cur.fetchone():
        print("Creating user kavan_user...")
        cur.execute("CREATE USER kavan_user WITH PASSWORD 'kavan_secure_password'")
    else:
        print("User kavan_user already exists, updating password.")
        cur.execute("ALTER USER kavan_user WITH PASSWORD 'kavan_secure_password'")
        
    # Drop database to reset migrations
    print("Dropping database kavan_db...")
    cur.execute("SELECT pg_terminate_backend(pg_stat_activity.pid) FROM pg_stat_activity WHERE pg_stat_activity.datname = 'kavan_db' AND pid <> pg_backend_pid()")
    cur.execute("DROP DATABASE IF EXISTS kavan_db")
    print("Creating database kavan_db...")
    cur.execute("CREATE DATABASE kavan_db")
        
    cur.execute("GRANT ALL PRIVILEGES ON DATABASE kavan_db TO kavan_user")
    cur.execute("ALTER DATABASE kavan_db OWNER TO kavan_user")
    print("Postgres setup complete!")
    conn.close()
except Exception as e:
    print(f"Failed: {e}")
