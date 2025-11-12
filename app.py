from flask import Flask, render_template, request, session, jsonify
import requests
import json
from datetime import datetime
import time

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'

# Координаты городов Узбекистана для API погоды
CITY_COORDINATES = {
    'Ташкент': {'lat': 41.2995, 'lon': 69.2401, 'name': 'Tashkent'},
    'Самарканд': {'lat': 39.6542, 'lon': 66.9597, 'name': 'Samarkand'},
    'Бухара': {'lat': 39.7756, 'lon': 64.4286, 'name': 'Bukhara'},
    'Наманган': {'lat': 40.9983, 'lon': 71.6726, 'name': 'Namangan'},
    'Андижан': {'lat': 40.7831, 'lon': 72.3440, 'name': 'Andijan'},
    'Хива': {'lat': 41.3783, 'lon': 60.3619, 'name': 'Khiva'},
    'Фергана': {'lat': 40.3842, 'lon': 71.7842, 'name': 'Fergana'},
    'Навои': {'lat': 40.1039, 'lon': 65.3689, 'name': 'Navoi'}
}

# Соответствие вилоятов городам для погоды
REGION_TO_CITY = {
    'Ташкент': 'Ташкент',
    'Самарканд': 'Самарканд',
    'Бухара': 'Бухара',
    'Наманган': 'Наманган',
    'Фергана': 'Фергана',
    'Хорезм': 'Хива',
    'Кашкадарья': 'Самарканд',  # Ближайший крупный город
    'Сурхандарья': 'Самарканд'  # Ближайший крупный город
}

# Координаты для времени намаза
PRAYER_COORDINATES = {
    'Ташкент': {'lat': 41.2995, 'lon': 69.2401},
    'Самарканд': {'lat': 39.6542, 'lon': 66.9597},
    'Бухара': {'lat': 39.7756, 'lon': 64.4286},
    'Наманган': {'lat': 40.9983, 'lon': 71.6726},
    'Фергана': {'lat': 40.3842, 'lon': 71.7842},
    'Хорезм': {'lat': 41.3783, 'lon': 60.3619},
    'Кашкадарья': {'lat': 38.8606, 'lon': 65.7892},
    'Сурхандарья': {'lat': 38.8606, 'lon': 67.5709}
}

# Кэш для данных (обновляется каждые 5 минут)
cache = {
    'weather': {},
    'prayer': {},
    'exchange_rates': {},
    'crypto_rates': {},
    'last_update': {}
}

def get_weather_data(city_name):
    """Получение данных о погоде из бесплатного API wttr.in"""
    if city_name not in CITY_COORDINATES:
        return None
    
    # Проверяем кэш
    cache_key = f'weather_{city_name}'
    if cache_key in cache['weather']:
        cached_time = cache['weather'][cache_key].get('cached_at', 0)
        if time.time() - cached_time < 300:  # 5 минут
            return cache['weather'][cache_key].get('data')
    
    try:
        city_data = CITY_COORDINATES[city_name]
        
        # Используем бесплатный API wttr.in (не требует ключа)
        url = f"https://wttr.in/{city_data['name']}?format=j1&lang=ru"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            current = data['current_condition'][0]
            
            # Получаем описание погоды
            desc = current.get('lang_ru', [{}])[0].get('value', '') if current.get('lang_ru') else current.get('weatherDesc', [{}])[0].get('value', 'Облачно')
            if not desc:
                desc = 'Облачно'
            
            weather_data = {
                'temp': int(current['temp_C']),
                'desc': desc.capitalize(),
                'wind': round(float(current['windspeedKmph']) / 3.6, 1)  # км/ч в м/с
            }
            
            cache['weather'][cache_key] = {'data': weather_data, 'cached_at': time.time()}
            return weather_data
    except Exception as e:
        print(f"Weather API error: {e}")
    
    return None

def get_prayer_times(region_name):
    """Получение времени намаза из Aladhan API"""
    if region_name not in PRAYER_COORDINATES:
        return None
    
    # Проверяем кэш
    cache_key = f'prayer_{region_name}'
    if cache_key in cache['prayer']:
        cached_time = cache['prayer'][cache_key].get('cached_at', 0)
        if time.time() - cached_time < 3600:  # 1 час
            return cache['prayer'][cache_key].get('data')
    
    try:
        coords = PRAYER_COORDINATES[region_name]
        today = datetime.now()
        url = "http://api.aladhan.com/v1/timings"
        params = {
            'latitude': coords['lat'],
            'longitude': coords['lon'],
            'method': 3,  # Метод расчета (3 - Muslim World League)
            'day': today.day,
            'month': today.month,
            'year': today.year
        }
        
        response = requests.get(url, params=params, timeout=5)
        if response.status_code == 200:
            data = response.json()
            timings = data['data']['timings']
            
            prayer_times = {
                'bomdod': timings['Fajr'][:5],  # Fajr
                'peshin': timings['Dhuhr'][:5],  # Dhuhr
                'asr': timings['Asr'][:5],  # Asr
                'shom': timings['Maghrib'][:5],  # Maghrib
                'hufton': timings['Isha'][:5]  # Isha
            }
            
            cache['prayer'][cache_key] = {'data': prayer_times, 'cached_at': time.time()}
            return prayer_times
    except Exception as e:
        print(f"Prayer times API error: {e}")
    
    return None

