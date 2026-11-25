# Source Catalog

OsintFsocietyHunter exposes **49 adapters**. Each adapter declares its inputs, required/optional keys, category, capabilities, timeout and rate-limit note.

Adapters without a required key work out of the box. Adapters with required keys are skipped with an actionable message when the key is missing; they never abort an investigation.

## Summary

| Category | Adapters |
|---|---:|
| Documents | 1 |
| GEOINT | 2 |
| Identity Intelligence | 14 |
| Infrastructure | 10 |
| People | 3 |
| Public Records | 6 |
| Social / SOCMINT | 4 |
| Threat Intelligence | 5 |
| Web & URL | 4 |

## Optional API keys

| Key | Service | Where to obtain |
|---|---|---|
| `shodan` | Shodan | https://account.shodan.io/ |
| `virustotal` | VirusTotal | https://www.virustotal.com/gui/my-apikey |
| `hunter` | Hunter.io | https://hunter.io/api-keys |
| `abuseipdb` | AbuseIPDB | https://www.abuseipdb.com/account/api |
| `abusech` | abuse.ch Auth-Key (URLhaus, ThreatFox, MalwareBazaar) | https://auth.abuse.ch/ |
| `urlscan` | URLScan.io | https://urlscan.io/user/profile/ |
| `greynoise` | GreyNoise Community | https://viz.greynoise.io/account/api-key |
| `github` | GitHub token (sube el límite de 60 a 5000 peticiones/h) | https://github.com/settings/tokens |
| `numverify` | Numverify | https://numverify.com/product |
| `hibp` | Have I Been Pwned (de pago) | https://haveibeenpwned.com/API/Key |
| `serper` | Serper.dev (Google; 2500 búsquedas gratis, mejora la búsqueda de personas) | https://serper.dev/api-key |
| `brave` | Brave Search API (alternativa a Serper) | https://api-dashboard.search.brave.com/app/keys |
| `ai` | Clave del proveedor de IA (no hace falta con Ollama local) | https://console.groq.com/keys |

## Adapters

### Documents

| Adapter | Inputs | Required keys | Optional keys | Flags | Sources |
|---|---|---|---|---|---|
| **Metadatos de documentos** (`doc_metadata`)<br>Busca PDF, Word, Excel y PowerPoint publicados por el dominio (vía Internet Archive y Common Crawl), los descarga y extrae autores, usuarios internos, empresa y software usado | domain | — | — | — | web.archive.org, index.commoncrawl.org |

### GEOINT

| Adapter | Inputs | Required keys | Optional keys | Flags | Sources |
|---|---|---|---|---|---|
| **Flickr: fotos con ubicación** (`flickr_geo`)<br>Lee las últimas fotos públicas de un usuario de Flickr (por su ID tipo 12345678@N04) y pone en el mapa las que guardan coordenadas GPS | url, username | — | — | auto | Feed público de Flickr |
| **Geolocalizar ubicación** (`geocode`)<br>Convierte el texto de una ubicación en coordenadas para mostrarla en el mapa. | location | — | — | auto | OpenStreetMap Nominatim |

### Identity Intelligence

