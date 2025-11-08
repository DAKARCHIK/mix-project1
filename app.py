from flask import Flask, render_template, request, session

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'

# Тестовые данные для погоды
WEATHER_DATA = {
    'Ташкент': {'temp': 24, 'desc': 'Переменная облачность', 'wind': 3.5},
    'Самарканд': {'temp': 26, 'desc': 'Ясно', 'wind': 2.8},
    'Бухара': {'temp': 28, 'desc': 'Солнечно', 'wind': 4.2},
    'Наманган': {'temp': 5, 'desc': 'Облачно', 'wind': 3.1},
    'Андижан': {'temp': 25, 'desc': 'Ясно', 'wind': 2.5},
    'Хива': {'temp': 30, 'desc': 'Солнечно', 'wind': 3.8},
    'Фергана': {'temp': 23, 'desc': 'Переменная облачность', 'wind': 2.9},
    'Навои': {'temp': 27, 'desc': 'Ясно', 'wind': 3.3}
}

# Тестовые данные для намаза
PRAYER_TIMES = {
    'Ташкент': {'bomdod': '05:10', 'peshin': '12:35', 'asr': '16:15', 'shom': '18:58', 'hufton': '20:10'},
    'Самарканд': {'bomdod': '05:15', 'peshin': '12:40', 'asr': '16:20', 'shom': '19:03', 'hufton': '20:15'},
    'Бухара': {'bomdod': '05:12', 'peshin': '12:38', 'asr': '16:18', 'shom': '19:00', 'hufton': '20:12'},
    'Наманган': {'bomdod': '05:08', 'peshin': '12:33', 'asr': '16:13', 'shom': '18:56', 'hufton': '20:08'},
    'Фергана': {'bomdod': '05:09', 'peshin': '12:34', 'asr': '16:14', 'shom': '18:57', 'hufton': '20:09'},
    'Хорезм': {'bomdod': '05:11', 'peshin': '12:36', 'asr': '16:16', 'shom': '18:59', 'hufton': '20:11'},
    'Кашкадарья': {'bomdod': '05:13', 'peshin': '12:39', 'asr': '16:19', 'shom': '19:01', 'hufton': '20:13'},
    'Сурхандарья': {'bomdod': '05:14', 'peshin': '12:40', 'asr': '16:20', 'shom': '19:02', 'hufton': '20:14'}
}

# Тестовые курсы валют
EXCHANGE_RATES = {
    'Фиат': {
        'USD': 12110.84,
        'EUR': 13150.25,
        'RUB': 135.50
    },
    'Крипто': {
        'BTC': 87000000,
        'ETH': 2850000,
        'USDT': 12100.00
    },
    'Валютные пары': {
        'USD/EUR': 0.92,
        'BTC/USDT': 7188.43,
        'EUR/RUB': 101.4
    }
}

# Курсы для калькулятора (в UZS)
CALCULATOR_RATES = {
    'USD': 12110.84,
    'EUR': 13150.25,
    'RUB': 135.50,
    'BTC': 87000000,
    'ETH': 2850000,
    'USDT': 12100.00,
    'UZS': 1.0
}

@app.route('/', methods=['GET', 'POST'])
def index():
    # Инициализация переменных из сессии или POST данных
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
        # Обновляем значения из формы, сохраняя старые из сессии для полей, которых нет в форме
        # Погода
        if 'weather_region' in request.form:
            new_weather_region = request.form.get('weather_region')
            if new_weather_region:
                weather_region = new_weather_region
                if weather_region in WEATHER_DATA:
                    weather_data = WEATHER_DATA[weather_region]
                    session['weather_data'] = weather_data
                session['weather_region'] = weather_region
        else:
            # Сохраняем старое значение из сессии
            weather_data = session.get('weather_data')
        
        # Намаз
        if 'prayer_region' in request.form:
            new_prayer_region = request.form.get('prayer_region')
            if new_prayer_region:
                prayer_region = new_prayer_region
                if prayer_region in PRAYER_TIMES:
                    prayer_times = PRAYER_TIMES[prayer_region]
                    session['prayer_times'] = prayer_times
                session['prayer_region'] = prayer_region
        else:
            # Сохраняем старое значение из сессии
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
        
        # Обновляем курс только если оба поля заполнены
        if asset_category and asset_name:
            if asset_category in EXCHANGE_RATES and asset_name in EXCHANGE_RATES[asset_category]:
                asset_rate = EXCHANGE_RATES[asset_category][asset_name]
                session['asset_rate'] = asset_rate
        else:
            # Сохраняем старое значение из сессии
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
        
        # Обновляем результат калькулятора только если все поля заполнены
        if calc_amount and calc_from and calc_to:
            try:
                amount = float(calc_amount)
                if calc_from in CALCULATOR_RATES and calc_to in CALCULATOR_RATES:
                    # Конвертация через UZS
                    from_rate = CALCULATOR_RATES[calc_from]
                    to_rate = CALCULATOR_RATES[calc_to]
                    result = (amount * from_rate) / to_rate
                    calc_result = result
                    session['calc_result'] = calc_result
            except ValueError:
                calc_result = session.get('calc_result')
        else:
            # Сохраняем старое значение из сессии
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

if __name__ == '__main__':
    app.run(debug=True)

