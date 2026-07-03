# Especificação: Site de Previsão do Tempo

## Visão Geral

Aplicação web de página única (SPA) em Python para exibição de previsão do tempo por cidade, consumindo a API gratuita Open-Meteo. A interface deve ser responsiva, moderna e exibir o clima atual em destaque e os próximos 5 dias em cards.

---

## Stack Tecnológica

| Camada      | Tecnologia                          |
|-------------|-------------------------------------|
| Backend     | Python 3.11+ · Flask 3.x            |
| Frontend    | HTML5 · CSS3 · JavaScript (vanilla) |
| API Clima   | Open-Meteo (sem chave de API)       |
| Geocodificação | Open-Meteo Geocoding API         |
| HTTP Client | `requests` (Python)                 |

> Open-Meteo é completamente gratuita e não requer cadastro ou chave de API.

---

## Arquitetura

```
previsao_tempo/
├── app.py               # Servidor Flask + rotas
├── weather.py           # Módulo de integração com Open-Meteo
├── templates/
│   └── index.html       # Página única (Jinja2)
├── static/
│   ├── style.css        # Estilos responsivos
│   └── app.js           # Interatividade (fetch + DOM)
├── requirements.txt
└── SPEC.md
```

### Fluxo de dados

```
Usuário digita cidade
       ↓
[Frontend] POST /api/weather?city=<nome>
       ↓
[Flask] weather.py → GET Geocoding API (cidade → lat/lon)
       ↓
[Flask] weather.py → GET Forecast API (lat/lon → 7 dias de dados)
       ↓
[Flask] Serializa JSON e retorna ao frontend
       ↓
[Frontend] Renderiza card do dia atual + 5 cards dos próximos dias
```

---

## API Open-Meteo — Endpoints Utilizados

### 1. Geocodificação (cidade → coordenadas)

```
GET https://geocoding-api.open-meteo.com/v1/search
    ?name=<cidade>
    &count=1
    &language=pt
    &format=json
```

**Campos extraídos da resposta:**
- `results[0].name` — Nome oficial da cidade
- `results[0].country` — País
- `results[0].latitude`
- `results[0].longitude`
- `results[0].timezone`

### 2. Previsão do Tempo

```
GET https://api.open-meteo.com/v1/forecast
    ?latitude=<lat>
    &longitude=<lon>
    &current=temperature_2m,relative_humidity_2m,apparent_temperature,
              weather_code,wind_speed_10m,precipitation
    &daily=weather_code,temperature_2m_max,temperature_2m_min,
           precipitation_sum,wind_speed_10m_max,sunrise,sunset
    &timezone=<timezone>
    &forecast_days=6
    &wind_speed_unit=kmh
```

**Campos `current` utilizados:**

| Campo                   | Descrição                        |
|-------------------------|----------------------------------|
| `temperature_2m`        | Temperatura atual (°C)           |
| `apparent_temperature`  | Sensação térmica (°C)            |
| `relative_humidity_2m`  | Umidade relativa (%)             |
| `weather_code`          | Código WMO do tempo              |
| `wind_speed_10m`        | Velocidade do vento (km/h)       |
| `precipitation`         | Precipitação na hora atual (mm)  |

**Campos `daily` utilizados (índices 0 a 5):**

| Campo                    | Descrição                         |
|--------------------------|-----------------------------------|
| `weather_code`           | Código WMO do dia                 |
| `temperature_2m_max`     | Temperatura máxima (°C)           |
| `temperature_2m_min`     | Temperatura mínima (°C)           |
| `precipitation_sum`      | Precipitação total do dia (mm)    |
| `wind_speed_10m_max`     | Vento máximo do dia (km/h)        |
| `sunrise` / `sunset`     | Horário do nascer/pôr do sol      |

### Biblioteca de Ícones — Meteocons

Ícones animados hand-crafted via CDN oficial. Cada ícone é carregado como `<img>` apontando para o CDN:

```
https://cdn.jsdelivr.net/npm/@meteocons/svg/fill/<slug>.svg
```