| Adapter | Inputs | Required keys | Optional keys | Flags | Sources |
|---|---|---|---|---|---|
| **Servicios donde está registrado** (`email_accounts`)<br>Comprueba en qué servicios hay una cuenta con este email, sin enviar ningún aviso a su dueño. | email | — | — | — | X/Twitter, WordPress.com, Duolingo, Chess.com, LastPass, Spotify, Microsoft, Adobe, Snapchat, Disney, Deezer, Vrbo / Expedia, Freelancer, MyFitnessPal, Kahoot!, BandLab, Any.do, MeWe, Plurk |
| **Análisis del email** (`email_basics`)<br>Valida el dominio (MX), detecta proveedores gratuitos y desechables y extrae dominio y posible usuario. | email | — | — | — | DNS, Lista de dominios desechables |
| **GitHub a fondo** (`github_deep`)<br>Organizaciones, repositorios y lenguajes, cuentas enlazadas, emails de sus claves GPG y claves SSH (si GitLab tiene la misma clave, es la misma persona) | username | — | github | — | api.github.com |
| **Gravatar** (`gravatar`)<br>Perfil público asociado al email: nombre, foto, ubicación y cuentas verificadas. | email | — | — | — | Gravatar |
| **Have I Been Pwned** (`hibp`)<br>Brechas en las que aparece el email según HIBP (requiere clave de pago). | email | hibp | — | — | Have I Been Pwned |
| **Hunter.io verificador** (`hunter_verify`)<br>Comprueba si el buzón existe y cuántas fuentes web publican el email. | email | hunter | — | — | Hunter.io |
| **Numverify** (`numverify`)<br>Validación en línea del número y operador actual. | phone | numverify | — | — | Numverify |
| **Persona: usuarios probables** (`person_search`)<br>Genera los nombres de usuario más probables a partir del nombre para investigarlos con un clic. | person | — | — | — | Local |
| **Análisis del teléfono** (`phone_info`)<br>País, región, operador original, tipo de línea y zona horaria (sin conexión, base de Google libphonenumber). | phone | — | — | — | libphonenumber |
| **Reintentar lo bloqueado** (`retry_blocked`)<br>Vuelve a probar, más despacio y en varias rondas, las redes y sitios que limitaron o bloquearon la búsqueda. Lo que siga bloqueado (protecciones anti-bots) queda en una lista para que lo abras tú. | username | — | — | deep | Perfiles con datos, Barrido de usuario (400+ sitios) |
| **Perfiles con datos** (`username_profiles`)<br>Busca el usuario en plataformas con API pública y extrae nombre, bio, ubicación, emails de commits y cuentas enlazadas. | username | — | github | — | GitHub, GitLab, Keybase, Hacker News, Bluesky, Mastodon, Telegram, Chess.com, Lichess, Duolingo, Roblox, Minecraft, Steam, Dev.to, Docker Hub, X/Twitter, Reddit, YouTube, Twitch, Instagram, TikTok, Lobsters, Stack Overflow |
| **Barrido de usuario (400+ sitios)** (`username_sweep`)<br>Comprueba si el usuario existe en cientos de webs y descarta falsos positivos repitiendo la prueba con un usuario inventado. | username | — | — | — | Base de sitios de Sherlock, Lista propia |
| **Variantes del usuario** (`username_variants`)<br>Prueba formas parecidas del usuario (sin «priv.», con guion bajo, con puntos, letras dobles, 0 por o…) en Instagram, TikTok, X, Telegram, Twitch y YouTube. Si en el caso hay otros alias de la misma familia, combina lo que tienen en común. No llena el grafo: deja la lista en el panel para que añadas sólo las que te interesen. | username | — | — | deep | Instagram, TikTok, X/Twitter, Telegram, Twitch, YouTube |
| **Filtraciones (XposedOrNot)** (`xposedornot`)<br>Comprueba si el email aparece en brechas de datos públicas y qué tipo de datos se filtraron. | email | — | — | — | XposedOrNot |

### Infrastructure

