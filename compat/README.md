# Controlled Flexprice compatibility source

## Responsibility

`agent-teams-ai/flexprice-compat` owns the bounded provider source changes,
build inputs and qualification evidence needed to use Flexprice with GetTok
Commerce. The repository is a public fork of `flexprice/flexprice`, created on
2026-12-05. Its initial main revision exactly matches the audited upstream
revision `409ade1266dffecf172dcf47654554fb3b8dadad`.

GetTok Commerce owns Merchant/Application, the authoritative billing account,
catalog and pricing, agreements and subscriptions, entitlement lifecycle,
credits and the spendable ledger, commercial reservations and settlement.
Flexprice may receive operational projections and perform expressly delegated
provider operations after their qualification. Its local customer, invoice,
subscription and payment rows are provider operational records. They cannot
become another source of commercial admission or spendable funds.

The [Platform commercial authority decision](https://github.com/agent-teams-ai/agent-teams-platform/blob/main/docs/decisions/0011-gettok-commerce-commercial-authority.md)
owns that cross-product boundary. The [Platform delivery plan](https://github.com/agent-teams-ai/agent-teams-platform/blob/main/docs/architecture/shared-billing-flexprice-implementation-plan.md)
owns consumer sequencing. [This fork's phased plan](plan.md) owns the provider
patches and their actual acceptance evidence. Preserve those distinct owners.
While the Platform decision is staged for main, its review location is
[Platform PR 76](https://github.com/agent-teams-ai/agent-teams-platform/pull/76).

## Local classification and actual readiness

The owner created this fork for the compatibility work and delegated the
remaining engineering choices on 2026-12-05. The local Docs applicability choice
is **consumer**: this repository will maintain organization-owned architecture,
integration and operating documentation. It is neither a Docs protocol producer
nor a governance controller. Source provenance remains **fork**, with parent
`flexprice/flexprice`; classification never changes that fact.

| Axis | Current state | Completion evidence |
| --- | --- | --- |
| Repository identity | Observed public fork, ID `1484873955` | [GitHub repository metadata](https://api.github.com/repos/agent-teams-ai/flexprice-compat) |
| Docs applicability | Consumer selected locally | This owner-scoped record and its reviewed source revision |
| Central registration and Docs admission | Pending admission | The central registration/admission owner must accept the actual fork identity and qualify the selected ordinary Docs route |
| New-repository bootstrap route | `not_applicable_external_fork` | Current policy and inventory observer explicitly exclude forks; revisit if the provenance or policy changes |
| Source baseline | Pinned in [source-lock.json](source-lock.json) | `python3 compat/check_source.py` |
| Provider patch set | Empty | First implemented patch, its exact diff, migrations and meaningful tests |
| Provider correctness | Not qualified | Real persistence, failure/recovery and provider sandbox gates in [plan.md](plan.md) |
| Reproducible image | Not qualified | Resolved base-image digests, deterministic build inputs, SBOM, provenance and actual image digest |
| Production use | Not qualified | Deployment-specific evidence and a separately recorded cutover decision |

The [central admission policy](https://github.com/agent-teams-ai/.github/blob/main/docs/repository-admission.md#supported-configuration-contract)
excludes external forks from the new-repository bootstrap route. The actual
[inventory bootstrap observer](https://github.com/agent-teams-ai/.github/blob/main/scripts/repository-bootstrap-observation.ts)
skips a repository when `repository.fork` is true before inspecting its stack
(observed source blob `f914807cd0e197f916c66aa8604f3722dbb4272a`). Therefore the
JavaScript/TypeScript checker's unsupported-stack state is not an additional
admission blocker for this fork. Native Go tests, source/build evidence and
applicable quality rules still govern the capabilities claimed here. Adding a
dummy Node application or a no-op gate would supply none of that evidence.

The [individual registration supplement](https://github.com/agent-teams-ai/.github/blob/main/docs/repository-registration.md)
currently supports original repositories only. It cannot accept this fork by
changing `is_fork` to false. The central owner must use a reviewed fork-capable
registration path or a coordinated complete inventory and policy update.
This bootstrap does not create a second registration authority or claim that a
passing local script resolves that central limitation.

## Bootstrap contents and commands

| Path | Purpose |
| --- | --- |
| [source-lock.json](source-lock.json) | Exact upstream commit/tree, critical source blobs, empty patch series and the bounded bootstrap file list |
| [check_source.py](check_source.py) | Read-only verification of source ancestry, upstream bytes and the complete tracked/untracked delta |
| [test_check_source.py](test_check_source.py) | Disposable Git cases for permitted controls and refusal of unknown source, wrong identity, missing bytes and symlinks |
| [plan.md](plan.md) | Phases, source findings, invariants, migrations, test matrix, review rounds and release exits |
| [compat-source workflow](../.github/workflows/compat-source.yml) | Cheap source checks on every main pull request and main push; no credentials or provider calls |

Run from the repository root with Python 3 and Git:

```sh
python3 compat/check_source.py
python3 -m unittest discover -s compat -p 'test_*.py' -v
git diff --check
```

The source checker reads enough local history to prove the pinned ancestor and never fetches or applies
patches. It checks the current working tree as well as committed changes. Its
output deliberately reports `provider_behavior_qualified: false`. The manifest
and checker are reviewed inputs, not a cryptographic approval, a source
architecture engine or a replacement for native Go tests.

Changing a provider file currently fails the source check. The first provider
patch must introduce its bounded patch-series contract in the same reviewed
change. Derive patch paths, ordering and digests from the actual Git history
and source diff. Add only purpose and executed evidence that Git cannot supply;
do not maintain a manually mirrored patch series. Never broaden the whole
upstream tree into an unrestricted allowlist to make a check pass.

## Build and operational boundary

The observed upstream module requires Go 1.27.2 and Paddle Go SDK v4.2.0. The
selected qualification toolchain is Go 1.27.4. The upstream Dockerfile uses Go
1.27.3 image tags, a mutable Alpine tag, network package installation and a
separate dbmate dependency graph. These observations do not establish a
reproducible image. Phase 1 locks and verifies the complete actual build closure.

All jobs in the twelve inherited publication, SDK, deployment, revert and
repository-maintenance workflows require the official upstream repository
identity. Fork pushes, releases, schedules and manual dispatches cannot run
those jobs. Existing read-only test, security, migration and Helm validation
workflows remain available; [the source lock](source-lock.json) lists the exact
workflow guard changes. Compatibility publication will need its own scoped
artifact workflow after qualification. Do not supply this fork with production credentials or point
its inherited deployment configuration at an upstream or customer environment.
Provider tests use disposable tenant/environment/connection identities and a
Paddle sandbox. No real payment, live migration or production cutover follows
from a green bootstrap check.

The upstream license files and enterprise source boundaries remain intact.
Select and record the actual permitted build variant before distributing an
image; the upstream Dockerfile currently defaults its build label to Enterprise.
Changing that label does not change the source included in an artifact or its
license obligations. Any Community claim needs evidence from source inclusion,
build constraints and the actual upstream license files.

## Updating the upstream baseline

1. Select an immutable upstream candidate and compare it with the current pin.
2. Review every affected provider, persistence, workflow and configuration path.
3. Reconcile the ordered patch set without fuzzy application or hidden changes.
4. Run the affected local, database, sandbox and artifact gates on that candidate.
5. Review the new source lock and exact resulting diff before publishing it.
6. Keep the previous image and compatible migrations available for the documented
   rollback envelope; unresolved effects and inbox records remain durable.

An upstream version bump does not grant a wider capability, change Commerce
authority, or convert old sandbox evidence into evidence for the new source.
