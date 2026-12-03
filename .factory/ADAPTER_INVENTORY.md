# ADAPTER INVENTORY — 49 capacidades existentes

Método: introspección de `app.modules.REGISTRY` + `Module.meta()` sobre el commit `b8ac713`.
Una entrada en este inventario **no** implica que la fuente esté operativa: el estado real se calcula en
`app/source_registry.py` a partir de ejecuciones persistidas (`source_runs`), configuración de claves y
circuit breakers.

| # | Adapter ID | Nombre | Categoría | Entradas | Claves | Deep | Auto | Red | Timeout (s) |
|---|------------|--------|-----------|----------|--------|------|------|-----|-------------|
| 1 | `abusech` | abuse.ch (URLhaus/ThreatFox) | threat-intelligence | domain,ip,url | abusech | no | no | sí | 60 |
| 2 | `abuseipdb` | AbuseIPDB | infrastructure | ip | abuseipdb | no | no | sí | 60 |
| 3 | `academic` | Publicaciones académicas (OpenAlex, ORCID) | people | person | — | no | no | sí | 60 |
| 4 | `account_page` | Leer el perfil público | social | account | — | no | sí | sí | 40 |
| 5 | `crypto_wallet` | Cartera de criptomonedas | threat-intelligence | crypto | — | no | no | sí | 60 |
| 6 | `discord_invite` | Invitación de Discord | social | url | — | no | sí | sí | 60 |
| 7 | `dns_records` | Registros DNS | infrastructure | domain | — | no | no | sí | 60 |
| 8 | `doc_metadata` | Metadatos de documentos | documents | domain | — | no | no | sí | 240 |
| 9 | `dorks` | Dorks de búsqueda | web | username,email,phone,domain,person,ip,url,crypto,rut,plate | — | no | no | sí | 60 |
| 10 | `email_accounts` | Servicios donde está registrado | identity | email | — | no | no | sí | 75 |
| 11 | `email_basics` | Análisis del email | identity | email | — | no | no | sí | 60 |
| 12 | `empresas_cl` | Empresas chilenas | public-records | rut,person,organization | — | no | no | sí | 900 |
| 13 | `flickr_geo` | Flickr: fotos con ubicación | geoint | url,username | — | no | sí | sí | 60 |
| 14 | `forum_mentions` | Menciones en foros (Hacker News) | social | username,email,person,domain | — | no | no | sí | 60 |
| 15 | `geocode` | Geolocalizar ubicación | geoint | location | — | no | sí | sí | 180 |
| 16 | `github_deep` | GitHub a fondo | identity | username | — | no | no | sí | 60 |
| 17 | `gravatar` | Gravatar | identity | email | — | no | no | sí | 60 |
| 18 | `greynoise` | GreyNoise | infrastructure | ip | — | no | no | sí | 60 |
| 19 | `hash_identify` | Identificar hash | threat-intelligence | hash | — | no | no | sí | 60 |
| 20 | `hibp` | Have I Been Pwned | identity | email | hibp | no | no | sí | 60 |
| 21 | `hunter_verify` | Hunter.io verificador | identity | email | hunter | no | no | sí | 60 |
| 22 | `infoprobidad` | InfoProbidad (Chile) | public-records | person | — | no | no | sí | 240 |
| 23 | `internetdb` | Puertos y vulnerabilidades | infrastructure | ip | — | no | no | sí | 60 |
| 24 | `ip_geo` | Geolocalización e ISP | infrastructure | ip | — | no | no | sí | 60 |
| 25 | `malwarebazaar` | MalwareBazaar | threat-intelligence | hash | abusech | no | no | sí | 60 |
| 26 | `nic_chile` | WHOIS .cl | public-records | domain | — | no | no | sí | 60 |
| 27 | `numverify` | Numverify | identity | phone | numverify | no | no | sí | 60 |
| 28 | `person_search` | Persona: usuarios probables | identity | person | — | no | no | sí | 60 |
| 29 | `phone_info` | Análisis del teléfono | identity | phone | — | no | no | sí | 60 |
| 30 | `plate_info` | Patente de vehículo (Chile) | public-records | plate | — | no | sí | sí | 60 |
| 31 | `rdap` | WHOIS (RDAP) | infrastructure | domain | — | no | no | sí | 60 |
| 32 | `retry_blocked` | Reintentar lo bloqueado | identity | username | — | sí | no | sí | 300 |
| 33 | `reverse_dns` | DNS inverso | infrastructure | ip | — | no | no | sí | 60 |
| 34 | `rut_info` | RUT chileno | public-records | rut | — | no | sí | sí | 60 |
| 35 | `shodan_host` | Shodan | infrastructure | ip | shodan | no | no | sí | 60 |
| 36 | `subdomains` | Subdominios (certificados) | infrastructure | domain | — | no | no | sí | 90 |
| 37 | `tesis_latam` | Tesis y publicaciones | public-records | person | — | no | no | sí | 60 |
| 38 | `url_fetch` | Análisis de la URL | web | url | — | no | no | sí | 60 |
| 39 | `urlscan` | URLScan.io | web | domain,url | — | no | no | sí | 60 |
| 40 | `username_profiles` | Perfiles con datos | identity | username | — | no | no | sí | 60 |
| 41 | `username_sweep` | Barrido de usuario (400+ sitios) | identity | username | — | no | no | sí | 300 |
| 42 | `username_variants` | Variantes del usuario | identity | username | — | sí | no | sí | 240 |
| 43 | `virustotal` | VirusTotal | threat-intelligence | domain,ip,url,hash | virustotal | no | no | sí | 60 |
| 44 | `wayback` | Archivo histórico (Wayback) | infrastructure | domain,url | — | no | no | sí | 45 |
| 45 | `wayback_profiles` | Perfiles archivados | social | username | — | no | no | sí | 180 |
| 46 | `web_search` | Búsqueda web del nombre | people | person | — | no | no | sí | 120 |
| 47 | `website` | Sitio web | web | domain | — | no | no | sí | 60 |
| 48 | `wikidata` | Wikidata / Wikipedia | people | person | — | no | no | sí | 60 |
| 49 | `xposedornot` | Filtraciones (XposedOrNot) | identity | email | — | no | no | sí | 60 |

## Estados normalizados 3.0

`AVAILABLE`, `DEGRADED`, `RATE_LIMITED`, `BLOCKED`, `DISABLED`, `NOT_CONFIGURED`, `UNAVAILABLE`, `ERROR`, `NOT_CHECKED`.

Cálculo:
1. Si `status` del adaptador es `disabled` → `DISABLED`.
2. Si faltan claves requeridas → `NOT_CONFIGURED`.
3. Si el circuit breaker está abierto → `BLOCKED`.
4. Si la última ejecución fue `429` → `RATE_LIMITED`.
5. Si no hay ejecuciones → `NOT_CHECKED`.
6. Si la tasa de error reciente > 0.5 → `DEGRADED`.
7. Si la tasa de error reciente > 0.9 o última ejecución `error` → `ERROR`.
8. Si no hay red/no aplica → `UNAVAILABLE`.
9. Si todo lo anterior es sano y hay ejecuciones → `AVAILABLE`.

## Limitaciones documentadas

- Las fuentes con clave (`hibp`, `hunter`, `numverify`, `shodan`, `virustotal`, `abusech`) no se validan sin credenciales; quedan `NOT_CONFIGURED`.
- `username_sweep` depende de la lista local `app/resources/sites.json`; su cobertura no se presume, se mide.
- `doc_metadata` se ejecuta sobre entidades `domain` por compatibilidad histórica; en 3.0 el motor documental se expone por `/api/v3/cases/{id}/documents`.
