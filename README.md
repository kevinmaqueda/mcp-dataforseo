# MCP DataForSEO Server

Servidor MCP que expone la API de DataForSEO como herramientas globales para Claude Code.

## Herramientas Disponibles

| Herramienta | Descripcion | Caso de Uso | API Requerida |
|-------------|-------------|-------------|---------------|
| `check_serp_position` | Posicion actual de un dominio para una keyword | Monitoreo de rankings | SERP API ✅ |
| `research_keywords` | Volumen de busqueda y metricas de keywords | Research de keywords | Keywords Data API ✅ |
| `get_backlinks_summary` | Resumen del perfil de backlinks | Analisis de autoridad | Backlinks API* |
| `find_competitors` | Competidores SEO por backlinks compartidos | Analisis competitivo | Backlinks API* |
| `get_domain_rank` | Domain Rank (autoridad) de un dominio | Benchmark de autoridad | Backlinks API* |

> **\*Nota:** Las herramientas de backlinks requieren suscripcion separada a la Backlinks API de DataForSEO.
> Ver seccion "Requisitos de API" mas abajo.

---

## Ejemplos de Respuesta

### check_serp_position

**Invocacion:**
```
mcp__dataforseo__check_serp_position(
  keyword="letrero neon personalizado",
  domain="espacioneon.com",
  country_code="ES"
)
```

**Respuesta esperada:**
```json
{
  "keyword": "letrero neon personalizado",
  "domain": "espacioneon.com",
  "position": 8,
  "url": "https://espacioneon.com/producto/neon-personalizado/",
  "title": "Neón Personalizado - Diseña Online | EspacioNeon",
  "serp_features": ["organic", "images", "popular_products", "related_searches"],
  "total_results": 1240000
}
```

**Campos importantes:**
- `position`: Posicion en SERP (1-100). `null` si no aparece en top 100
- `serp_features`: Features de SERP donde aparece Google (People Also Ask, Images, etc.)

---

### get_backlinks_summary

**Invocacion:**
```
mcp__dataforseo__get_backlinks_summary(domain="espacioneon.com")
```

**Respuesta esperada:**
```json
{
  "domain": "espacioneon.com",
  "backlinks_total": 4523,
  "referring_domains": 187,
  "domain_rank": 28,
  "backlinks_dofollow": 3891,
  "backlinks_nofollow": 632,
  "referring_main_domains": 145,
  "broken_backlinks": 12
}
```

**Campos importantes:**
- `domain_rank`: Escala 0-100 (similar a Domain Authority de Moz). >40 es bueno, >60 excelente
- `referring_domains`: Dominios unicos que enlazan (mas importante que total backlinks)

---

### find_competitors

**Invocacion:**
```
mcp__dataforseo__find_competitors(domain="espacioneon.com", limit=5)
```

**Respuesta esperada:**
```json
{
  "domain": "espacioneon.com",
  "competitors": [
    {
      "domain": "neonsigns.es",
      "relevance_score": 0.85,
      "shared_backlinks": 34,
      "domain_rank": 42
    },
    {
      "domain": "neonled.com",
      "relevance_score": 0.72,
      "shared_backlinks": 28,
      "domain_rank": 38
    },
    {
      "domain": "letrerosneon.es",
      "relevance_score": 0.68,
      "shared_backlinks": 21,
      "domain_rank": 31
    }
  ]
}
```

**Campos importantes:**
- `relevance_score`: 0-1, indica similitud de perfil de backlinks
- `shared_backlinks`: Backlinks que ambos dominios comparten

---

### research_keywords

**Invocacion:**
```
mcp__dataforseo__research_keywords(
  keywords=["neon personalizado", "letrero led", "cartel luminoso"],
  country_code="ES"
)
```

**Respuesta esperada:**
```json
{
  "keywords": [
    {
      "keyword": "neon personalizado",
      "search_volume": 1900,
      "cpc": 0.45,
      "competition": 0.32,
      "competition_level": "LOW",
      "monthly_searches": [
        {"month": "2026-01", "volume": 2100},
        {"month": "2025-12", "volume": 2400},
        {"month": "2025-11", "volume": 1800}
      ]
    },
    {
      "keyword": "letrero led",
      "search_volume": 3200,
      "cpc": 0.38,
      "competition": 0.45,
      "competition_level": "MEDIUM"
    },
    {
      "keyword": "cartel luminoso",
      "search_volume": 880,
      "cpc": 0.28,
      "competition": 0.22,
      "competition_level": "LOW"
    }
  ]
}
```

