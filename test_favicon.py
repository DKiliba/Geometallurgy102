#!/usr/bin/env python3
"""
Simple favicon test
"""

from flask import Flask, send_from_directory
import os

app = Flask(__name__)

@app.route('/favicon.ico')
def favicon():
    return send_from_directory('static', 'favicon.ico', mimetype='image/vnd.microsoft.icon')

@app.route('/')
def test():
    return '''
    <html>
    <head>
        <title>Favicon Test</title>
        <link rel="icon" href="/favicon.ico?v=2">
    </head>
    <body>
        <h1>Favicon Test</h1>
        <p>Check the browser tab for the blue cubic icon!</p>
        <p>Favicon file exists: {}</p>
    </body>
    </html>
    '''.format(os.path.exists('static/favicon.ico'))

if __name__ == '__main__':
    print('🧪 Testing favicon locally...')
    print('📁 Favicon file exists:', os.path.exists('static/favicon.ico'))
    print('🌐 Open: http://localhost:5001')
    app.run(debug=True, port=5001)
