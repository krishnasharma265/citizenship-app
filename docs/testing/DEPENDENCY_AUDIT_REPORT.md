# Locked dependency review · 2026-12-20

| Component | Executed check | Result |
|---|---|---|
| Backend | Parse uv.lock with Python tomllib. Write every registry package as name==version to a private temporary requirements file. Run `uvx pip-audit -r "$D/req" --no-deps --disable-pip` | pip-audit 2.10.1 found no known vulnerabilities among 45 registry entries. The project itself was excluded. |
| Admin | `npm audit --json` in admin | The initial restricted registry call failed. The authorized retry returned zero vulnerabilities at every severity, 336 total dependencies reported. |
| Mobile | `dart pub outdated --show-all --json` in mobile | All 76 reported package entries had isCurrentAffectedByAdvisory false. The lock contains 71 hosted dependencies. |

The Python scanner warned about supplying an unhashed version list. The list was for advisory lookup only. Dependency resolution was disabled and the project lock was unchanged. A newer transitive pub version and Starlette's TestClient deprecation are maintenance signals. No confirmed package vulnerability or dependency upgrade resulted.

Results reflect the available advisory feeds at execution. They do not establish absence of vulnerabilities, artifact provenance, native Gradle or CocoaPods safety, or OS and container security. Repeat for release artifacts and review native dependencies before signing.