**Campos importantes:**
- `search_volume`: Busquedas mensuales promedio
- `competition`: 0-1, competencia de Google Ads (0 = baja, 1 = alta)
- `competition_level`: LOW / MEDIUM / HIGH
- `monthly_searches`: Tendencia mensual (util para estacionalidad)

---

### get_domain_rank

**Invocacion:**
```
mcp__dataforseo__get_domain_rank(domain="espacioneon.com")
```

**Respuesta esperada:**
```json
{
  "domain": "espacioneon.com",
  "domain_rank": 28,
  "backlinks": 4523,
  "referring_domains": 187,
  "organic_traffic_estimate": 12500
}
```

**Interpretacion de Domain Rank:**
| Rango | Nivel | Descripcion |
|-------|-------|-------------|
| 0-10 | Muy bajo | Sitio nuevo o sin autoridad |
| 11-30 | Bajo | Sitio pequeno con algunos backlinks |
| 31-50 | Medio | Sitio establecido con buena autoridad |
| 51-70 | Alto | Sitio con autoridad significativa |
| 71-100 | Muy alto | Sitios de referencia (Wikipedia, grandes medios) |

---

## Costos y Rate Limits

| Herramienta | Costo Aproximado | Rate Limit | Notas |
|-------------|------------------|------------|-------|
| `check_serp_position` | ~$0.002/req | 2000/min | Cada keyword es una request |
| `get_backlinks_summary` | ~$0.002/req | 2000/min | Bajo costo |
| `find_competitors` | ~$0.003/req | 2000/min | Limite de competidores ajustable |
| `research_keywords` | ~$0.005/keyword | 2000/min | Mas costoso que otros |
| `get_domain_rank` | ~$0.002/req | 2000/min | Igual que backlinks summary |

**Presupuesto estimado:**
- Analisis basico (10 keywords + backlinks): ~$0.07
- Analisis competitivo completo: ~$0.15
- Monitorizacion diaria (50 keywords): ~$0.10/dia = ~$3/mes

---

## Errores Comunes y Soluciones

### Error: Credenciales invalidas
```json
{"error": "Authentication failed", "code": 401}
```
**Solucion:** Verificar `DATAFORSEO_LOGIN` y `DATAFORSEO_PASSWORD` en `.mcp.json` o `~/.claude/settings.json`

### Error: Pais no soportado
```json
{"error": "Invalid location", "code": 400}
```
**Solucion:** Usar codigo ISO de 2 letras de la lista de paises soportados (ES, US, GB, etc.)

### Error: Rate limit excedido
```json
{"error": "Rate limit exceeded", "code": 429}
```
**Solucion:** Esperar 60 segundos. El limite es 2000 requests/minuto.

### Error: Keyword no encontrada
```json
{"position": null, "url": null}
```
**Esto NO es un error** - significa que el dominio no aparece en top 100 para esa keyword.

### Error: Timeout
```json
{"error": "Request timeout", "code": 504}
```
**Solucion:** La API tarda ~3-5 segundos. Para keywords de alto volumen puede tardar mas. Reintentar.

---

## Casos de Uso

### 1. Monitoreo de Rankings
Verificar posicion actual para keywords objetivo:
```
mcp__dataforseo__check_serp_position(keyword="neon personalizado", domain="espacioneon.com", country_code="ES")
```

### 2. Analisis Competitivo
Identificar competidores y comparar metricas:
```
# 1. Encontrar competidores
mcp__dataforseo__find_competitors(domain="espacioneon.com", limit=10)

# 2. Comparar autoridad
mcp__dataforseo__get_domain_rank(domain="competidor.com")
```

### 3. Research de Keywords
Validar volumen y dificultad antes de optimizar:
```
mcp__dataforseo__research_keywords(
  keywords=["neon bodas", "letrero boda personalizado", "neon evento"],
  country_code="ES"
)
```

### 4. Auditoria de Backlinks
Evaluar perfil de enlaces:
```
mcp__dataforseo__get_backlinks_summary(domain="espacioneon.com")
```

### 5. Combinacion con GSC
DataForSEO complementa GSC aportando datos que GSC no tiene:
- **GSC**: Impresiones reales, CTR, posicion promedio (datos propios)
- **DataForSEO**: Posicion actual exacta, volumen de busqueda, competencia, backlinks

