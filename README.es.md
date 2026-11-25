<div align="center">

<img src="docs/banner-es.svg" alt="OsintFsocietyHunter" width="100%">

**🇬🇧 [English](README.md)** · **🇪🇸 Español** · [🇯🇵 日本語](README.ja.md)

<br>

[![Python](https://img.shields.io/badge/Python-3.11+-FF8A00?style=for-the-badge&labelColor=080D16&logo=python&logoColor=FFA733)](https://www.python.org/)
[![Repo](https://img.shields.io/badge/GitHub-murdok1982%2FOsintFsocietyHunter-FF8A00?style=for-the-badge&labelColor=080D16&logo=github)](https://github.com/murdok1982/OsintFsocietyHunter)
[![FastAPI](https://img.shields.io/badge/FastAPI-backend-00A8FF?style=for-the-badge&labelColor=080D16&logo=fastapi&logoColor=4FC3FF)](https://fastapi.tiangolo.com/)
[![SQLite](https://img.shields.io/badge/SQLite-WAL%20%2B%20FTS5-20C997?style=for-the-badge&labelColor=080D16&logo=sqlite)](https://sqlite.org/)
[![Sin claves](https://img.shields.io/badge/sin_claves_API-obligatorias-FFC857?style=for-the-badge&labelColor=080D16)](#claves-api-opcionales)
[![Local](https://img.shields.io/badge/100%25_local-FF8A00?style=for-the-badge&labelColor=080D16)](#privacidad)

### ${\color{#FF8A00}\textsf{DESCUBRIR · CORRELACIONAR · VERIFICAR · COMPRENDER}}$

**Plataforma de Inteligencia Avanzada** — estación OSINT local, modular y extensible que convierte<br>
información pública dispersa en inteligencia estructurada, verificable y explicable. Sin APIs de pago obligatorias.

</div>

---

## ✨ Qué hace

| Capacidad | Resultado |
|---|---|
| **Espacio de investigación** | Casos, entidades, relaciones, notas y grafo en vivo con confianza y familias de alias. |
| **Recopilación OSINT** | Adaptadores de usuario, email, teléfono, persona, dominio, IP, URL, documentos, imágenes, cripto, registros públicos chilenos y threat intelligence. |
| **Cadena de custodia** | Evidencias append-only con UUID, SHA-256, fuente, método, fechas, transformaciones, verificación y confianza. |
| **Motor de correlación** | Relaciones candidatas explicables, similitud de alias, infraestructura compartida, comunidades, centralidad, anomalías, hipótesis y contradicciones. Nunca confirma identidades automáticamente. |
| **GEOINT** | Capas GeoJSON con precisión y procedencia explícitas. La geolocalización de una IP nunca se presenta como ubicación exacta de una persona. |
| **Inteligencia temporal** | Separa `event_date`, `published_at` y `collected_at`; filtros y exportación CSV/JSON. |
| **IA local opcional** | Diez agentes sobre Ollama o endpoint compatible, RAG sobre evidencias, salida estructurada y defensa ante prompt injection. |
| **Informes profesionales** | PDF, HTML, Markdown, JSON y CSV con metodología, evidencias, correlaciones, cronología, confianza, limitaciones e hipótesis. |
| **Resiliencia** | Jobs persistentes tras reinicios, cancelación con hallazgos parciales, caché TTL, reintentos con jitter y circuit breakers por fuente. |
| **Seguridad** | Política SSRF con revalidación DNS, validación de archivos, CSP, CSRF, bind local y claves cifradas. |

## 🚀 Inicio rápido

### Ejecutable (Windows)

```bat
build_exe.bat
dist\OsintFsocietyHunter.exe
```

La aplicación abre `http://127.0.0.1:8787`. Los datos se guardan en `data/` junto al ejecutable o en
`%LOCALAPPDATA%\OsintFsocietyHunter\data`.

### Desde el código

```bash
git clone https://github.com/murdok1982/OsintFsocietyHunter.git
cd OsintFsocietyHunter
```

Windows:

```bat
start.bat
```

Linux / macOS:

```bash
./start.sh
```

Manual:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app
```

### Construir ejecutables

```bash
build_exe.bat                 # Windows
bash scripts/build_linux.sh   # Linux
bash scripts/build_macos.sh   # macOS
```

## 🆕 Novedades de la versión 2.0

- Rebranding completo a **OsintFsocietyHunter**, nuevo sistema visual, logo y navegación de plataforma.
- Jobs y eventos persistentes; reanudación tras reinicio.
- Contrato de adaptador con categoría, capacidades, límites, estado y circuit breaker.
- Libro de evidencias inmutable con FTS5, SHA-256, deduplicación y verificación de integridad.
- Correlación explicable con comunidades, centralidad, anomalías e hipótesis.
- APIs GEOINT y temporal con precisión y procedencia.
- IA local multi-agente con RAG y hardening de prompts.
- Informes PDF/HTML/Markdown/JSON/CSV.
- SSRF, validación de uploads, CSP, CSRF, rate limit y request IDs.

## 🛠️ Correcciones y endurecimiento en 2.0

Correcciones concretas detectadas en la auditoría, no solo funcionalidades nuevas:

| Problema del baseline | Corrección |
|---|---|
| Los jobs vivían solo en memoria y se perdían al reiniciar | Jobs y eventos persistentes, recuperación al arranque, replay SSE y reanudación validada |
| Los hallazgos eran atributos mutables sin custodia | Evidencias append-only con snapshot canónico, SHA-256, deduplicación, versión y detección de manipulación |
| La descarga de URLs usaba el cliente HTTP directo | Política SSRF con esquema, credenciales, puerto, host y todas las IPs; redirects revalidados |
| Las subidas solo comprobaban tamaño | Magic bytes, rechazo de ejecutables, límites de entradas y ratio de compresión (ZIP bomb) |
| Las fechas se mezclaban en la cronología | Separación explícita `event_date` / `published_at` / `collected_at` |
| La geolocalización IP podía parecer exacta | GEOINT marca la IP como aproximada y añade advertencia |
| El grafo no tenía comunidades ni hipótesis | Correlación explicable con estado candidato y contradicciones |
| La IA no tenía RAG ni defensa de prompts | Delimitado de contenido no confiable, neutralización, validación de citas y esquema estricto |
| Los informes eran solo HTML en navegador | Informes servidor HTML/PDF/Markdown/JSON/CSV con escapado y secciones obligatorias |
| Las fuentes no tenían estado uniforme | Contrato de adaptador, catálogo, circuit breakers y última ejecución |
| La UI era una sola vista con paleta marrón | Rebranding con rail, dashboard, workbenches y estados responsive, conservando grafo/mapa/cronología |

## 🖼️ Referencias de diseño y capturas

El rebranding se basó en las referencias de [`docs/design-reference/`](docs/design-reference/). Son solo
inspiración; la app usa componentes reales de Cytoscape/Leaflet.

Todas las capturas de `docs/screenshots/v2/` proceden de un **caso demo sintético** con nombres
ficticios, dominios `.example` y rangos IP de documentación. No incluyen datos reales de investigación.

## 📚 Documentación

[INSTALACIÓN](INSTALLATION.md) · [ARQUITECTURA](ARCHITECTURE.md) · [SEGURIDAD](SECURITY.md) ·
[GUÍA DE USUARIO](USER_GUIDE.md) · [GUÍA DE DESARROLLO](DEVELOPER_GUIDE.md) · [CATÁLOGO DE FUENTES](SOURCE_CATALOG.md) ·
[PROBLEMAS](TROUBLESHOOTING.md) · [PRIVACIDAD](PRIVACY.md) · [CONTRIBUIR](CONTRIBUTING.md) · [CHANGELOG](CHANGELOG.md)

## 🔒 Privacidad y uso responsable

Todo se ejecuta en `127.0.0.1`, sin telemetría. Los casos, evidencias y ajustes permanecen en tu equipo.
La IA es opcional y apunta al endpoint que configures (Ollama local por defecto). El mapa carga teselas
de OpenStreetMap solo al abrirlo.

> [!WARNING]
> OsintFsocietyHunter consulta **solo fuentes públicas**. Úsalo para investigación legítima:
> ciberseguridad, periodismo, verificación de identidad, búsqueda de personas desaparecidas o auditoría
> de tu propia huella digital. No lo uses para acosar, vigilar, doxear o vulnerar la privacidad de terceros.
> Respeta las leyes de protección de datos y los términos de cada proveedor.

## Atribución

OsintFsocietyHunter es una evolución independiente y rebranded del proyecto open source
[letox4/OsintHunter](https://github.com/letox4/OsintHunter) (MIT). La licencia y copyright originales
se conservan en [LICENSE](LICENSE).

<div align="center">

**OSINTFSOCIETYHUNTER** · DESCUBRIR · CORRELACIONAR · VERIFICAR · COMPRENDER

<sub>MIT © 2026 letox4 y colaboradores de OsintFsocietyHunter</sub>

</div>
