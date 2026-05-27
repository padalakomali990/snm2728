from itsdangerous import URLSafeTimedSerializer
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

secret_key = os.getenv('STOKEN_SECRET_KEY', 'codesnm')

def endata(data):
    """Serialize and sign data for secure URL transmission"""
    serializer = URLSafeTimedSerializer(secret_key)
    return serializer.dumps(data, salt='Extrasnm')

def dndata(data):
    """Deserialize and verify signed data from URLs"""
    serializer = URLSafeTimedSerializer(secret_key)
    return serializer.loads(data, salt='Extrasnm')