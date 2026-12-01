import os
from flask import Flask
from flask_cors import CORS
from src.routes import register_routes


app = Flask(__name__)
CORS(app)

register_routes(app)

if __name__ == '__main__':
    port = int(os.getenv('PORT', '3001'))
    debug = os.getenv('FLASK_DEBUG', 'true').lower() in ('1', 'true', 'yes')
    app.run(host='0.0.0.0', port=port, debug=debug)
