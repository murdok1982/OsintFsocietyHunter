from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..engine import Context


class Skip(Exception):
    """El módulo no se puede ejecutar (falta una clave, la entrada no aplica, etc.)."""


class Module:
    name: str = ""
    title: str = ""
    description: str = ""
    inputs: tuple[str, ...] = ()
    # claves obligatorias; si falta alguna el módulo se marca como omitido
    keys: tuple[str, ...] = ()
    # claves que mejoran el resultado pero no son necesarias
    optional_keys: tuple[str, ...] = ()
    sources: tuple[str, ...] = ()
    timeout: float = 60
    # Enriquecedor: se ejecuta solo sobre cada entidad nueva que encaje, aunque no se pivote sobre ella.
    auto: bool = False
    # Búsqueda a fondo: nunca entra en la investigación normal ni en el pivotado; sólo se lanza a petición.
    deep: bool = False
    # Contrato de adaptador (Fase 2). Los módulos existentes heredan defaults por tipo de input.
    category: str = ""
    capabilities: tuple[str, ...] = ()
    rate_limit: str = "respetar términos del proveedor"
    requires_network: bool = True
    license: str = "fuente pública / ver términos"
    status: str = "active"
    version: str = "1.0"

    def adapter_category(self) -> str:
        if self.category:
            return self.category
        if self.name in CATEGORY_OVERRIDES:
            return CATEGORY_OVERRIDES[self.name]
        mapping = {
            "username": "identity",
            "email": "identity",
            "phone": "identity",
            "person": "people",
            "domain": "infrastructure",
            "ip": "infrastructure",
            "url": "web",
            "hash": "threat-intelligence",
            "crypto": "threat-intelligence",
            "rut": "public-records",
            "plate": "public-records",
            "account": "social",
            "location": "geoint",
            "organization": "public-records",
            "asn": "infrastructure",
            "breach": "threat-intelligence",
            "image": "documents",
        }
        for input_type in self.inputs:
            if input_type in mapping:
                return mapping[input_type]
        return "misc"

    def adapter_capabilities(self) -> list[str]:
        caps = list(self.capabilities)
        if not caps:
            caps = list(CAPABILITY_OVERRIDES.get(self.name, []))
        if not caps:
            caps = [f"input:{t}" for t in self.inputs]
            if self.auto:
                caps.append("enricher")
            if self.deep:
                caps.append("deep")
            if "pivot" in self.description.lower():
                caps.append("pivot")
        return caps

    def applies(self, entity: dict) -> bool:
        return entity["type"] in self.inputs

    async def run(self, ctx: "Context") -> None:
        raise NotImplementedError

    def meta(self) -> dict:
        return {
            "name": self.name,
            "id": self.name,
            "title": self.title,
            "description": self.description,
            "inputs": list(self.inputs),
            "keys": list(self.keys),
            "optional_keys": list(self.optional_keys),
            "sources": list(self.sources),
            "deep": self.deep,
            "auto": self.auto,
            "category": self.adapter_category(),
            "capabilities": self.adapter_capabilities(),
            "rate_limit": self.rate_limit,
            "requires_network": self.requires_network,
            "license": self.license,
            "status": self.status,
            "version": self.version,
            "timeout": self.timeout,
            "configuration": {
                "required_keys": list(self.keys),
                "optional_keys": list(self.optional_keys),
            },
        }


REGISTRY: dict[str, Module] = {}

CATEGORY_OVERRIDES: dict[str, str] = {
    "doc_metadata": "documents",
    "url_fetch": "web",
    "website": "web",
    "urlscan": "web",
    "virustotal": "threat-intelligence",
    "abusech": "threat-intelligence",
    "malwarebazaar": "threat-intelligence",
    "hash_identify": "threat-intelligence",
    "crypto_wallet": "threat-intelligence",
    "dorks": "web",
    "person_search": "identity",
    "web_search": "people",
    "academic": "people",
    "wikidata": "people",
    "geocode": "geoint",
    "flickr_geo": "geoint",
    "discord_invite": "social",
    "account_page": "social",
    "forum_mentions": "social",
    "wayback_profiles": "social",
    "github_deep": "identity",
    "rut_info": "public-records",
    "plate_info": "public-records",
    "nic_chile": "public-records",
    "infoprobidad": "public-records",
    "empresas_cl": "public-records",
    "tesis_latam": "public-records",
}

CAPABILITY_OVERRIDES: dict[str, list[str]] = {
    "doc_metadata": ["metadata", "authors", "hashes", "document-discovery"],
    "url_fetch": ["http", "redirects", "page-extraction"],
    "virustotal": ["reputation", "threat-intel", "multi-input"],
    "abusech": ["threat-intel", "ioc", "malware"],
    "malwarebazaar": ["threat-intel", "malware-sample"],
    "xposedornot": ["breach", "exposure"],
    "hibp": ["breach", "exposure"],
    "gravatar": ["avatar", "identity"],
    "dns_records": ["dns", "mx", "txt"],
    "rdap": ["whois", "registration"],
    "subdomains": ["certificate-transparency", "subdomains"],
    "website": ["http", "technologies", "social-links"],
    "wayback": ["archive", "history"],
    "ip_geo": ["geolocation", "asn"],
    "internetdb": ["ports", "vulnerabilities"],
    "reverse_dns": ["dns", "ptr"],
    "academic": ["publications", "authors"],
    "wikidata": ["public-data", "official-links"],
    "geocode": ["geocoding", "osm"],
    "flickr_geo": ["photos", "geolocation"],
    "account_page": ["profile", "social", "metadata"],
    "github_deep": ["github", "repositories", "ssh-keys"],
    "wayback_profiles": ["archive", "profiles"],
    "forum_mentions": ["mentions", "forums"],
    "person_search": ["search", "pivoting"],
    "dorks": ["dorks", "search"],
    "username_profiles": ["profiles", "identity", "multi-platform"],
    "username_sweep": ["enumeration", "400+ sites"],
    "retry_blocked": ["retry", "manual-checklist"],
    "username_variants": ["alias-variants", "normalization"],
    "rut_info": ["chile", "public-records"],
    "plate_info": ["chile", "vehicle"],
    "nic_chile": ["chile", "whois"],
    "infoprobidad": ["chile", "public-records", "assets"],
    "empresas_cl": ["chile", "companies"],
    "tesis_latam": ["chile", "academic"],
}



def register(cls):
    inst = cls()
    REGISTRY[inst.name] = inst
    return cls