Workflow recomendado:
1. Detectar quick wins con GSC (`mcp__gsc__detect_quick_wins`)
2. Validar volumen real con DataForSEO (`mcp__dataforseo__research_keywords`)
3. Verificar posicion actual con DataForSEO (`mcp__dataforseo__check_serp_position`)
4. Analizar competencia (`mcp__dataforseo__find_competitors`)

## Instalacion

```bash
cd /Users/kevin/Documents/Desarrollo\ y\ Codigos/mcp-dataforseo
uv sync
```

## Configuracion en Claude Code

Agregar a `~/.claude/settings.json`:

```json
{
  "mcpServers": {
    "dataforseo": {
      "command": "uv",
      "args": ["--directory", "/Users/kevin/Documents/Desarrollo y Codigos/mcp-dataforseo", "run", "mcp-dataforseo"],
      "env": {
        "DATAFORSEO_LOGIN": "tu_login",
        "DATAFORSEO_PASSWORD": "tu_password"
      }
    }
  }
}
```

## Uso

Una vez configurado, las herramientas estaran disponibles en cualquier proyecto:

```
mcp__dataforseo__check_serp_position(keyword="neon personalizado", domain="espacioneon.com")
mcp__dataforseo__research_keywords(keywords=["neon personalizado", "letrero led"], country_code="ES")
mcp__dataforseo__get_backlinks_summary(domain="espacioneon.com")
```

## Paises Soportados

ES, MX, AR, CO, US, GB, DE, FR, IT, PT, NL, BE, AT, CH, IE, PL, CZ, SE, DK, NO, FI, GR, HU, RO, BG, HR, SK, SI, LT, LV, EE, BR, CL, PE

## Estructura

```
mcp-dataforseo/
├── pyproject.toml
├── src/
│   └── mcp_dataforseo/
│       ├── __init__.py
│       ├── server.py      # Servidor MCP
│       └── client.py      # Cliente API DataForSEO
└── README.md
```

---

## Diferencias con otras APIs SEO

| Fuente | Fortalezas | Limitaciones | Cuando Usar |
|--------|------------|--------------|-------------|
| **DataForSEO (MCP)** | Datos SERP en tiempo real, backlinks, keywords | Coste por request | Rankings actuales, competencia |
| **GSC (MCP)** | Datos reales de tu sitio, gratis | Solo tu sitio, 48h delay | Impresiones, CTR, quick wins |
| **PageSpeed API** | Core Web Vitals oficiales | Solo rendimiento | Auditorias tecnicas |
| **ValueSERP** | AI Overviews, SERP features | Menos datos de keywords | Tracking SGE/AIO |

---

## Requisitos de API

DataForSEO tiene diferentes productos con suscripciones separadas:

| Producto | Herramientas que lo usan | Estado |
|----------|--------------------------|--------|
| **SERP API** | `check_serp_position` | ✅ Verificado |
| **Keywords Data API** | `research_keywords` | ✅ Verificado |
| **Backlinks API** | `get_backlinks_summary`, `find_competitors`, `get_domain_rank` | ⚠️ Requiere suscripcion |

### Verificar suscripciones

1. Ir a https://app.dataforseo.com/
2. Menu: API Access → API Products
3. Verificar que los productos necesarios estan activos

### Si las herramientas de backlinks devuelven 0

```json
{"backlinks_total": 0, "referring_domains": 0, "domain_rank": 0}
```

Esto indica que la **Backlinks API** no esta habilitada en tu cuenta.
Contactar soporte de DataForSEO para activarla.

---

## Verificacion de Funcionamiento (2026-02-05)

Herramientas testeadas con resultados reales:

### check_serp_position ✅
```
Keyword: "neon personalizado"
Domain: espacioneon.com
Resultado: Posicion 9, SERP features: organic, people_also_ask, popular_products, images
```

### research_keywords ✅
```
Keywords: ["letrero neon", "neon led personalizado", "cartel luminoso"]
Resultados:
- letrero neon: 720/mes, CPC €0.99, HIGH competition
- neon led personalizado: 110/mes, CPC €1.84, HIGH competition
- cartel luminoso: 720/mes, CPC €1.47, HIGH competition
```

### Backlinks tools ⚠️
Las herramientas `get_backlinks_summary`, `find_competitors` y `get_domain_rank` requieren
suscripcion activa a Backlinks API para devolver datos.

---

## Version

1.1.0 - 2026-02-05
- Documentacion ampliada con ejemplos de respuesta
- Guia de costos y rate limits
- Guia de errores comunes
- Casos de uso con ejemplos
- Seccion de requisitos de API y verificacion de funcionamiento
