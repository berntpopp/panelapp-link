# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.11.4] - 2026-12-28

### Changed

- Migrated `docker/docker-compose.npm.yml` to GeneFoundry Deploy Contract Standard v1:
  literal project name (`panelapp-link`), unified `${GF_IMAGE:-${PANELAPP_LINK_IMAGE}}`
  image reference, and external proxy network only (dropped single-service internal network).

## [0.11.3] - 2026-12-23

### Fixed

- `compare_panels` lists a gene under `only_in` only when exactly one panel has it. With three
  or more panels, a gene shared by two of them was reported as unique to each.
- `_meta.retrieved_at` for `search_panels` and `get_panel` now reports when the served panel
  list was fetched, not the time of the request.
- A PanelApp HTML/non-object HTTP 200 body, an undecodable body, and a list page without a
  `results` array are reported as an upstream failure instead of `internal`, and a list page
  without `results` is no longer silently skipped.
- Retries of one PanelApp request stop once the next wait would pass 150 seconds in total.
  Repeated `Retry-After` responses could hold every waiting caller for more than ten minutes.

### Changed

- Updated locked dependencies and the CodeQL action.

## [0.11.2] - 2026-12-03

### Fixed

- Hardened `RequestCache` in-flight coalescing with `asyncio.create_task`, `asyncio.shield`,
  and a done-callback cleanup so cancelling one caller does not cancel shared upstream fetches
  or leak unhandled task exceptions (with regression tests in `tests/test_cache.py`).

### Changed

- Removed unused runtime dependencies (`orjson`, `gunicorn`) from `pyproject.toml` and
  `uv.lock`.
- Updated `docker/Dockerfile` `python:3.14-slim` base image digest, pinned explicit numeric
  `uid`/`gid` (`999`) for the `app` user, and expanded `.dockerignore`.
- Updated vendored conformance checks for RFC 3339 UTC-Z provenance timestamps and Origin
  validation (§2.5), and streamlined CI workflows (`make lint-all`, pinned `setup-uv`, security
  job timeouts, removed legacy `release.yml`).

## [0.11.1] - 2026-11-26

### Fixed

- `get_panelapp_diagnostics` no longer publishes an `outputSchema` (GTS-CORE-SCH-04): its
  ops envelope carries no `result`/`results` key, so the schema did not describe the
  returned envelope. It now omits the schema like every other tool; a test asserts that
  any published `outputSchema` names `success`, `result` or `results`, and `_meta`.

## [0.11.0] - 2026-11-26

### Added

- Gene identifier forms: an HGNC, Ensembl or NCBI Gene id in a symbol position
  (`get_gene_panels.gene_symbol`, `resolve_gene.query`), and a value of `hgnc_id` that is not
  an HGNC CURIE, are rejected with `invalid_input` carrying `field`, `allowed_values` and the
  hgnc-link call that converts the value in `_meta.next_commands`. An Ensembl or NCBI Gene
  id was `not_found` before; the HGNC rejection named no converter.
- `get_panels_for_genes` lists a gene id under `unsupported` and still answers the other
  genes; before, an HGNC id failed the whole batch and other ids were looked up as symbols.
- `_meta.pagination` (`total_count`, `has_more`, `next_cursor`) on `search_panels` and
  `get_panel_genes`; the top-level paging fields are unchanged.

## [0.10.0] - 2026-11-26

### Changed

- **Response shape:** the payload key is `results` or `result`, as the Response-Envelope
  Standard v1 §1 requires. `search_panels` (`panels`), `get_panel_genes` (`entities`) and
  `get_gene_panels` (`panels`) return that list as `results`; `get_panel` (`panel`) returns
  it as `result`; `resolve_gene`, `compare_panels` and `get_panels_for_genes` return their
  payload under `result` (it was spread over the top level). Counts, `query`, `gene` and the
  other keys beside a list stay at the top level; the two ops tools are unchanged.

### Added

- Response-Envelope Standard v1.2 provenance in `_meta` of every successful data result
  (#130): `source` (`panelapp`), `data_version` (`live`: PanelApp publishes no release of
  the whole database) and `retrieved_at` (RFC 3339 UTC; the cache keeps the fetch time of
  each entry, so a cache hit reports it unchanged, and a call that read several entries
  reports the oldest).
- Every data tool's result is validated against the published envelope schema v1.2.0 in the
  test suite; the vendored behaviour gate checks the provenance rule.

## [0.9.1] - 2026-11-19

### Fixed