| Adapter | Inputs | Required keys | Optional keys | Flags | Sources |
|---|---|---|---|---|---|
| **AbuseIPDB** (`abuseipdb`)<br>Reportes de abuso (spam, ataques, escaneos) y puntuación de confianza. | ip | abuseipdb | — | — | AbuseIPDB |
| **Registros DNS** (`dns_records`)<br>A, AAAA, MX, NS, TXT, SOA, CAA y DMARC; extrae IPs, servidores y servicios verificados en TXT. | domain | — | — | — | DNS |
| **GreyNoise** (`greynoise`)<br>Indica si la IP escanea Internet de forma masiva o pertenece a un servicio conocido. | ip | — | greynoise | — | GreyNoise Community |
| **Puertos y vulnerabilidades (InternetDB)** (`internetdb`)<br>Puertos abiertos, software, CVEs y nombres de host según el escaneo pasivo gratuito de Shodan. | ip | — | — | — | Shodan InternetDB |
| **Geolocalización e ISP** (`ip_geo`)<br>País, ciudad, coordenadas aproximadas, ASN, ISP y si es proxy/VPN/hosting. | ip | — | — | — | ipwho.is, ip-api.com |
| **WHOIS (RDAP)** (`rdap`)<br>Registrador, fechas de alta y caducidad, estado y contactos no ocultos. | domain | — | — | — | RDAP (rdap.org) |
| **DNS inverso** (`reverse_dns`)<br>Nombre de host asociado a la IP (registro PTR). | ip | — | — | — | DNS |
| **Shodan** (`shodan_host`)<br>Servicios, banners, organización y sistema operativo vistos por Shodan. | ip | shodan | — | — | Shodan |
| **Subdominios (certificados)** (`subdomains`)<br>Subdominios descubiertos en los registros públicos de certificados TLS. | domain | — | — | — | crt.sh, CertSpotter |
| **Archivo histórico (Wayback)** (`wayback`)<br>Primera y última captura en archive.org y número de capturas. | domain, url | — | — | — | Internet Archive |

### People

| Adapter | Inputs | Required keys | Optional keys | Flags | Sources |
|---|---|---|---|---|---|
| **Publicaciones académicas (OpenAlex, ORCID)** (`academic`)<br>Artículos, tesis y patentes firmados con ese nombre: afiliación, coautores, temas y ORCID | person | — | — | — | api.openalex.org, pub.orcid.org |
| **Búsqueda web del nombre (completo y abreviado)** (`web_search`)<br>Busca el nombre en la web y en LinkedIn, Facebook, Instagram, X y TikTok, también sin el segundo nombre o apellido. Con clave de Serper o Brave es más fiable; sin clave usa DuckDuckGo y, si bloquea, sigue con Bing. | person | — | serper, brave | — | Serper (Google), Brave Search, DuckDuckGo |
| **Wikidata / Wikipedia** (`wikidata`)<br>Si la persona es pública: fecha y lugar de nacimiento, cargos, estudios, familia, web y redes oficiales | person | — | — | — | wikidata.org |

### Public Records

| Adapter | Inputs | Required keys | Optional keys | Flags | Sources |
|---|---|---|---|---|---|
| **Empresas chilenas (Registro de Empresas y Sociedades)** (`empresas_cl`)<br>Razón social, tipo, fecha de constitución, comuna, capital e historial de una empresa por su RUT; para personas, sociedades con su nombre completo o sus dos apellidos (empresas creadas desde 2013) | rut, person, organization | — | — | — | datos.gob.cl |
| **InfoProbidad (declaraciones de patrimonio, Chile)** (`infoprobidad`)<br>Funcionarios, autoridades y candidatos chilenos: cargo, institución, cónyuge, empresas, propiedades, vehículos y deudas según su declaración de patrimonio e intereses | person | — | — | — | infoprobidad.cl |
| **WHOIS .cl (NIC Chile)** (`nic_chile`)<br>Titular del dominio .cl (persona u organización), agente registrador, fechas y servidores DNS | domain | — | — | — | nic.cl |
| **Patente de vehículo (Chile)** (`plate_info`)<br>Reconoce el formato de la placa y prepara las consultas oficiales (encargo por robo, multas impagas, certificado de anotaciones) y búsquedas en avisos y redes | plate | — | — | auto | Local |
| **RUT chileno** (`rut_info`)<br>Valida el dígito verificador, indica si es persona natural o jurídica y prepara las consultas en SII, Registro de Empresas, Poder Judicial, Mercado Público y otras fuentes oficiales | rut | — | — | auto | Local |
| **Tesis y publicaciones (LA Referencia)** (`tesis_latam`)<br>Tesis de pregrado, magíster y doctorado, y artículos de repositorios universitarios de Chile y Latinoamérica firmados con ese nombre: universidad, año, tema y enlace | person | — | — | — | lareferencia.info |

