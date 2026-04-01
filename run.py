"""
Job Portal Application Runner
"""
import os
import sys

# Add the jobportal directory to sys.path
jobportal_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, jobportal_dir)

# Change to jobportal directory so relative imports work
os.chdir(jobportal_dir)

from app import create_app

# Get configuration from environment or use default
config_name = os.environ.get('FLASK_ENV', 'development')
app = create_app(config_name)

if __name__ == '__main__':
    # Run the development server
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )
