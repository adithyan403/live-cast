from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import requests
import os
from ddgs import DDGS
import random
from datetime import datetime

app = Flask(__name__)
CORS(app)

PORT = int(os.environ.get('PORT', 3000))

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/api/news', methods=['GET'])
def get_news():
    area = request.args.get('area', 'Mumbai')
    try:
        ddgs = DDGS()
        results = list(ddgs.news(f"{area} local news english", max_results=5))
        news_data = []
        for r in results:
            news_data.append({
                'headline': r.get('title', 'Local News'),
                'summary': r.get('body', '')[:150] + '...',
                'category': r.get('source', 'News Source'),
                'timeAgo': r.get('date', '')[:10]
            })
        if not news_data:
            news_data.append({'headline': 'No recent local news found', 'summary': 'Searching web layers yielded no immediate anomalies.', 'category': 'SYSTEM', 'timeAgo': 'Just now'})
        return jsonify(news_data)
    except Exception as e:
        print('News Error:', e)
        return jsonify([]), 500

@app.route('/api/weather', methods=['GET'])
def get_weather():
    lat = request.args.get('lat', '19.0760')
    lon = request.args.get('lon', '72.8777')
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m&daily=weather_code,temperature_2m_max,temperature_2m_min&timezone=auto"
        response = requests.get(url).json()
        current = response.get('current', {})
        
        # very basic weather code mapping
        wcode = current.get('weather_code', 0)
        condition = "Clear"
        if wcode > 0: condition = "Cloudy"
        if wcode > 50: condition = "Rainy"
        if wcode > 70: condition = "Snow"
        if wcode >= 95: condition = "Thunderstorm"
        
        advisory = ""
        if current.get('wind_speed_10m', 0) > 40: advisory = "High Wind Warning"
        if wcode >= 95: advisory = "Severe Thunderstorm Warning"
        
        data = {
            'temp': f"{current.get('temperature_2m', '--')}°C",
            'feelsLike': f"{current.get('apparent_temperature', '--')}°C",
            'condition': condition,
            'humidity': f"{current.get('relative_humidity_2m', '--')}%",
            'wind': f"{current.get('wind_speed_10m', '--')} km/h",
            'forecast': f"High: {response.get('daily', {}).get('temperature_2m_max', ['--'])[0]}°C, Low: {response.get('daily', {}).get('temperature_2m_min', ['--'])[0]}°C today.",
            'advisory': advisory
        }
        return jsonify(data)
    except Exception as e:
        print('Weather Error:', e)
        return jsonify({'error': str(e)}), 500

@app.route('/api/traffic', methods=['GET'])
def get_traffic():
    area = request.args.get('area', 'Mumbai')
    lat_str = request.args.get('lat', '19.0760')
    lon_str = request.args.get('lon', '72.8777')
    
    try:
        lat = float(lat_str)
        lon = float(lon_str)
    except:
        lat, lon = 19.0760, 72.8777

    roads = [f"Main Highway {area}", f"Central Avenue {area}", "Downtown Crossroad", "North Ring Road", "Airport Expressway"]
    traffic_data = []
    
    for r in random.sample(roads, 3):
        status = random.choice(["clear", "moderate", "heavy"])
        detail = {
            "clear": "Traffic flowing at normal speed.",
            "moderate": "Slight delays, moving at reduced speed.",
            "heavy": "Significant congestion detected. Expect delays of 15-20 minutes."
        }[status]
        
        # Generate random coordinates near the center point for plotting
        t_lat = lat + random.uniform(-0.02, 0.02)
        t_lon = lon + random.uniform(-0.02, 0.02)
        
        traffic_data.append({
            'road': r,
            'status': status.capitalize(),
            'detail': detail,
            'lat': t_lat,
            'lon': t_lon
        })
    return jsonify(traffic_data)

@app.route('/api/shops', methods=['GET'])
def get_shops():
    lat = request.args.get('lat', '19.0760')
    lon = request.args.get('lon', '72.8777')
    try:
        # OpenStreetMap Overpass API
        query = f"[out:json];node(around:2000,{lat},{lon})[amenity~\"hospital|pharmacy|bank|fuel|restaurant\"];out 8;"
        res = requests.post("https://overpass-api.de/api/interpreter", data=query).json()
        
        shops = []
        hour = datetime.now().hour
        
        for node in res.get('elements', []):
            tags = node.get('tags', {})
            name = tags.get('name', 'Local Facility')
            if name == 'Local Facility': continue
            
            # Simple open/closed logic based on time
            is_open = True
            hours_str = "24/7"
            
            stype = tags.get('amenity', 'shop').capitalize()
            if stype == "Bank":
                is_open = (9 <= hour < 17)
                hours_str = "09:00 - 17:00"
            elif stype == "Pharmacy":
                is_open = (8 <= hour < 22)
                hours_str = "08:00 - 22:00"
            elif stype == "Restaurant":
                is_open = (11 <= hour < 23)
                hours_str = "11:00 - 23:00"
                
            shops.append({
                'name': name,
                'type': stype,
                'isOpen': is_open,
                'hours': hours_str,
                'lat': node.get('lat'),
                'lon': node.get('lon')
            })
            
        if not shops:
            shops.append({'name': 'Sector Gateway Array', 'type': 'VIRTUAL', 'isOpen': True, 'hours': '24/7', 'lat': lat, 'lon': lon})
            
        return jsonify(shops)
    except Exception as e:
        print('Shops Error:', e)
        return jsonify([]), 500

@app.route('/api/events', methods=['GET'])
def get_events():
    area = request.args.get('area', 'Mumbai')
    lat_str = request.args.get('lat', '19.0760')
    lon_str = request.args.get('lon', '72.8777')
    
    try:
        lat = float(lat_str)
        lon = float(lon_str)
    except:
        lat, lon = 19.0760, 72.8777

    try:
        ddgs = DDGS()
        results = list(ddgs.text(f"upcoming events festivals in {area} this week", max_results=4))
        events_data = []
        for r in results:
            e_lat = lat + random.uniform(-0.03, 0.03)
            e_lon = lon + random.uniform(-0.03, 0.03)
            events_data.append({
                'title': r.get('title', 'Local Event')[:50],
                'date': 'Upcoming',
                'location': area.upper(),
                'description': r.get('body', '')[:120] + '...',
                'type': 'Public Event',
                'lat': e_lat,
                'lon': e_lon
            })
        if not events_data:
            events_data.append({'title': 'No major events detected in web arrays', 'date': 'N/A', 'location': area, 'description': 'Grid is quiet.', 'type': 'SYSTEM', 'lat': lat, 'lon': lon})
        return jsonify(events_data)
    except Exception as e:
        print('Events Error:', e)
        return jsonify([]), 500

if __name__ == '__main__':
    app.run(port=PORT, debug=True)
