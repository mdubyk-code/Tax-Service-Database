import os
import psycopg2
from dotenv import load_dotenv

#loadDB settings that are stored in the .env file
load_dotenv()

#opens and returns a connection to the supabase database
#using the values stored in the .env files
def create_connection():
    connection = psycopg2.connect(
        user=os.environ['DB_USER'],
        password=os.environ['DB_PASSWORD'],
        host=os.environ['DB_HOST'],
        port=os.environ['DB_PORT'],
        dbname=os.environ['DB_DBNAME'],
    )
    return connection