Quatro estilos disponíveis: `fill` (sólido colorido), `flat`, `line` (outline) e `monochrome`.
O projeto usará o estilo **`fill`** para máxima expressividade visual.

Ícones de dia vs. noite: a API Open-Meteo retorna o campo `is_day` (0 ou 1) nos dados `current`, permitindo alternar entre variantes `clear-day` e `clear-night`.

### Mapeamento de WMO Weather Codes → Descrição + Slug Meteocons

| Código(s)  | Descrição              | Slug (dia)                  | Slug (noite)                 |
|------------|------------------------|-----------------------------|------------------------------|
| 0          | Céu limpo              | `clear-day`                 | `clear-night`                |
| 1          | Principalmente limpo   | `partly-cloudy-day`         | `partly-cloudy-night`        |
| 2          | Parcialmente nublado   | `partly-cloudy-day`         | `partly-cloudy-night`        |
| 3          | Nublado / encoberto    | `overcast-day`              | `overcast-night`             |
| 45, 48     | Névoa / neblina        | `fog-day`                   | `fog-night`                  |
| 51, 53     | Garoa leve/moderada    | `drizzle`                   | `drizzle`                    |
| 55, 57     | Garoa intensa          | `drizzle`                   | `drizzle`                    |
| 61, 63     | Chuva leve/moderada    | `rain`                      | `rain`                       |
| 65, 67     | Chuva intensa          | `rain`                      | `rain`                       |
| 71, 73     | Neve leve/moderada     | `snow`                      | `snow`                       |
| 75, 77     | Neve intensa/grãos     | `snow`                      | `snow`                       |
| 80, 81, 82 | Pancadas de chuva      | `partly-cloudy-day-rain`    | `partly-cloudy-night-rain`   |
| 85, 86     | Pancadas de neve       | `partly-cloudy-day-snow`    | `partly-cloudy-night-snow`   |
| 95         | Trovoada               | `thunderstorms-day`         | `thunderstorms-night`        |
| 96, 99     | Trovoada com granizo   | `thunderstorms-day-rain`    | `thunderstorms-night-rain`   |

> O slug correto é resolvido no `weather.py` com base no `weather_code` e no campo `is_day` retornado pela API.

**Exemplo de uso no HTML (renderizado pelo `app.js`):**
```html
<img
  src="https://cdn.meteocons.com/latest/svg/fill/clear-day.svg"
  alt="Céu limpo"
  width="80"
  height="80"
/>

---

## Contrato da API Interna Flask

### `GET /api/weather?city=<nome>`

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
    "weather_code": 2,
    "is_day": 1,
    "description": "Parcialmente nublado",
    "icon_slug": "partly-cloudy-day"
  },
  "forecast": [
    {
      "date": "2026-07-04",
      "weekday": "Sábado",
      "temp_max": 26.0,
      "temp_min": 18.0,
      "precipitation": 1.2,
      "wind_max": 18.0,
      "weather_code": 61,
      "description": "Chuva",
      "icon_slug": "rain",
      "sunrise": "06:45",
      "sunset": "17:52"
    }
    // ... mais 4 dias
  ]
}
```

**Resposta de erro — cidade não encontrada (404):**

```json
{ "error": "Cidade não encontrada" }
```

**Resposta de erro — falha na API (502):**

```json
{ "error": "Falha ao obter dados meteorológicos" }
```

---

## Interface do Usuário

### Layout (única página)