def get_exchange_rates():
    """Получение курсов фиатных валют"""
    cache_key = 'exchange_rates'
    if cache_key in cache['exchange_rates']:
        cached_time = cache['exchange_rates'][cache_key].get('cached_at', 0)
        if time.time() - cached_time < 300:  # 5 минут
            return cache['exchange_rates'][cache_key].get('data')
    
    try:
        # Бесплатный API exchangerate-api.com
        url = "https://api.exchangerate-api.com/v4/latest/USD"
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            data = response.json()
            rates = data['rates']
            
            # Конвертируем в UZS (если доступен)
            usd_to_uzs = rates.get('UZS', 12100)  # Fallback значение
            
            exchange_rates = {
                'USD': usd_to_uzs,
                'EUR': rates.get('EUR', 0.92) * usd_to_uzs,
                'RUB': rates.get('RUB', 90) * usd_to_uzs
            }
            
            cache['exchange_rates'][cache_key] = {'data': exchange_rates, 'cached_at': time.time()}
            return exchange_rates
    except Exception as e:
        print(f"Exchange rates API error: {e}")
    
    return None

def get_crypto_rates():
    """Получение курсов криптовалют из CoinGecko API"""
    cache_key = 'crypto_rates'
    if cache_key in cache['crypto_rates']:
        cached_time = cache['crypto_rates'][cache_key].get('cached_at', 0)
        if time.time() - cached_time < 300:  # 5 минут
            return cache['crypto_rates'][cache_key].get('data')
    
    try:
        # CoinGecko бесплатный API
        url = "https://api.coingecko.com/api/v3/simple/price"
        params = {
            'ids': 'bitcoin,ethereum,tether',
            'vs_currencies': 'usd'
        }
        response = requests.get(url, params=params, timeout=5)
        if response.status_code == 200:
            data = response.json()
            
            # Получаем курс USD к UZS
            usd_rates = get_exchange_rates()
            usd_to_uzs = usd_rates['USD'] if usd_rates else 12100
            
            crypto_rates = {
                'BTC': data['bitcoin']['usd'] * usd_to_uzs,
                'ETH': data['ethereum']['usd'] * usd_to_uzs,
                'USDT': data['tether']['usd'] * usd_to_uzs
            }
            
            cache['crypto_rates'][cache_key] = {'data': crypto_rates, 'cached_at': time.time()}
            return crypto_rates
    except Exception as e:
        print(f"Crypto rates API error: {e}")
    
    return None

def get_currency_pair_rate(pair):
    """Получение курса валютной пары"""
    try:
        if '/' not in pair:
            return None
        
        base, quote = pair.split('/')
        
        # Для пар с USD
        if base == 'USD':
            rates = get_exchange_rates()
            if rates and quote in rates:
                # Если quote в UZS, возвращаем курс напрямую
                if quote == 'EUR':
                    # Получаем курс EUR/USD
                    url = "https://api.exchangerate-api.com/v4/latest/USD"
                    response = requests.get(url, timeout=5)
                    if response.status_code == 200:
                        data = response.json()
                        return 1 / data['rates'].get('EUR', 0.92)
                elif quote == 'RUB':
                    url = "https://api.exchangerate-api.com/v4/latest/USD"
                    response = requests.get(url, timeout=5)
                    if response.status_code == 200:
                        data = response.json()
                        return 1 / data['rates'].get('RUB', 90)
        
        # Для криптопар
        if base == 'BTC' and quote == 'USDT':
            crypto_rates = get_crypto_rates()
            if crypto_rates:
                btc_usd = crypto_rates['BTC'] / (get_exchange_rates()['USD'] if get_exchange_rates() else 12100)
                usdt_usd = crypto_rates['USDT'] / (get_exchange_rates()['USD'] if get_exchange_rates() else 12100)
                return btc_usd / usdt_usd if usdt_usd > 0 else None
        
        # Для EUR/RUB
        if base == 'EUR' and quote == 'RUB':
            url = "https://api.exchangerate-api.com/v4/latest/EUR"
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                return data['rates'].get('RUB', None)
        
        # Для других пар
        url = f"https://api.exchangerate-api.com/v4/latest/{base}"
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            data = response.json()
            return data['rates'].get(quote, None)
    except Exception as e:
        print(f"Currency pair API error: {e}")
    
    return None