### Social / SOCMINT

| Adapter | Inputs | Required keys | Optional keys | Flags | Sources |
|---|---|---|---|---|---|
| **Leer el perfil público** (`account_page`)<br>Abre la página de la cuenta y saca el nombre visible, la foto y la descripción que muestra a cualquiera. Sirve para las cuentas de las que sólo se sabía que existen: con eso se pueden puntuar y comparar. | account | — | — | auto | Página pública del perfil |
| **Invitación de Discord** (`discord_invite`)<br>Servidor, número de miembros, fecha de creación y quién creó la invitación. | url | — | — | auto | API pública de Discord |
| **Menciones en foros (Hacker News)** (`forum_mentions`)<br>Comentarios y publicaciones de Hacker News que mencionan el dato, con autor, fecha y enlace | username, email, person, domain | — | — | — | hn.algolia.com |
| **Perfiles archivados (Wayback)** (`wayback_profiles`)<br>Busca copias de sus perfiles en Internet Archive: sirve para ver cuentas borradas o cómo eran antes | username | — | — | — | web.archive.org |

### Threat Intelligence

| Adapter | Inputs | Required keys | Optional keys | Flags | Sources |
|---|---|---|---|---|---|
| **abuse.ch (URLhaus/ThreatFox)** (`abusech`)<br>Comprueba si el dominio, IP o URL distribuye malware o es infraestructura de botnets. | domain, ip, url | abusech | — | — | URLhaus, ThreatFox |
| **Cartera de criptomonedas** (`crypto_wallet`)<br>Saldo, número de transacciones, fechas y principales contrapartes de una dirección. | crypto | — | — | — | mempool.space, Ethplorer, Blockchair |
| **Identificar hash** (`hash_identify`)<br>Algoritmos posibles según la longitud y enlaces para buscarlo. | hash | — | — | — | Local |
| **MalwareBazaar** (`malwarebazaar`)<br>Busca el hash en la base de muestras de malware de abuse.ch. | hash | abusech | — | — | MalwareBazaar |
| **VirusTotal** (`virustotal`)<br>Detecciones de antivirus y reputación para dominios, IPs, URLs y archivos (hash). | domain, ip, url, hash | virustotal | — | — | VirusTotal |

### Web & URL

| Adapter | Inputs | Required keys | Optional keys | Flags | Sources |
|---|---|---|---|---|---|
| **Dorks de búsqueda** (`dorks`)<br>Búsquedas avanzadas de Google preparadas para el objetivo (se abren en tu navegador). | username, email, phone, domain, person, ip, url, crypto, rut, plate | — | — | — | Local |
| **Análisis de la URL** (`url_fetch`)<br>Sigue las redirecciones (desacorta enlaces) y extrae título, emails y redes sociales de la página. | url | — | — | — | HTTP directo |
| **URLScan.io** (`urlscan`)<br>Escaneos públicos anteriores del dominio: capturas, IPs y páginas vistas. | domain, url | — | urlscan | — | URLScan.io |
| **Sitio web** (`website`)<br>Título, tecnologías, emails, redes sociales e IDs de analítica de la web del dominio. | domain | — | — | — | HTTP directo |

## Free-source limitations

- Public APIs impose rate limits and may change without notice.
- A profile page existing does not prove account ownership; the platform labels it as a candidate.
- Search engines and social platforms may block automated requests; the adapter reports the failure and the investigation continues.
- Breach data is only queried through authorized public endpoints (e.g. XposedOrNot, optional HIBP).
- External binaries (Amass, Subfinder, ExifTool, Tesseract, Tika, Ollama) are optional and not bundled.
- Active network checks must target only assets you are authorized to assess.