```
┌──────────────────────────────────────────────────────────┐
│  🌤 Previsão do Tempo                          [header]  │
├──────────────────────────────────────────────────────────┤
│  ┌────────────────────────────────────────────────────┐  │
│  │  [input: nome da cidade]          [Buscar]        │  │
│  └────────────────────────────────────────────────────┘  │
│                                                          │
│  ┌─────────────────── HOJE ───────────────────────────┐  │
│  │  São Paulo, Brasil       ⛅ Parcialmente nublado   │  │
│  │  24°C  (sensação: 26°C)                            │  │
│  │  💧 68%   💨 12 km/h   🌧 0 mm   ↑ 06:45 ↓ 17:52  │  │
│  └────────────────────────────────────────────────────┘  │
│                                                          │
│  PRÓXIMOS 5 DIAS                                         │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ │
│  │ Sáb   │ │ Dom   │ │ Seg   │ │ Ter   │ │ Qua   │ │
│  │  🌧️   │ │  ☀️   │ │  ⛅   │ │  🌩️  │ │  ⛅   │ │
│  │26°/18°│ │29°/20°│ │27°/19°│ │25°/17°│ │28°/21°│ │
│  └────────┘ └────────┘ └────────┘ └────────┘ └────────┘ │
└──────────────────────────────────────────────────────────┘
```

### Responsividade

| Viewport      | Comportamento                                              |
|---------------|------------------------------------------------------------|
| ≥ 1024px      | Cards dos 5 dias em linha única                           |
| 600px–1023px  | Cards dos 5 dias em 2–3 colunas                           |
| < 600px       | Cards empilhados, card atual com fonte reduzida            |

### Estados da Interface

| Estado           | Comportamento                                              |
|------------------|------------------------------------------------------------|
| Inicial          | Exibe apenas barra de busca com placeholder               |
| Carregando       | Spinner animado, botão desabilitado                       |
| Sucesso          | Exibe card atual + 5 cards dos próximos dias              |
| Erro (404)       | Mensagem "Cidade não encontrada. Tente outro nome."       |
| Erro (rede/502)  | Mensagem "Erro ao buscar dados. Tente novamente."         |

---

## Comportamentos Funcionais

1. **Busca por cidade:** O usuário digita o nome da cidade no campo de texto e pressiona Enter ou clica em "Buscar".
2. **Geocodificação automática:** O backend resolve o nome para coordenadas via API Open-Meteo Geocoding.
3. **Previsão atual em destaque:** O card do dia atual deve ser visualmente maior e mais proeminente que os cards dos próximos dias.
4. **Próximos 5 dias:** Exibir do dia seguinte ao atual até 5 dias à frente (índices 1–5 da resposta `daily`).
5. **Ícones Meteocons:** Usar os ícones meteocons para representar as condições climáticas.
6. **Sem reload de página:** A busca e atualização dos dados é feita via `fetch` (AJAX), sem recarregar a página.
7. **Entrada tolerante:** Aceitar nomes com acentos, espaços e maiúsculas/minúsculas.
8. **Fuso horário correto:** Usar o timezone retornado pela geocodificação para formatar datas e horários.

---

## Requisitos Não-Funcionais

- A aplicação deve iniciar com `python app.py` (modo desenvolvimento Flask).
- Nenhuma chave de API, cadastro ou variável de ambiente são necessários.
- Tempo de resposta esperado: < 2 segundos em conexão normal.
- Compatibilidade de navegadores: Chrome, Firefox, Safari e Edge (versões atuais).
- Acessibilidade: `aria-label` nos elementos interativos, contraste mínimo WCAG AA.

---

## Dependências (requirements.txt)

```
flask>=3.0.0
requests>=2.31.0
```

> **Meteocons** não requer instalação de pacote Python. Os ícones são carregados diretamente pelo navegador via CDN:
> `https://cdn.meteocons.com/latest/svg/fill/<slug>.svg`
> Estilo escolhido: **fill** (colorido). Pode ser trocado para `line`, `flat` ou `monochrome` alterando apenas a URL.

---

## Critérios de Aceite

- [ ] Usuário digita o nome de qualquer cidade do mundo e vê o clima atual
- [ ] Card do dia atual exibe: temperatura, sensação térmica, umidade, vento, precipitação, nascer/pôr do sol, ícone e descrição
- [ ] 5 cards dos próximos dias exibem: dia da semana, ícone, temperatura máxima/mínima
- [ ] Interface é responsiva e utilizável em telas de 320px a 1920px
- [ ] Cidade inválida exibe mensagem de erro clara
- [ ] Busca funciona com Enter ou clique no botão
- [ ] Nenhuma dependência de chave de API externa
