# In prod.py
import os
SECRET_KEY = os.environ.get('SECRET_KEY')  # Read from environment