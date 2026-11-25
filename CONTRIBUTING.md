# Contributing

## Development setup

```bash
python3 -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m compileall app
pytest -q
```

## Workflow

1. Open or reference a spec in `specs/` (or add a new numbered spec with proposal, requirements,
   design, tasks, acceptance criteria and test plan).
2. Keep changes atomic and traceable.
3. Add tests for new behavior and failure paths.
4. Update `PROJECT_STATUS.md`, `CHANGELOG.md` and relevant docs.
5. Run `pytest -q` and `pip-audit -r requirements.txt`.

## Adding an OSINT adapter

Create a class in `app/modules/` and register it:

```python
from .base import Module, Skip, register

@register
class MyAdapter(Module):
    name = "my_adapter"
    title = "My public source"
    description = "What it collects and its limits."
    inputs = ("domain",)
    keys = ()                 # required API keys, if any
    optional_keys = ()
    sources = ("MySource",)
    category = "infrastructure"
    capabilities = ("dns", "passive")
    rate_limit = "1 request/second"
    timeout = 20

    async def run(self, ctx):
        if not ctx.value:
            raise Skip("Valor no aplicable")
        status, data = await ctx.get_json("https://api.example.com/query", params={"q": ctx.value})
        if status != 200:
            ctx.message = f"La fuente respondió {status}"
            return
        ctx.add("domain", "related.example", {"_fuentes": ["MySource"]}, rel="relacionado")
```

Rules:

- Use `ctx.safe_get` for user-controlled URLs.
- Do not execute downloaded content.
- Normalize and deduplicate; never create fake data.
- Return `Skip` for missing keys or non-applicable inputs.
- Respect provider terms and rate limits.
- Add a test that mocks the HTTP layer or validates metadata/applicability.

## Frontend

- No bundler. Keep scripts classic and self-contained.
- Escape all dynamic text with `esc()`; never inject raw API content into `innerHTML`.
- Add loading, empty and error states for data-driven views.
- Use design tokens from `style.css`; component patterns live in `platform.css`.
- Test at 375px, 768px and 1440px; use keyboard navigation and `focus-visible`.

## Security expectations

- No secrets in code, tests or fixtures.
- No `eval`, `exec`, shell interpolation or SQL string concatenation.
- New external fetches must use the SSRF-safe path.
- New uploads must validate size, magic bytes and archive expansion.
- New AI prompts must treat external content as untrusted.

## Commit style

Use clear scopes, e.g.:

```text
feat(correlation): explain shared infrastructure candidates
fix(security): revalidate redirect targets
docs(install): add macOS fallback data path
test(evidence): cover tamper detection
```

## License

By contributing you agree that your contribution is licensed under the MIT license in [LICENSE](LICENSE).
