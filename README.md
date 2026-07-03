# Previsão do Tempo

Aplicação web de página única para consulta de previsão do tempo por cidade. Desenvolvida em Python com Flask, consome a API gratuita [Open-Meteo](https://open-meteo.com/) — sem necessidade de cadastro ou chave de API.

## Funcionalidades

- Busca de qualquer cidade do mundo pelo nome
- Card em destaque com o clima atual: temperatura, sensação térmica, umidade, vento, precipitação, nascer e pôr do sol
- Previsão dos próximos 5 dias em cards individuais
- Ícones animados [Meteocons](https://meteocons.com/) com variantes de dia e noite
- Interface responsiva (mobile, tablet e desktop)
- Sem reload de página — busca via AJAX

## Stack

| Camada | Tecnologia |
|---|---|
| Backend | Python 3.11+ · Flask 3.x |
| Frontend | HTML5 · CSS3 · JavaScript (vanilla) |
| API de clima | Open-Meteo (gratuita, sem chave) |
| Ícones | Meteocons via jsDelivr CDN |

## Estrutura do projeto

```
previsao_tempo/
├── app.py            # Servidor Flask e rotas
├── weather.py        # Integração com Open-Meteo (geocoding + forecast)
├── templates/
│   └── index.html    # Página única (Jinja2)
├── static/
│   ├── style.css     # Estilos responsivos
│   └── app.js        # Fetch + renderização dinâmica
├── test_weather.py   # Testes unitários (weather.py)
├── test_app.py       # Testes de integração (Flask)
├── requirements.txt
└── SPEC.md           # Especificação completa do projeto
```

## Instalação e execução

**Pré-requisito:** Python 3.11 ou superior.

```bash
# 1. Clone ou entre na pasta do projeto
cd previsao_tempo

# 2. Instale as dependências
pip install -r requirements.txt

# 3. Inicie o servidor
python app.py
```

Acesse **http://127.0.0.1:5000** no navegador.

## API interna

A aplicação expõe um endpoint JSON consumido pelo frontend:

```
GET /api/weather?city=<nome da cidade>
```

**Resposta de sucesso (200):**
```json
{
  "city": "São Paulo",
  "country": "Brasil",
  "current": {
    "temperature": 24.5,
    "feels_like": 26.1,
    "humidity": 68,
    "wind_speed": 12.3,
    "precipitation": 0.0,
    "is_day": 1,
    "description": "Parcialmente nublado",
    "icon_slug": "partly-cloudy-day",
    "sunrise": "06:15",
    "sunset": "17:48"
  },
  "forecast": [
    {
      "date": "2026-07-04",
      "weekday": "Sábado",
      "temp_max": 26.0,
      "temp_min": 18.0,
      "precipitation": 1.2,
      "wind_max": 18.0,
      "description": "Chuva leve",
      "icon_slug": "rain",
      "sunrise": "06:16",
      "sunset": "17:49"
    }
  ]
}
```

| Status | Situação |
|---|---|
| `200` | Dados retornados com sucesso |
| `400` | Parâmetro `city` ausente ou vazio |
| `404` | Cidade não encontrada |
| `502` | Falha ao comunicar com a API Open-Meteo |

## Testes

```bash
pip install pytest
pytest test_weather.py test_app.py -v
```

A suíte cobre 92 casos de teste (unitários e de integração) sem realizar chamadas reais à rede — todas as requisições HTTP são mockadas.

| Arquivo | Escopo | Testes |
|---|---|---|
| `test_weather.py` | `_parse_time`, `_resolve_wmo`, `geocode`, `get_weather` | 57 |
| `test_app.py` | `GET /`, `GET /api/weather` (sucesso e erros) | 35 |

## APIs utilizadas

| API | Endpoint | Uso |
|---|---|---|
| Open-Meteo Geocoding | `geocoding-api.open-meteo.com/v1/search` | Resolve nome da cidade em coordenadas |
| Open-Meteo Forecast | `api.open-meteo.com/v1/forecast` | Dados atuais e previsão de 6 dias |

Nenhuma API requer cadastro, autenticação ou chave.

## Licença

MIT