@app.route('/', methods=['GET', 'POST'])
def index():
    # Инициализация переменных из сессии
    weather_region = session.get('weather_region')
    weather_data = session.get('weather_data')
    prayer_region = session.get('prayer_region')
    prayer_times = session.get('prayer_times')
    asset_category = session.get('asset_category')
    asset_name = session.get('asset_name')
    asset_rate = session.get('asset_rate')
    calc_amount = session.get('calc_amount')
    calc_from = session.get('calc_from')
    calc_to = session.get('calc_to')
    calc_result = session.get('calc_result')
    
    if request.method == 'POST':
        # Погода
        if 'weather_region' in request.form:
            new_weather_region = request.form.get('weather_region')
            if new_weather_region:
                weather_region = new_weather_region
                weather_data = get_weather_data(weather_region)
                if weather_data:
                    session['weather_data'] = weather_data
                    session['weather_region'] = weather_region
                else:
                    # Fallback на тестовые данные
                    weather_data = {'temp': 24, 'desc': 'Данные временно недоступны', 'wind': 0}
                    session['weather_data'] = weather_data
                    session['weather_region'] = weather_region
        else:
            weather_data = session.get('weather_data')
        
        # Намаз
        if 'prayer_region' in request.form:
            new_prayer_region = request.form.get('prayer_region')
            if new_prayer_region:
                prayer_region = new_prayer_region
                prayer_times = get_prayer_times(prayer_region)
                if prayer_times:
                    session['prayer_times'] = prayer_times
                    session['prayer_region'] = prayer_region
                else:
                    # Fallback на тестовые данные
                    prayer_times = {'bomdod': '05:10', 'peshin': '12:35', 'asr': '16:15', 'shom': '18:58', 'hufton': '20:10'}
                    session['prayer_times'] = prayer_times
                    session['prayer_region'] = prayer_region
                
        else:
            prayer_times = session.get('prayer_times')
        
        # Курсы активов
        if 'asset_category' in request.form:
            new_asset_category = request.form.get('asset_category')
            if new_asset_category:
                asset_category = new_asset_category
                session['asset_category'] = asset_category
        
        if 'asset_name' in request.form:
            new_asset_name = request.form.get('asset_name')
            if new_asset_name:
                asset_name = new_asset_name
                session['asset_name'] = asset_name
        
        # Получаем курс актива
        if asset_category and asset_name:
            if asset_category == 'Фиат':
                rates = get_exchange_rates()
                if rates and asset_name in rates:
                    asset_rate = rates[asset_name]
                    session['asset_rate'] = asset_rate
                else:
                    asset_rate = session.get('asset_rate')
            elif asset_category == 'Крипто':
                crypto_rates = get_crypto_rates()
                if crypto_rates and asset_name in crypto_rates:
                    asset_rate = crypto_rates[asset_name]
                    session['asset_rate'] = asset_rate
                else:
                    asset_rate = session.get('asset_rate')
            elif asset_category == 'Валютные пары':
                pair_rate = get_currency_pair_rate(asset_name)
                if pair_rate:
                    asset_rate = pair_rate
                    session['asset_rate'] = asset_rate
                else:
                    asset_rate = session.get('asset_rate')
        else:
            asset_rate = session.get('asset_rate')
        
        # Калькулятор
        if 'calc_amount' in request.form:
            new_calc_amount = request.form.get('calc_amount')
            if new_calc_amount:
                calc_amount = new_calc_amount
                session['calc_amount'] = calc_amount
        
        if 'calc_from' in request.form:
            new_calc_from = request.form.get('calc_from')
            if new_calc_from:
                calc_from = new_calc_from
                session['calc_from'] = calc_from
        
        if 'calc_to' in request.form:
            new_calc_to = request.form.get('calc_to')
            if new_calc_to:
                calc_to = new_calc_to
                session['calc_to'] = calc_to
        
        # Расчет калькулятора
        if calc_amount and calc_from and calc_to:
            try:
                amount = float(calc_amount)
                
                # Получаем актуальные курсы
                all_rates = {}
                
                # Фиатные валюты
                fiat_rates = get_exchange_rates()
                if fiat_rates:
                    all_rates.update(fiat_rates)
                
                # Криптовалюты
                crypto_rates = get_crypto_rates()
                if crypto_rates:
                    all_rates.update(crypto_rates)
                
                # UZS всегда равен 1
                all_rates['UZS'] = 1.0
                
                if calc_from in all_rates and calc_to in all_rates:
                    from_rate = all_rates[calc_from]
                    to_rate = all_rates[calc_to]
                    result = (amount * from_rate) / to_rate
                    calc_result = result
                    session['calc_result'] = calc_result
            except ValueError:
                calc_result = session.get('calc_result')
        else:
            calc_result = session.get('calc_result')
    
    return render_template('index.html',
                         weather_region=weather_region,
                         weather_data=weather_data,
                         prayer_region=prayer_region,
                         prayer_times=prayer_times,
                         asset_category=asset_category,
                         asset_name=asset_name,
                         asset_rate=asset_rate,
                         calc_amount=calc_amount,
                         calc_from=calc_from,
                         calc_to=calc_to,
                         calc_result=calc_result)

@app.route('/api/rates')
def api_rates():
    """API endpoint для получения актуальных курсов валют"""
    rates = get_exchange_rates()
    if not rates:
        rates = {'USD': 12110.84, 'EUR': 13125.04, 'RUB': 142.84}
    return jsonify(rates)

if __name__ == '__main__':
    app.run(debug=True)