- Argument errors are diagnosable from logs again (#126): schema-level errors log `mcp_arg_error tool=… field=… type=…` (pydantic error type) and service-level errors add `field=…` to `mcp_tool_error`. Field names are the already-redacted `field_errors` names (an unknown caller-chosen argument logs as `<unknown>`); rejected values are never logged.

## [0.9.0] - 2026-11-19

### Fixed

- `get_gene_panels` now honours its advertised `response_mode` (it returned identical payloads for every mode, failing the Behaviour Conformance probe, router #314): `minimal` keeps region/panel_id/panel_name/confidence_label; `compact` (default, unchanged); `standard` adds `penetrance` and fenced `phenotypes`; `full` also adds fenced `evidence`, `publications`, `omim`, `tags`. `get_panels_for_genes` inherits the same per-panel tiers.

## [0.8.0] - 2026-11-18

### Changed

- Upgrade FastMCP 3.4 → 4.2.2 and MCP SDK 1.x → 2.x; supports the 2026-07-28 sessionless protocol era alongside the legacy handshake.
- Not-found reflection guard (Layer 3) ported to the SDK 2 request-handler API; `resources/read` is now wrapped too (FastMCP 4 echoes an unknown URI before Layer 2 runs). Prompt/resource backstop errors are `MCPError(-32602)` with fixed messages.

### Security

- Strip the caller-supplied method name SDK 2 echoes in METHOD_NOT_FOUND `data` (both protocol eras); scrub the new `mcp.server.runner` "dropped …" / "no handler for notification" log records.

## [0.7.12] - 2026-11-13

### Changed

- Release built with genefoundry-router v0.10.17 reusable workflows (recovery/attestation fixes).
- CI: re-pin the reusable container CI/release workflows to genefoundry-router v0.10.17 (`2cd86e3`), picking up the release recovery-path platform fix (v0.10.14), `validate-config` applying the evidence assembler's data predicate (v0.10.16), and recovery attestation verification, the GHCR tag race and partial-rerun evidence lookup fixes (v0.10.17).

## [0.7.11] - 2026-11-11

### Security

- Fleet dependency sweep: joserfc 1.8.0 (GHSA fixes, patched >=1.7.6), fastmcp 3.4.11 (>=3.4.10),
  filelock 4.2.10 (>=4.2.1), virtualenv 21.15.6 (>=21.14.9); fastmcp floor raised to 3.4.10.
  Closes Dependabot alerts 25-52 and PRs #107, #111, #113, #115, #116.
- GitHub Actions bumps: setup-python v7.1.0, setup-uv v10.3.3, codeql-action v4.39.1.

## [0.7.10] - 2026-10-28

### Fixed

- Re-release of 0.7.9: pin the router reusable workflows to genefoundry-router v0.10.10, whose
  refreshed control ledger lets the container release pass "Enforce fleet release controls" (0.7.9 was
  tagged but never published).

## [0.7.9] - 2026-10-28

### Security

- Authlib 1.9.1 (CVE-2026-96760 critical, CVE-2026-114615/114616 high) and dnspython 2.9.0
  (CVE-2026-114605 high); both transitive, lock-only bump.

## [0.7.8] - 2026-10-20

### Security

- certifi 2026.10.19: drops emSign root CAs whose intermediate CA keys were compromised (critical).

### Changed

- Dependabot no longer proposes `mcp` major updates (fastmcp caps `mcp<2.0`).
- Unify on Python 3.14 (requires-python, tooling, CI single-version matrix, router reusable workflows v0.10.5); cancel superseded PR runs; Dependabot no longer proposes Python minor jumps.

## [0.7.7] - 2026-10-20

### Security

- Fix Dependabot alert on `mcp` by raising the floor to `mcp[cli]>=1.30.0` (locked at 1.30.0; fixed in 1.30.0).

### Changed

- Dependency sweep: bump `mcp` to 1.30.0, `pydantic` to 2.14.1, `pydantic-core` to 2.50.1, `pydantic-settings` to 2.16.1, `ruff` to 0.17.1, `ast-serialize` to 0.13.1, and the OpenTelemetry packages to 1.45.1 / 0.66b1, plus `orjson`, `typer`, `typing-inspection`, `pre-commit`, `librt`, `mypy` and `fastapi` (lock refresh).
- GitHub Actions: `setup-uv` to v10.3.0, `upload-artifact` to v7.0.2, `codeql-action` to v4.38.3; reusable container workflows pinned to genefoundry-router v0.10.4.

## [0.7.6] - 2026-10-03

- Update FastAPI, pytest-mock, and the OpenTelemetry API/exporter packages.

## [0.7.5] - 2026-10-03

### Security

- Refresh targeted dependency security updates, including PyJWT, and pin reusable container workflows to the verified router v0.9.3 source.

### Changed

- Refresh the digest-pinned Python 3.14 slim base image and update pinned GitHub Actions.

## [0.7.4] - 2026-09-18

### Changed

- Dependabot and security maintenance sweep: bump `gunicorn` (>=26.2.0), `pydantic` (>=2.13.5), `typer` (>=0.27.2), `orjson` (>=3.12.0), `ruff` (>=0.16.8), and `mypy` (>=2.3.1).
- Workflow maintenance: update reusable workflows to `genefoundry-router` v0.9.1, `setup-uv` to v10.1.0, and `codeql-action` to v4.38.0.
- Dependabot configuration: enable grouped dependency updates for python and github-actions ecosystems.

## [0.7.3] - 2026-09-02

### Changed

- Deploy: declare the image's numeric uid:gid in docker/docker-compose.npm.yml so the fleet
  controller can deploy the service; a guard test keeps `user` out of the release Compose files.

## [0.7.2] - 2026-08-31

### Changed

- Consolidate current runtime/tooling updates, use router container workflows at v0.8.3,
  refresh the pinned Python base image, and make the production server restart persistent.
- README validation now identifies the Git remote, so an isolated Git worktree validates
  the repository badges correctly.
- Upgrade Debian packages during the image build and remove bootstrap `setuptools` from the
  production virtual environment to remediate fixable OpenSSL and packaging-tool findings.

## [0.7.1] - 2026-08-10

### Changed

- Publish the tested dependency and CI maintenance sweep, including refreshed
  runtime packages, CodeQL actions, and the released genefoundry-router v0.7.6
  reusable container workflows.

## [0.7.0] - 2026-08-07

### Added

- Panel-list refreshes now publish one immutable UK/Australia generation only
  after all four list fetches succeed. Failed refreshes preserve the prior
  complete generation, and concurrent readers capture one consistent reference.
- Caller-visible refresh freshness is available from diagnostics at
  `data.refresh`, HTTP health at `data.refresh`, and the `search_panels` and
  `get_panel` tools at `_meta.data_freshness`. Health remains a liveness signal
  with HTTP 200 and outer `status: ok` during degraded or stale refresh states.
- Prometheus refresh metrics report total and consecutive failures, generation
  age, and one bounded `disabled|initializing|healthy|degraded|stale` status.

## [0.6.2] - 2026-07-30

### Changed

- **Migrated the container to CPython 3.14** (`python:3.12-slim` →
  `python:3.14-slim`, Debian 13.6, CPython 3.12.13 → 3.14.6) in **both** build
  stages. Superseded the bare Dependabot base bump (#32): shipping a 3.14
  interpreter while every quality gate still ran on 3.12 would have deployed an
  interpreter CI had never executed. The base image, the CI matrix and the
  type-checker target move together here.
- **CI now runs a Python matrix (`3.12`, `3.14`)** instead of a single 3.12 job.
  3.12 is the `requires-python` floor; 3.14 is what the container ships. Testing
  both ends means a future base-image bump inside the supported range can never
  ship an untested interpreter. The coverage gate runs once, on 3.14.
- **Release validation (`release.yml`) now runs on 3.14**, the interpreter the
  tagged image actually ships. The 3.12 floor stays covered by the CI matrix.
- **Unpinned mypy's `python_version`.** It was fixed at `3.12`, so it would have
  kept modelling 3.12 semantics no matter which interpreter ran it — blind to
  stdlib symbols removed in 3.13/3.14. Unpinned, each matrix job type-checks its
  own interpreter, so the shipped 3.14 runtime is now statically checked as 3.14.

### Notes

- `requires-python` deliberately stays `>=3.12` and ruff's `target-version`
  deliberately stays `py312`. Both track the supported *floor*, not the shipped
  interpreter: `>=3.12` is satisfied by the 3.14 container, and a `py314` ruff
  target would let the `UP` rules rewrite code into syntax the declared floor
  cannot run. Raising the floor would also contradict the `Python 3.12+` badge
  that README Standard v1 pins by exact string in the vendored
  `scripts/check_readme.py`.
- `container-release.json` needs no change: `data.mode` is `"none"` and
  `data.image_allowlist` is empty, so this image declares no interpreter-versioned
  content paths for the router's OCI content inspector.

## [0.6.1] - 2026-07-30

### Added

- **Dependabot coverage** (`.github/dependabot.yml`). This repo had no Dependabot
  config, so Dependabot ran *security* updates only — routine version updates for
  Python dependencies, GitHub Actions and the digest-pinned container base were
  never proposed at all. "0 open Dependabot PRs" was the absence of a watcher, not
  health. Adopts the fleet-canonical four-ecosystem config: `uv` @ `/`,
  `github-actions` @ `/`, `docker` @ `/docker`, `docker-compose` @ `/docker`;
  weekly Monday Europe/Berlin, staggered 04:00/04:15/04:30/04:45, limit 5, `deps`
  prefix for packages and `ci` for Actions.

### Changed

- **Lockfile swept** (`uv lock --upgrade`, 45 packages) — the first blanket upgrade
  since the watcher was missing. Notably fastapi 0.137.1 → 0.141.1, uvicorn 0.49.0
  → 0.52.0, mcp 1.28.1 → 1.29.0, fastmcp 3.4.4 → 3.4.5, mypy 2.1.0 → 2.3.0, ruff
  0.15.17 → 0.16.0, pytest 9.1.0 → 9.1.1, typer 0.26.7 → 0.27.0, opentelemetry-\*
  1.42.1 → 1.44.0, protobuf 6.33.6 → 7.35.1, websockets 16.0 → 17.0, certifi
  2026.5.20 → 2026.7.22. `pyproject` floors are unchanged: this repo uses
  minimum-supported bounds with major upper caps and does not mirror the lock.
- **Ruff rule set pinned with `select`** instead of `extend-select`. ruff 0.16
  grows its implicit default rule set from 59 to 413 rules, so `extend-select`
  would have silently inherited ~350 rules this project never opted into. The rule
  list is unchanged and already supersets ruff's pre-0.16 default (E4/E7/E9 + F),
  so the enforced policy is byte-identical and no suppression was added.
- **Container base digest refreshed** — `python:3.12-slim` repinned from
  `sha256:423ed6ab…` to the current `sha256:57cd7c3a…710de`, picking up the Debian
  security rebuilds missed since the original hardening commit. Deliberately stays
  on the 3.12 line (`requires-python >=3.12`, CI pins python-version `"3.12"`, and
  the image lays the venv down at `/opt/venv/lib/python3.12/site-packages`).
  Verified against the new digest: Debian 13.6, Python 3.12.13, the `perl` /
  `perl5.40.1` hardlink pair the Dockerfile asserts on is intact, the production
  build is green and the container answers `/health`.
- **Action pins refreshed**, each verified against upstream tag refs with annotated
  tag objects dereferenced: `actions/checkout` → `3d3c42e5` v7.0.1,
  `actions/setup-python` → `5fda3b95` v7.0.0, `astral-sh/setup-uv` → `c771a70e`
  v9.0.0. `release.yml` was the straggler — its checkout pin was a whole major
  behind (`df4cb1c0` is v6.0.3, which the bare `# v6` comment hid).
  `aquasecurity/trivy-action` (v0.36.0), `actions/upload-artifact` (v7.0.1) and
  `actions/dependency-review-action` (v5.0.0) were verified honest and already
  latest, so they are unchanged.

### Fixed

- **CodeQL was not pinned to a commit at all.**
  `github/codeql-action@ed410739… # v4` is the annotated *tag object* for the
  moving `v4` tag; it dereferences to commit `e46ed2cb` = release v4.35.3.
  Dependabot cannot track a tag-object SHA, so the pin was simultaneously frozen
  and invisible to tooling while the `# v4` comment hid it. Both `init` and
  `analyze` are now pinned to the commit for **v4.37.4**, matching
  genefoundry-router v0.7.3.
- `CITATION.cff` reported version `0.5.7` while the project was at `0.6.0` — two
  releases behind, which the router's `citation --check` gate flags. Synced to
  `0.6.1` with `date-released` corrected to the v0.6.0 release date.

## [0.6.0] - 2026-07-15

### Changed

- Re-vendored the behaviour conformance gate from genefoundry-router `56db958`
  (`docs/conformance/behaviour.py` blob `c69801687`) so live MCP contract checks
  treat not-found example probes as inconclusive and keep empty auxiliary objects from hiding counted rows.

- **BREAKING (`resolve_gene`):** the tool now takes a single required `query`
  (an approved gene symbol or free text); the redundant, un-exampleable
  `gene_symbol` alias is dropped. `query` was already `resolve_gene`'s canonical
  chaining key, and collapsing to one required, example-carrying key makes the
  contract unambiguous and lets the behaviour gate build a valid call for it.
  Callers that passed the former `gene_symbol` argument to `resolve_gene` must
  now pass `resolve_gene(query=...)`. `get_gene_panels` still takes `gene_symbol`.
- **Tool-Schema Documentation Standard v1:** every input property now carries a
  `description`, every required + array parameter carries `examples`
  (`gene_symbol`, `panel_id`, `region`, `panels`, `gene_symbols`), closed
  vocabularies stay `Literal` enums, and bounded numerics (`limit`, `offset`,
  `panel_id`) declare `ge`/`le`. `doc%` 67 → 100.
- **Tool-Surface Budget Standard v1:** `output_schema` is suppressed
  (`output_schema=None`) on every data tool — no model reads `outputSchema`, and a
  dict return still emits `structuredContent` — and `dereference_schemas=False`
  keeps `$defs` by reference. Server surface 7,895t → ~3,631t (outputSchema share
  66% → 17%). `get_panelapp_diagnostics` keeps its output schema (it declares
  `headline`).
- Error codes are closed to the fleet six-value enum: `internal_error` → `internal`;
  an untrusted-text ceiling breach is now `invalid_input` (client-actionable —
  narrow the request) rather than the non-enum `limit_exceeded`.

### Fixed

- **Issue #25 D1 (`get_panels_for_genes` / `get_gene_panels`):** the gene roll-up
  `panel_count` (and `regions`) was computed from the UNFILTERED result set while
  the `panels` array beside it was filtered, so `get_panels_for_genes(SCN1A,
  region=uk, min_confidence=green)` reported `panel_count: 13` next to 10 green
  panels — matching the unfiltered call and inflating gene-triage counts. Count
  and regions now reflect the filter and agree with the panels array and the
  sibling `get_gene_panels` count.
- **Issue #25 D4 (`get_panel`):** a non-positive `panel_id` (e.g. `-1`) was
  interpolated into `/panels/-1/` and PanelApp answered with an unrelated real
  panel (COVID-19 research) returned with `success: true` — a negative-index leak.
  A non-positive `panel_id` is now rejected with `invalid_input` on every path
  (`get_panel`, `get_panel_genes`, `compare_panels` refs, and the `PanelRef`
  schema `ge=1`).
- **Issue #25 D3 (`resolve_gene` / `get_gene_panels`):** an HGNC CURIE in the
  lookup position was passed to `/genes/?entity_name=`, where it missed on UK but
  loosely matched on AU — succeeding with a silently dropped region. An HGNC CURIE
  as the lookup key is now rejected with `invalid_input` naming `gene_symbol`.
  `get_gene_panels`'s `hgnc_id` result FILTER is validated too: a malformed value
  is `invalid_input` and a well-formed value that matches no entity is `not_found`,
  never a silent zero-row success.
- **Issue #25 D5 (`isError`):** error envelopes were returned as plain dicts, which
  FastMCP wraps with `isError: false`, so a client branching on MCP `isError` saw a
  successful call. Every error envelope now carries `isError: true` (via a single
  `ToolResult(is_error=True)` chokepoint) while keeping the structured envelope.
- `search_panels` / `get_panel_genes` now emit a boolean `has_more` so a partial
  page declares that more results exist (the rich `truncated` block is a dict, not
  the boolean flag a paging client checks).
- `get_panel` and `get_panel_genes` advertised `region` as
  `"uk" | "australia" | "both"` while the service rejects `"both"` (panel ids are
  per-region). A client that read the input schema, saw `both` was a legal enum
  value, and sent it, paid a round trip for an `invalid_input` error. The
  advertised enum is now exactly the two values the runtime accepts, so the call
  is rejected at the schema boundary. The service-layer guards stay as defence in
  depth (`PanelAppService` is also a public Python API). Research use only; not
  for clinical decision support.

### Changed

- `compare_panels` now advertises a typed `panels[]` ref
  (`{panel_id: int, region: "uk" | "australia"}`, 2-5 items) instead of a freeform
  `dict`, so an agent reads the ref contract from the schema instead of
  discovering it from a runtime error. The caller-visible error envelope is
  unchanged (`invalid_input`); its `field_errors[].field` now pins the offending
  ref (e.g. `panels.0.region`). Extra keys on a ref are still accepted and stripped
  (a panel row from a `search_panels` result can be passed straight back), and
  `panel_id` still accepts a stringified integer.
- An `invalid_input` rejected at the schema boundary now names the allowed values
  (e.g. ``Allowed: 'uk' or 'australia'``) instead of only "Value is not one of the
  allowed options", so a caller still learns what to send. The allowed values come
  from the server's own `Literal` members; the rejected input and pydantic's own
  message are still never echoed.
- `get_server_capabilities` and the `panelapp://reference` resource now state that
  **both** `get_panel` and `get_panel_genes` require a concrete region (they name
  only `get_panel` before), so an agent reading the prose instead of the schema
  cannot infer that `get_panel_genes(region="both")` is valid.
- `get_gene_panels` now **requires** `gene_symbol` in its schema. PanelApp is queried
  by gene symbol, so the service always rejected hgnc-only input -- but the schema
  advertised `gene_symbol` as optional, which made `get_gene_panels(hgnc_id=...)`
  schema-valid and then runtime-rejected. `hgnc_id` remains an optional filter over
  the hits. The service guard stays as defence in depth.
- Only `get_panelapp_diagnostics` declares `headline` in its output schema; the other
  eight tools advertised the field in the shared envelope but never emitted it.

### Documentation

- Removed the HGNC-lookup fiction from **every** surface. This server has no HGNC
  index: PanelApp is queried by gene symbol (`GET /genes/?entity_name=SYMBOL`), so an
  HGNC id is not a query key anywhere. The server instructions offered "resolve_gene
  to normalize a symbol/HGNC id", the capabilities called `hgnc_id` a "disambiguation
  filter", and `AGENTS.md` listed an HGNC CURIE as a gene identifier. All corrected;
  `hgnc_id` is documented as what it is -- an optional filter over `get_gene_panels`
  hits.
- `resolve_gene` no longer claims disambiguation: `matches[]` always holds exactly the
  one rolled-up gene (there is no ambiguity branch, flag, or error code).
- Search is documented as what it is: every query token must word-prefix-match a whole
  word (so `renal` does not match `adrenal`), ranked name > relevant disorders >
  disease group. It was described as "substring" matching (`docs/architecture.md`,
  `docs/data-lifecycle.md`) and as "FTS" (`docs/usage.md`, `panelapp://usage`).
- `AGENTS.md` now states the concrete-region rule for `get_panel` / `get_panel_genes`.
- `docs/superpowers/` is marked as a historical design record (it describes an
  `AmbiguousQueryError` and an hgnc lookup that were never built).
- Corrected four contract claims that the runtime does not honour: `resolve_gene`
  never accepted an `hgnc_id` argument (README, `docs/usage.md`); `get_gene_panels`
  is not cursor-paged (`panelapp://usage`, `panelapp://reference`); only the
  diagnostics response carries a `headline` (`docs/usage.md`); and `ambiguous_query`
  is not an error code the server can emit, while `limit_exceeded` (which it does
  emit) was missing from the taxonomy (`docs/architecture.md`,
  `panelapp://reference`). Guarded by `tests/unit/test_docs_contract.py`, which
  derives every claim from the live schemas / capabilities.
## [0.5.7] - 2026-07-14

### Fixed

- **The release workflow's production Compose check never supplied the image pin it fails
  closed without**, so it errored on every release since the prod overlay started requiring
  a digest-addressed image. It now passes a placeholder reference, so the step checks what
  it is meant to check: that the production Compose model is valid.

## [0.5.6] - 2026-07-14

### Changed

- **The NPM deployment pulls the released image instead of building from source.**
  `docker/docker-compose.npm.yml` carried `build:`, so a deploy rebuilt the image on the
  server even though CI had already published an attested, digest-addressable image to
  GHCR — the published image was never consumed. The overlay now requires
  `PANELAPP_LINK_IMAGE` pinned to a digest and fails closed when it is unset. Nothing
  else changed: `container_name`, the Compose project name, the healthcheck, networks,
  tmpfs and the cache/rate-limit `environment` are all preserved, so the deployed
  topology is untouched. Research use only; not for clinical decision support.

## [0.5.5] - 2026-07-13

### Fixed

- Re-pin the reusable container CI and container release callers to the corrected
  GeneFoundry container release standard, which fixes latent defects in the shared
  release pipeline (notably GHCR authentication before the version alias is
  pushed). No runtime behaviour change. Research use only; not for clinical
  decision support.

## [0.5.4] - 2026-07-13

### Added

- Adopt the GeneFoundry container release standard with SHA-pinned reusable
  container CI/release callers, release metadata, digest-only production Compose,
  and complete OCI image labels. Research use only; not for clinical decision
  support.

## [0.5.3] - 2026-07-12

### Fixed

- Release the HTTP policy v1 remediation, including bounded retries, redirect
  handling, and upstream request safety controls. Research use only; not for
  clinical decision support.

## [0.5.2] - 2026-07-11

### Security (defense in depth)

- Guard FastMCP-core not-found reflection: a hostile unknown tool name, unknown/
  malformed resource URI, or unknown prompt name can no longer reflect the caller-
  supplied name/URI -- nor its control/zero-width/bidi/NUL code points -- into any
  caller-visible frame, any framework log record, or (uniquely for this backend,
  which ships an `otel` extra with `opentelemetry-sdk`) a recording OpenTelemetry
  span. Layer 1 registry preflight returns a fixed name-free envelope before core
  dispatch (so no OTel tool span is created); `on_read_resource` re-raises fixed
  URI-free errors; a protocol-handler backstop severs the `prompts/get` "Unknown
  prompt: '<name>'" caller echo (`panelapp_link/mcp/middleware.py`); a marker-based
  scrub filter neutralizes the FastMCP/MCP framework log records that reflect the
  name/URI at any level -- attached to each source logger, FastMCP's non-propagating
  Rich handlers, root, and `mcp.shared.session` (`panelapp_link/mcp/log_filters.py`);
  and a span-exception redactor scrubs a recording span's name, caller-controlled
  attributes, exception events, and status
  (`panelapp_link/observability/tracing.py`). All error strings are fixed constants.
  Research use only.

## [0.5.1] - 2026-07-11

### Security (defense in depth)

- Caller-visible error messages are sanitized and severed of upstream/transport/
  exception detail and control/zero-width/bidi/NUL code points; argument-
  validation, unknown-tool, and unknown-resource paths return fixed input-free
  errors that never echo the caller-supplied name/URI. Research use only.

## [0.5.0] - 2026-07-11

### BREAKING

- **Curator prose is now fenced as a typed `untrusted_text` object (Response-
  Envelope Standard v1.1), never a bare string.** These MCP surfaces now emit
  `{kind: "untrusted_text", text, provenance: {source, record_id, retrieved_at},
  raw_sha256}` in place of the raw string:
  - `get_panel` `/panel/description` + `/panel/types/*/description`,
  - `search_panels` `/panels/*/description` + `/panels/*/types/*/description`
    (both panel tools route through the shared `shape_panel` boundary),
  - `get_panel_genes` `/entities/*/phenotypes` + `/entities/*/evidence`
    (`shape_entity`; each list element fenced as its own object).

  `text` is NFC-normalized with control/zero-width/bidi code points removed
  (`panelapp_link/mcp/untrusted_content.py`, copied verbatim from the
  fleet-reference `pubtator-link` fence); `raw_sha256` is the digest of the
  pre-normalization bytes. `record_id` is **region-qualified** because PanelApp
  panel ids are per-region: `panel:{region}:{id}` for the panel description,
  `panel:{region}:{id}#type:{slug}` for a panel type, and
  `panel:{region}:{id}#gene:{symbol}` (falling back to `#entity:{name}` for
  region/str entities) for phenotypes/evidence. Standard/full response modes
  only; minimal/compact are unaffected. `enforce_untrusted_text_limits` guards
  every response over the whole payload (`get_panel`: default 128 for the single
  record; `search_panels` + `get_panel_genes`: a generous 10000-object ceiling,
  since a page of up to 500 records each carrying several fenced prose fields can
  legitimately exceed the bare 128 default — the 2 MiB/object + 8 MiB/total byte
  limits remain the DoS floor). A limit breach surfaces as an explicit typed
  `limit_exceeded` error code (never a generic `internal_error`), advertised in
  `get_server_capabilities`. This is defense in depth: the router already treats
  a `kind: untrusted_text` subtree opaque; fencing types upstream prose as data
  at the source. Research use only; not clinical decision support.

## [0.4.0] - 2026-07-11

### Security

- **Re-enable FastMCP 3.4.4 strict Host/Origin protection (default-deny).** The
  MCP Streamable-HTTP transport now enforces strict `Host`/`Origin` validation
  again on FastMCP 3.4.4, with configurable `ALLOWED_HOSTS`/`ALLOWED_ORIGINS`
  allowlists that default to deny. The previous version-safe guard that
  pre-empted the FastMCP 3.4.3 host-origin 421 is superseded by first-class
  allowlist configuration. **Deploy prerequisite:** the proxied public host must
  be present in the allowlist or the router federation will receive HTTP 421 —
  see `strato_v6_docker_npm#3`. New guard tests lock the behaviour
  (`tests/test_host_origin_guard.py`).

## [0.3.3] - 2026-07-07

### Security

- **Harden the inbound trust boundary of this unauthenticated backend.** CORS
  credentials are now **off by default** (`cors_allow_credentials=False`): the
  backend holds no cookies/session, so credentialed CORS is meaningless, and the
  app now **fails closed at startup** if credentials are ever enabled together
  with a `*` origin. The base `docker/docker-compose.yml` now **loopback-binds**
  the published host port (`127.0.0.1:…`) so copying it to a server never
  publishes the backend on the public IP past the host firewall; production
  still fronts the container via the router / reverse-proxy overlays. New guard
  tests lock both behaviours (`tests/test_cors.py`,
  `tests/test_docker_compose_loopback.py`); the CORS guard asserts the verb list
  wired into the installed middleware, not just the settings object.

## [0.3.2] - 2026-07-03

### Fixed

- **MCP `serverInfo.version` now advertises the package version, not the FastMCP
  framework version.** The `FastMCP(...)` constructor in the MCP facade was
  created without a `version=` argument, so the `initialize` response reported the
  installed FastMCP framework version (e.g. `3.4.2`) instead of the package
  version. The facade now passes `version=__version__`, single-sourcing the MCP
  server version from package metadata in lockstep with `/health` and structured
  logs. A guard test (`tests/unit/test_version_single_source.py`) locks
  pyproject → installed metadata → `__version__` → MCP `serverInfo.version` to one
  value.

## [0.3.1] - 2026-06-29

### Security

- Adopt the **GeneFoundry Container & Deployment Hardening Standard v1**
  (closes #4): pin the base image by digest
  (`python:3.12-slim@sha256:423ed6a…`), add a CI container scan + SBOM workflow,
  and never send CORS credentials with a wildcard origin.

## [0.3.0] - Unreleased

### Added

- **`compare_panels`** — diff the genes of **2–5** panels server-side. Returns
  `shared`, `only_in` (genes unique per `panel_id@region`), `confidence_deltas`
  (per-panel label for differing genes), and a `summary` (`n_shared`, `n_union`).
  Each ref needs a concrete region (`uk`/`australia`); `both` is rejected.
- **`get_panels_for_genes`** — batch gene→panel membership for up to 20 symbols in
  one call (per gene: `panel_count`, `max_confidence_label`, panels). Unknown
  symbols collect in `not_found`; over-cap input is truncated. The cap is
  configurable via `PANELAPP_LINK_DATA__GENE_BATCH_CAP` (default 20). Fan-out
  rides the shared cache + concurrency semaphore for upstream politeness.
- **`confidence_counts`** on panel detail (`get_panel` in `standard`/`full`) — a
  per-entity-type traffic-light tally, e.g. `{"gene": {"green": N, "amber": N,
  "red": N}}`. Additive: `entity_counts` is unchanged (still integer totals).
- **Opt-in OpenTelemetry OTLP tracing.** `setup_tracing()` installs an OTLP
  `TracerProvider` on startup when `PANELAPP_LINK_OTEL__ENABLED=true` and the new
  `otel` extra is installed (`pip install 'panelapp-link[otel]'`). No-op
  otherwise; the optional console exporter is stderr-only and suppressed under the
  stdio transport so it can never corrupt the MCP JSON-RPC channel.
- The hosted surface is now **9 read-only tools** (advertised in capabilities and
  `panelapp://usage`).

### Changed

- **Leaner `minimal` mode `_meta`** for sweep / agent-loop workloads: drops the
  per-region `upstream` / `upstream_ms` timing and the redundant `citation_short`
  (the cacheable `citation_ref` stub still rides), and trims `next_commands` to the
  single highest-value step.
- **Trimmed per-tool descriptions** (`search_panels`, `get_panel`,
  `get_panel_genes`, `get_gene_panels`) to cut the per-request token tax; the full
  workflow guidance lives in `get_server_capabilities` and `panelapp://usage`.
- `resolve_gene` prose now names the real `max_confidence_label` field instead of
  the prose "strongest confidence".

### Fixed

- **M1 — full-mode panel count fields.** `full` mode leaked the upstream
  `number_of_genes` / `number_of_regions` / `number_of_strs` names while every
  other mode used `n_genes` / `n_regions` / `n_strs`, so consumers broke when
  widening verbosity. The shaper now emits `n_*` in **all** modes; the shared
  count fields are mode-invariant.

## [0.2.0] - Unreleased

### Changed

- **Switched to a pure live-API backend.** PanelApp-Link now queries the public
  Genomics England (UK) and PanelApp Australia REST APIs **per request** and
  memoizes raw payloads in an in-memory TTL cache (default 6h,
  `PANELAPP_LINK_DATA__CACHE_TTL=21600`). The server is stateless: no local
  database, no data directory, no volume, and no build step. Politeness is tuned
  for live use — low concurrency (default 4), jittered backoff, and `Retry-After`
  handling for PanelApp's HTTP 429 throttling.
- **Tool-to-API mapping.** `get_gene_panels` / `resolve_gene` →
  `GET /genes/?entity_name=SYMBOL` (one call per region); `get_panel` /
  `get_panel_genes` → `GET /panels/{id}/`; `search_panels` fetches the cached
  panel list and filters in memory; signed-off status comes from the cached
  `GET /panels/signedoff/`. The 7-tool surface and arguments are unchanged.
- **Diagnostics & capabilities** now report the live sources and cache state
  (TTL, entries) instead of build provenance and per-region freshness timestamps.

### Removed

- **The SQLite mirror, the `ingest/` crawler, the `data/` store (schema + read-only
  repository), and the in-app refresh scheduler.** Data is no longer mirrored
  locally.
- **The `panelapp-link-data` CLI** (`build` / `refresh` / `status`) and its
  `make data*` targets — there is no build step to run.
- **Data/store/refresh config:** `data_dir`, `db_filename`, `auto_bootstrap`,
  `refresh_enabled`, `refresh_interval_hours`, `refresh_jitter_seconds`,
  `build_lock_timeout`. The `data_unavailable` error code is gone (no database to
  be unavailable).

## [0.1.0] - 2026-06-16

Initial release. PanelApp-Link is a read-only MCP + FastAPI server that mirrors
**both** PanelApp instances — Genomics England PanelApp (UK) and PanelApp
Australia — into a local SQLite database and answers panel/gene questions over
either or both regions. A drop-in sibling of the `*-link` MCP fleet.

### Added

- **Both-region PanelApp mirror.** An async ingest pipeline crawls the public UK
  and Australia PanelApp REST APIs (`/panels/`, `/panels/signedoff/`,
  `/panels/{id}/`; no auth), merges the signed-off version + date into each
  panel, and builds a read-only SQLite + FTS5 store. The MCP tools query SQLite
  only — no live API calls at request time.
- **All three entity types.** Genes, regions (CNVs), and STRs (short tandem
  repeats) are ingested and queryable, each carrying its traffic-light
  confidence (green / amber / red), mode of inheritance, phenotypes, and
  type-specific fields.
- **Cross-region gene roll-up.** A `gene` table aggregates each gene across both
  regions (panel count, regions present, max confidence) for fast
  gene-to-panels lookups.
- **7 MCP tools** with token-efficient `response_mode` shaping
  (`minimal` | `compact` | `standard` | `full`), typed `outputSchema`,
  plain-English headlines, and ready-to-call `_meta.next_commands` chains on
  success **and** error envelopes:
  - `search_panels`, `get_panel`, `get_panel_genes`
  - `get_gene_panels`, `resolve_gene`
  - `get_server_capabilities`, `get_panelapp_diagnostics`
- **`region` argument** (`uk` | `australia` | `both`, default `both`) on the data
  tools, and `min_confidence` filtering by traffic-light rank
  (green = only green; amber = amber + green; red = all).
- **Confidence normalization.** `confidence_level` (int or string from upstream)
  is cast to `str` and mapped to a `confidence_label` and `confidence_rank` at
  ingest time, so filtering and ordering are stable.
- **Ingest CLI** (`panelapp-link-data`): `build` (force full crawl + rebuild),
  `refresh` (incremental — re-list, compare panel versions, re-fetch only
  changed/new panels), `status` (print build provenance).
- **Data lifecycle.** Idempotent build-on-startup via the container entrypoint, an
  optional in-app conditional-refresh scheduler (unified/http transports), a
  cross-process build lock, and atomic database swaps.
- **Three transports** from one codebase: `unified` (REST + MCP on one port),
  `http`, and `stdio` (for Claude Desktop and similar local clients).
- **Agent-discoverable resources:** `panelapp://capabilities` (JSON),
  `panelapp://usage`, `panelapp://reference`, `panelapp://license`,
  `panelapp://citation`, and `panelapp://research-use`.
- **Typed error envelopes:** `invalid_input`, `not_found`, `ambiguous_query`,
  `data_unavailable`, `upstream_unavailable`, `rate_limited`, `internal_error`,
  each with `retryable`, a `recovery_action`, and recovery `next_commands`.
- **Observability:** every `_meta` carries a `request_id` and server-side
  `elapsed_ms`; `get_panelapp_diagnostics` reports build provenance, per-region
  panel counts, and data freshness.
- **Packaging:** multi-stage Docker image, dev + production Compose files, CI and
  release GitHub Actions workflows, README, AGENTS.md / CLAUDE.md, architecture /
  usage / data-lifecycle docs, and a Claude Desktop config sample.

### Data sources & license

- **Code:** MIT.
- **Data:** Genomics England PanelApp and PanelApp Australia content under their
  respective terms. Research use only; not clinical decision support.
