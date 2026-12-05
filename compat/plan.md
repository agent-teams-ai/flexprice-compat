# Flexprice compatibility delivery plan

Status: provider implementation plan and source bootstrap, 2026-12-05.
Source: `flexprice/flexprice@409ade1266dffecf172dcf47654554fb3b8dadad`.
Repository owner: `agent-teams-ai/flexprice-compat`.

## 1. Outcome, authority and present evidence

Deliver one qualified provider integration through which GetTok Commerce can
project accepted usage and request explicitly scoped collection operations.
Commerce remains the authority for accounts, prices, contracts, entitlements,
credit grants, reservations and spendable balances. A Flexprice customer,
subscription, invoice or payment is an operational projection or provider
record. It cannot grant admission or create spendable credit by itself.

The owner created this public upstream fork and delegated the remaining design
and review work. This plan chooses the concrete provider boundaries and gates.
The [Platform decision](https://github.com/agent-teams-ai/agent-teams-platform/blob/main/docs/decisions/0011-gettok-commerce-commercial-authority.md)
owns the commercial boundary, and the [Platform implementation plan](https://github.com/agent-teams-ai/agent-teams-platform/blob/main/docs/architecture/shared-billing-flexprice-implementation-plan.md)
owns the sequence across repositories. While that decision is staged for main,
[Platform PR 76](https://github.com/agent-teams-ai/agent-teams-platform/pull/76)
is the review location. This file owns provider changes and their evidence.

Implemented by this bootstrap: source identity and file observations, a bounded
source checker with disposable Git tests, a secretless source workflow, local
consumer applicability, and official-repository guards on the inherited
effectful workflows. The upstream provider patch series is still empty. The
guarded workflow changes are bootstrap controls, not provider fixes. No payment,
inbox, database schema, metering behavior or production deployment has been
qualified by this change.

| Evidence axis | Present state | Evidence that changes the state |
| --- | --- | --- |
| Fork identity and baseline | Observed and recorded in [source-lock.json](source-lock.json) | A new reviewed upstream revision and complete source diff |
| Local Docs role | Consumer | Central admission result on the actual repository identity |
| Central Docs admission | Pending; consumer role selected locally | Actual central registration and the applicable Docs admission gates |
| New-repository bootstrap | Not applicable to this external fork | Current policy and inventory observer exclude fork identities; reevaluate if provenance or policy changes |
| Source scope | Locally checkable; no provider patches | Executed source-check result on the exact candidate |
| Provider behavior | Not qualified | Phases 2–8 executed against the candidate and its actual dependencies |
| Image and production | Not qualified; image digest absent | Phase 1 artifact evidence and phase 9 deployment evidence |

## 2. Design decisions and non-negotiable properties

1. **One commercial owner.** Commerce supplies an opaque billing account and
   operation identity. Neither email, provider customer metadata nor a default
   provider billing entity selects a payer. Flexprice must not become a second
   credit ledger or silently recalculate a Commerce reservation.
2. **Scoped identities.** Bind the Commerce account to a specific provider
   deployment, tenant, environment, connection and customer. When billing
   entities are enabled, the binding includes the required entity scope. An
   account-only or customer-only cache key is insufficient.
3. **Local atomicity.** Provider records, provider inbox state and their local
   recovery markers share a provider database transaction where possible.
   Commerce business state and its outbox share a separate Commerce transaction.
   There is no transaction spanning the databases or a provider network call.
4. **Stable identity, checked content.** Retries reuse an immutable operation
   identity and canonical payload fingerprint. The same identity with different
   amount, currency, account, connection or event content is a durable conflict.
5. **Unknown outcomes are durable.** A timed-out provider call can have succeeded.
   Lease expiry, a workflow retry or process restart cannot authorize another
   charge. Preserve the ambiguous attempt until authoritative evidence resolves
   it, or hold it for scoped reconciliation.
6. **Acknowledgment follows durable acceptance.** A webhook is accepted only
   after verified receipt has committed. A usage HTTP response is transport
   evidence; its downstream metering and commercial consequences need their
   own observable proof.
7. **Existing records remain repairable.** Seeing a payment does not prove its
   invoice or downstream event was reconciled. Replays resume incomplete local
   stages without another external payment or credit grant.
8. **Runtime qualification is specific.** Evidence names source, patch set,
   image digest, dependency versions, rendered configuration, tested scopes and
   executed commands. A source grep, mock endpoint or ClickHouse row count alone
   cannot qualify a product flow.

The first useful implementation is a single account/connection sandbox slice:
known scoped customer, one Commerce-owned collection intent, one observed
provider payment, one resumable invoice result and one Commerce receipt. Do not
build a general billing platform, provider registry or workflow framework to
complete that slice.

## 3. Findings from the pinned source

These findings describe inspected source, not production observations. Every
source link is pinned to the baseline; recheck the affected findings on an
upstream update.

| ID | Observed source behavior | Consequence and required change |
| --- | --- | --- |
| F1 | [Paddle invoice sync](https://github.com/flexprice/flexprice/blob/409ade1266dffecf172dcf47654554fb3b8dadad/internal/integration/paddle/sync_service.go) calls `CreateSubscriptionCharge`, then lists transactions by subscription and origin, newest first with one result. | The newest transaction is not proof of correlation with this operation. Persist intent before dispatch and bind only authoritative operation evidence. |
| F2 | The same sync path writes invoice metadata and the entity mapping after the provider effect; a metadata write failure is logged and execution continues. [Workflow](https://github.com/flexprice/flexprice/blob/409ade1266dffecf172dcf47654554fb3b8dadad/internal/temporal/workflows/paddle_invoice_sync_workflow.go) retries the sync activity up to three times. | Lost acknowledgments and partial persistence need a durable unknown state and resumable local writes. Changing retry count does not solve them. |
| F3 | [External payment processing](https://github.com/flexprice/flexprice/blob/409ade1266dffecf172dcf47654554fb3b8dadad/internal/integration/paddle/payment.go) checks gateway ID and returns when it exists, before invoice reconciliation. Payment creation and status update are separate; update failure attempts deletion. | A replay can skip an incomplete invoice, and cleanup can erase useful recovery evidence. Resume durable stages instead of assuming existence means completion. |
| F4 | [The payment schema](https://github.com/flexprice/flexprice/blob/409ade1266dffecf172dcf47654554fb3b8dadad/ent/schema/payment.go) has a tenant/environment/gateway/gateway-ID partial index without `Unique`; the scoped idempotency-key index is unique. | Read-then-create is not concurrency control. Define the true gateway namespace, preflight existing collisions and add database-enforced uniqueness. |
| F5 | [The webhook handler](https://github.com/flexprice/flexprice/blob/409ade1266dffecf172dcf47654554fb3b8dadad/internal/integration/paddle/webhook/handler.go) dispatches business work inline and has no durable inbox; several handler errors are logged and swallowed. | Provider redelivery alone cannot repair all acknowledged partial work. Verify and persist before acknowledgment, then use recoverable workers. |
| F6 | [Paddle payment code](https://github.com/flexprice/flexprice/blob/409ade1266dffecf172dcf47654554fb3b8dadad/internal/integration/paddle/payment.go) does not implement payment-link creation; [provider resolution](https://github.com/flexprice/flexprice/blob/409ade1266dffecf172dcf47654554fb3b8dadad/internal/ee/service/payment_provider_resolver.go) does not advertise Paddle. Amount conversion logs malformed integer input and returns zero. | Do not advertise generic Paddle checkout or treat zero as a parsing fallback. Qualify the actual supported collection route and reject malformed monetary data. |
| F7 | [Meter configuration](https://github.com/flexprice/flexprice/blob/409ade1266dffecf172dcf47654554fb3b8dadad/internal/config/config.yaml) disables single-event Redis dedup by default, enables bulk dedup and has a 24-hour default TTL. [Meter processing](https://github.com/flexprice/flexprice/blob/409ade1266dffecf172dcf47654554fb3b8dadad/internal/ee/service/meter_usage_tracking.go) can continue after Redis lock errors. | The selected endpoint, replay horizon, Redis failure policy, aggregates and post-insert effects all need evidence. A duplicate-replacing storage table is insufficient. |
| F8 | [Dockerfile](https://github.com/flexprice/flexprice/blob/409ade1266dffecf172dcf47654554fb3b8dadad/Dockerfile) uses version tags, network package installs and a separate dbmate build graph; its build label defaults to Enterprise. | Record the full immutable build closure and actual license/source variant before claiming reproducibility or distributing an image. A different build label alone changes neither. |

## 4. Phases and dependencies

The quantities below are planning ranges, not measured completion claims or
deadlines. They cover reviewed handwritten production code and tests; generated
Ent/SQL artifacts are counted separately in each change. One engineering day
means focused implementation and review, excluding external queue time.
The C/N/U convention matches the Platform plan: complexity, expected reliability
for the declared scope after its gates, and estimate confidence, each out of 10.
These are engineering judgments, not percentages, measured availability or
current qualification. Phases 3, 5 and 6 have the highest financial failure cost;
Paddle correlation and checkout evidence materially affect their uncertainty.

| Phase | Dependency and result | Approximate code / test lines | Days | C /10 | N /10, after gates | U /10 |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | Existing fork → honest bootstrap and admission route | 150–300 / 100–250, plus docs | 1–2 | 3 | 9 | 8 |
| 1 | Phase 0 → immutable build inputs and evidence envelope | 100–250 / 50–150 | 2–4 | 5 | 9 | 7 |
| 2 | Account contract and phase 0 → explicit scoped binding, provider-only behavior | 200–450 / 250–500 | 2–4 | 6 | 9 | 7 |
| 3 | Phases 1–2 → durable charge operation and unknown-outcome recovery | 450–850 / 600–1,000 | 4–7 | 8 | 9 | 5 |
| 4 | Phase 2, designed with phase 3 → verified durable inbox | 350–650 / 450–800 | 3–5 | 7 | 9 | 7 |
| 5 | Phases 3–4 → unique payment and resumable invoice reconciliation | 250–500 / 500–850 | 3–5 | 8 | 9 | 7 |
| 6 | Phases 3–5 + Commerce purchase contract → qualified collection route | 200–450 / 350–650 | 2–4 | 7 | 9 | 5 |
| 7 | Phase 1 + producer usage contract → qualified event replay behavior | 150–400 / 400–750 | 3–5 | 7 | 8 | 6 |
| 8 | Usage: phases 1, 2, 7 + host; collection additionally: phases 3–6 → actual stack acceptance and restart recovery | 100–250 / 700–1,200 | 4–7 | 8 | 9 | 6 |
| 9 | Phase 8 → scoped operational rollout and rollback evidence | 100–250 / 100–250 | 2–4 | 7 | 9 | 6 |

These ranges are not additive headcount promises: phases 3–5 share persistence
and review work, phases 6 and 7 can progress independently after their gates,
and the smallest approved slice may need less code. Re-estimate after phases
1–2 and the Paddle capability experiment. Prefer an upstream-supported fix if
its exact source and tests satisfy the same contract.

### Phase 0 — Bootstrap and repository applicability

**Entry:** the observed fork and immutable source exist. **Owner:** this fork
for local controls; central governance for inventory/admission mechanisms.

1. Preserve `source_provenance.kind = fork` and the upstream parent. Record the
   local Docs role as consumer; do not equate role selection with admission.
2. Pin the baseline commit/tree and inspected source blobs. Keep provider
   `patches` empty until an actual reviewed provider implementation exists.
3. Add the source check and its negative disposable-Git cases. Review every
   allowed control path; fail on an undeclared tracked or untracked source delta.
4. Guard every job in the twelve inherited SDK, publication, deployment, revert
   and repository-maintenance workflows with the official upstream repository
   identity. Keep read-only test, scan, migration and Helm validation workflows.
   This prevents automatic fork publication and destructive maintenance while
   the fork-specific artifact route is being designed.
5. Record the real central limitation: the individual registration supplement
   currently admits original repositories only. Use a reviewed fork-capable
   Docs registration route; do not falsify fork status or create a second registry.
6. Apply the actual bootstrap exception: the central policy and
   `repository-bootstrap-observation.ts` exclude external forks before checking
   stack support. Record `not_applicable_external_fork`; do not invent a required
   Go bootstrap adapter or dummy Node application. Keep central Docs admission
   pending independently. Native formatting, tests, lint, dependency and build
   evidence still apply to the actual capabilities and changed source.

**Exit:** exact source check and tests pass; only the documented workflow
conditions differ in inherited effectful workflows; central states remain
truthful. Phase 0 completion allows scoped engineering. It does not authorize
production traffic or claim that the broader admission gates passed.

### Phase 1 — Build closure and patch evidence

**Entry:** phase 0 source controls. **Owner:** this fork. Start before provider
patches so subsequent evidence refers to an identifiable executable.

1. Select the actual build target/architecture and permitted source variant.
   Inspect upstream license files, enterprise source inclusion and build
   constraints. Do not relabel an Enterprise-containing artifact as Community.
2. Lock Go, all builder/runtime/Typst image digests, Alpine package inputs,
   dbmate and its dependency graph, module sums and downloaded build tools.
   Record how every network input is resolved. If immutable package inputs
   cannot yet be supplied, retain a narrower recorded-build claim rather than
   declaring reproducibility.
3. Add a bounded compatibility build target that compiles the selected source
   without editing upstream version variables silently. Embed upstream and
   fork revisions plus patch-set identity; keep the dependency inventory and
   actual build commands with the artifact.
4. Extend the source contract only when a real provider patch lands. Derive
   changed paths, ordering, patch digest and resulting tree from Git history and
   the pinned-source diff. Add purpose, upstream requirement, migration IDs and
   executed evidence as annotations; do not maintain a second hand-copied patch
   series. Explain how the change can be upstreamed or retired. A wildcard over
   upstream code is not an acceptable source-check extension.
5. Build in two clean environments with the same declared inputs. Compare
   executable and OCI content digests, excluding only separately attached
   provenance where appropriate. Explain any non-deterministic material; do
   not erase differences from the evidence.
6. Produce an SBOM, license inventory and provenance linking actual source,
   workflow, tools, dependency inputs and output digest. Verify the provenance
   against the candidate digest and authorized builder identity, not a tag.
7. Design the fork's scoped artifact workflow separately. It must name the fork
   registry, omit upstream deploy targets, use minimal permissions and keep
   production credentials out of PR execution.

**Files:** controlled build definition and evidence under `compat/`, upstream
Docker/build files only where needed, native CI adapter in its owning path.
**Exit:** a real digest and full input record exist, native tests and lint pass,
the source checker accepts exactly the declared patch set, and a reviewer can
reconstruct the artifact. None of these substitute for payment qualification.

### Phase 2 — Account binding and provider-only operation

**Entry:** the Commerce account/usage contracts and one disposable integration
scope. **Owner:** Commerce owns the authoritative mapping; this fork enforces
the provider-side binding.

1. Take the explicit `(MerchantRef, ApplicationRef, BillingAccountRef)` binding
   from the host. Merchant and billing account remain distinct identities;
   Merchant alone never selects a payer. Application identifies the consuming
   product. The host's native `(RequestID, APIKeyID)` usage identity is scoped by
   the recorded Merchant/account pair. Client payloads cannot choose an account
   or overwrite a connection.
2. Define the immutable binding tuple: Commerce account, provider deployment,
   tenant, environment, connection, provider customer and applicable billing
   entity. Persist or project only the references needed here. Resolve it before
   constructing a provider client. Reuse existing domain/repository conventions.
3. For customer provisioning, use an explicit immutable external identity and
   idempotent create/bind path. Email is contact data. Conflicting mappings are
   held; two concurrent creates must converge or expose a conflict, not silently
   attach one payer to another customer's row.
4. Call the existing billing-entity scope helpers before customer, invoice,
   payment or connection lookup. Test both the legacy mode and entities-enabled
   mode so a default entity cannot mask missing scope.
5. Define a narrow provider-only integration configuration. Usage projection,
   collection and reconciliation are capabilities, each enabled only after its
   own gate. Provider balance, entitlement or catalog values cannot override
   Commerce authorization. Disabling collection must prevent a new charge while
   leaving receipt/reconciliation work available.
6. Pin the connection and customer on every durable operation/receipt. A later
   account rebind applies to new operations; old receipts retain their original
   scope and cannot be replayed through the new connection.

**Files:** existing Paddle client/service boundaries, connection/customer
repositories where needed, config and scope tests. **Exit:** cross-account,
tenant, environment, connection and billing-entity negatives refuse work before
provider calls; changing an email or active connection cannot reroute a pending
operation. No shared database unit of work is introduced across Commerce.

### Phase 3 — Durable charge correlation and uncertainty fence

**Entry:** phases 1–2 for local state-machine/database work; a Paddle sandbox
capability experiment additionally gates actual provider qualification. **Owner:** this
fork's provider service and repositories; Commerce supplies the stable business
operation reference.

1. Establish what the pinned Paddle SDK/API actually returns and supports:
   authoritative transaction identity, request idempotency semantics, custom
   operation metadata and a reliable lookup route. Capture a real sandbox
   request/response and provider documentation reference with secrets removed.
   Do not infer capabilities from an enum or a similar provider.
2. Add the smallest domain/repository model for a durable collection operation.
   Proposed persisted fields are scoped operation ID, Commerce source reference,
   immutable payload fingerprint, invoice/customer/connection references, exact
   amount/currency, state, attempt version, dispatch time, provider correlation
   reference, next reconciliation time and bounded error classification. The
   database enforces one operation per scoped business identity.
   An unresolved charge additionally fences the affected connection/subscription
   scope: a second operation ID cannot bypass an earlier ambiguous side effect
   on the same provider subscription. Acquire the fence transactionally and
   retain it across uncertainty; never hold a SQL transaction across HTTP.
3. In a local transaction, create or validate the operation and claim the right
   to dispatch using a versioned state transition. Persist the dispatch marker
   before calling the provider. Do not hold the database transaction open across
   the network call.
4. Dispatch once with the strongest supported idempotency/correlation contract.
   A known response binds the exact transaction only after checking connection,
   customer, subscription/invoice linkage, amount and currency. Remove selection
   of the latest subscription transaction as proof of this operation.
5. A timeout, connection reset, worker death or response that cannot prove the
   operation's result leaves an explicit unknown state. A new lease may run
   reconciliation but cannot create another charge. Even a crash immediately
   before dispatch is ambiguous once the dispatch marker committed.
6. Reconcile through a signed event, exact provider reference or authoritative
   operation lookup. If the API cannot disambiguate a request, stop automatic
   collection at this gate and retain a scoped operator hold with evidence.
   Do not fabricate a universal exactly-once guarantee or retry a new charge
   merely because a lookup temporarily returns no rows.
7. Persist the provider binding and local mapping idempotently. Resume failed
   metadata/mapping writes from the operation record. Make Temporal activity
   retries invoke this state machine instead of replaying the side effect.
8. Define terminal evidence precisely. Declined/voided/failed outcomes become
   terminal only when authoritative. Paid observations never regress because
   an older event arrives. Refund/dispute handling is a separately scoped
   transition, not a reason to overwrite the original payment identity.

| State | Allowed next work | Retry cannot do |
| --- | --- | --- |
| Prepared | Claim dispatch once or cancel before dispatch | Change immutable payload |
| Dispatching | Observe response; after interruption, reconcile as unknown | Assume no provider effect because worker died |
| Unknown | Exact lookup, verified webhook or scoped evidence review | Issue a fresh charge using a new request identity |
| Bound | Resume local payment/invoice records for the exact transaction | Bind the newest unrelated transaction |
| Succeeded / terminal failure | Return or project the durable result | Regress outcome on an older observation |

**Files:** `ent/schema`, generated migration/model output through the prescribed
generators, domain/repository operation interface, Paddle sync and Temporal
activity integration. **Exit:** concurrent attempts, lost acknowledgments and
restart cases produce at most one observed sandbox charge, and unknown cases
remain held with a resumable record. Real provider behavior determines the
claim; application locks alone do not prove it.

### Phase 4 — Verified durable webhook inbox

**Entry:** phase 2 scope and phase 3 correlation design. **Owner:** this fork.
Implement with phase 3 so events can resolve unknown operations immediately.

1. Resolve the configured connection and verify the provider signature over the
   actual raw body using the applicable provider contract. Enforce payload and
   request limits before retaining data. A claimed customer in unverified JSON
   cannot select credentials or tenant scope.
2. Persist a minimal inbox record with provider event ID, connection scope,
   event type/time, canonical body fingerprint, bounded necessary payload,
   receipt time and processing state. Use database uniqueness for the true
   provider event namespace. Keep sensitive payload access/retention explicit.
3. Accept a same-identity/same-content duplicate idempotently. A conflicting
   payload for the same identity is held and observable. Retain enough identity
   and receipt evidence after payload expiry to prevent accidental replay into
   a new operation within the supported replay horizon.
4. Commit the inbox before returning the provider-compatible acknowledgment.
   Database failure must not claim durable acceptance. An unknown event type
   receives an explicit recorded disposition; it is not silently treated as
   successfully reconciled business work.
5. Use a bounded worker lease and versioned completion/retry transitions.
   Processing, retry and hold reasons are durable. Backoff, maximum concurrent
   work and retention are explicit; a worker restart can reclaim unfinished
   local work without losing the event.
6. Link the inbox record to the charge/payment reconciliation state. Complete
   the local business transition and processed marker atomically when they use
   the same database; otherwise persist an explicit resumable stage. Do not
   hide an external network call inside that transaction.
7. Cover out-of-order delivery and duplicate events before and after worker
   death. Keep processing available while new collection is disabled.

**Files:** webhook/API adapter, inbox domain/repository/schema, bounded worker
integration and tests. **Exit:** valid acknowledgment means a durable receipt;
crash/replay cannot lose required work; invalid signatures cause no inbox or
business mutation; payload conflict and tenant/connection mismatch are visible
holds. An in-memory queue does not satisfy this exit.

### Phase 5 — Payment uniqueness and partial reconciliation

**Entry:** phases 3–4. **Owner:** this fork. Preserve monetary evidence while
repairing the existing read-then-create and premature-return paths.

1. Define the exact gateway identity namespace. If gateway payment IDs are only
   unique within a connection, include that stable connection in the constraint.
   Require nonempty identifiers for external paid records; preserve the
   legitimate namespace for internally created unpaid records.
2. Add a read-only migration preflight that counts collisions, null scope and
   mismatched payment facts. Stop migration on ambiguous financial duplicates;
   do not delete or merge rows automatically. Produce a scoped reconciliation
   procedure and a reversible rollout envelope for the constraint.
3. Generate Ent schema/migration changes with the project's tooling. Ensure the
   migration and generated query semantics agree with the partial unique
   predicate, including concurrent insert conflicts. Test against real Postgres.
4. Replace check-then-create with repository-level insert/resolve behavior under
   the database constraint. Resolve a conflict only if immutable amount,
   currency, customer, invoice and scope facts agree; otherwise record a hold.
5. Validate provider monetary fields before mutation. Reject missing, malformed,
   overflowing, unsupported-precision or unexpected negative amounts. Use
   explicit currency precision rules. Never route parse failure through a zero
   amount that another service interprets as the remaining invoice balance.
6. Persist stages for payment observation, invoice application and required
   downstream projection. An existing gateway payment resumes its unfinished
   stages. A failed status write must preserve evidence instead of deleting a
   potentially settled payment record.
7. Make invoice application idempotent with a unique application reference or
   equivalent proven database contract. Serializing payment insertion alone is
   insufficient if two workers can independently apply the same paid amount.
8. Commit related local updates together where supported. If a downstream
   event must leave this database, write its local outbox record in that same
   transaction and project it with a stable key. Commerce independently dedups
   that receipt; no provider transaction grants spendable credit directly.

**Files:** payment schema/repository, external payment service, invoice
application boundary, generated migrations and real-database tests. **Exit:**
one gateway identity yields one consistent payment and one invoice application;
replay repairs every partial stage; incompatible duplicates hold; rollback does
not erase observation, inbox or operation history.

### Phase 6 — Commerce-owned credit purchase and collection

**Entry:** phases 3–5 plus Commerce purchase-intent and receipt contracts.
**Owner:** Commerce owns the purchase/credit mapping; this fork owns only the
provider collection capability and its evidence.

1. Bind a server-created Commerce purchase intent to account, amount, currency,
   product/credit definition version, provider connection and expiry. Freeze
   these facts before creating a provider transaction or checkout URL.
   Record whether tax is included or excluded, the quote identity/expiry and
   the authorized total ceiling. Compare the actual provider total and currency
   with those facts before collection. A changed/expired quote or excess total
   requires a fresh authorized intent, not silent adjustment of the purchase.
2. Select the smallest actually supported Paddle flow from phase 3's sandbox
   experiment. Qualify direct transaction, hosted checkout or subscription
   charge as appropriate; do not pretend the current missing payment-link
   method is implemented. If one flow is unsupported, keep that capability off
   while separately qualified flows remain usable.
3. Advertise a capability in the provider resolver only after its handler and
   full persistence/failure tests exist. Test the negative path while disabled
   so a fallback provider or generic wallet method cannot silently take over.
4. Store the purchase-operation-provider transaction mapping before exposing
   a usable checkout result. Validate return URLs/configuration and prevent
   a client-supplied amount, currency or account from changing the intent.
5. Use verified, reconciled provider settlement evidence to emit a stable paid
   receipt. A browser return, client success message or unverified webhook does
   not grant credit. Missing/mismatched facts go to a hold.
6. Commerce atomically dedups the receipt and grants its own credit according
   to the frozen purchase contract. Flexprice wallet rows are not a spendable
   ledger. Receipt delivery retries must never grant the same credits twice.
7. Define refund/dispute behavior explicitly with Commerce: stable reversal
   reference, current available balance and already spent credit handling are
   Commerce policy. The provider sends evidence, not a unilateral balance edit.

**Files:** narrow provider capability/resolver and checkout/payment handler,
mapping fields and contract fixtures. **Exit:** sandbox payment results in one
Commerce receipt and one intended credit grant, while duplicate, expired,
wrong-account and wrong-currency cases do not grant credit. The credit-ledger
assertion belongs to a real cross-repository acceptance test.

### Phase 7 — Usage ingestion, replay and downstream effects

**Entry:** phase 1 image and the agreed usage projection contract. **Owner:**
the initial producer is GetTok's legacy execution host, whose native settlement
remains authoritative and whose `gettok_legacy_usage_v1` observation uses the
host's transactional outbox and receipts. Commerce owns canonical events and
receipts for its later managed usage route. This fork owns selected ingestion
and metering behavior for either explicit producer. This phase can run alongside
payment work.

1. Pin the actual single or bulk ingestion endpoint, request schema, tenant/
   environment/customer/connection binding and stable event ID. Include a
   canonical payload fingerprint. Keep financial usage identity stable across
   host restart, outbox retry and provider replay.
2. Qualify the rendered configuration, not repository defaults alone. Record
   the single/bulk Redis dedup settings, retention/TTL and the maximum supported
   replay horizon. A shorter cache window cannot prove lifetime deduplication.
3. Specify behavior for Redis errors. For a correctness-dependent acceptance
   path, an unprotected retry must not create a second economic or alert effect.
   Select durable receipt enforcement or an explicit fail-closed ingestion
   policy where needed; test the chosen implementation under a real outage.
4. In a controlled disposable qualification run, deliver once, drop the
   acknowledgment and restart the host worker. First prove its default
   `dispatch_started`/unknown state remains held without an automatic retry.
   Then deliberately replay the same event identity in the sandbox to qualify
   provider deduplication. Check raw rows, logical rows after the actual ClickHouse
   query semantics, meter totals, aggregates and every configured post-insert
   alert/workflow/charge effect. One `FINAL` result alone is not the oracle.
5. Repeat after dedup cache expiry and after consumer restart. Same key with
   different payload is a durable mismatch. A replay cannot be silently moved
   to a newly active connection or customer.
6. Keep provider ingestion acknowledgment separate from billing settlement.
   The enrolled producer marks delivery/reconciliation through explicit receipt
   states; an ambiguous provider usage response cannot mutate a spendable ledger.
7. Keep correction and backfill separate from ordinary retry. Each has a stable
   source reference, bounded scope and an agreed effect on the already billed
   period. Never generate random new event IDs to make a retry succeed.

**Files:** selected ingestion/metering path only if qualification exposes a gap,
rendered test configuration and acceptance scenarios. **Exit:** the claimed
replay horizon, outage policy and downstream effects are demonstrated on the
actual image/stack. If only a bounded horizon is supported, document and enforce
that bound instead of claiming universal idempotency.

### Phase 8 — Actual stack and host acceptance

**Entry:** candidate image and phases 1, 2 and 7 for usage-only acceptance;
phases 3–6 additionally for the collection capability. **Owner:** this fork for provider
stack evidence; GetTok and Commerce own their respective host and ledger
assertions. The coordinated run names all source revisions.

1. Bring up disposable Postgres, Redis, ClickHouse, Kafka and Temporal components
   actually used by the selected configuration. Apply generated migrations to
   both empty and representative previous-schema databases. Record version and
   rendered config digests; isolate tenants, connections and sandbox credentials.
2. Run repository-native formatting, tests, race checks where applicable and
   logging lint using the selected real Go compiler. Provider database tests
   use real persistence; HTTP fakes cover deterministic edge cases but are not
   presented as a provider sandbox or product end-to-end test.
3. Exercise the matrix below using process termination and dependency failure
   at named persisted boundaries. Reopen databases and restart workers between
   attempts. A test that only returns a simulated error in one process does not
   cover restart recovery.
4. Drive a real GetTok completed financial usage record through the chosen
   production integration seam. Check server-side Merchant/account resolution,
   Application/product and native usage key, then Commerce staging, atomic
   financial completion/outbox or its approved durable recovery sequence,
   delivery receipt, provider ingestion and downstream effects.
5. For the collection capability, drive a sandbox purchase through intent, provider outcome, inbox, payment,
   invoice, Commerce receipt and credit grant. Inspect every durable identity
   and amount. Neither a fake successful HTTP handler nor a green source
   test substitutes for these observations.
6. Capture bounded evidence: commands, image and source digests, migration IDs,
   scenario seed, dependency config fingerprints, before/after counts, exact
   holds, restart points and sanitized provider references. Record failures
   and fixes; rerun affected scenarios on the final exact candidate.
7. Review the complete candidate independently across payment correctness,
   data migration and operations. Self/subagent review findings are valid
   engineering work but are not a fabricated platform approval. Use the actual
   repository's rules for any review/merge gate.

**Exit:** all applicable matrix rows have actual passing evidence; exceptions
name a disabled capability or explicit non-production limitation. Store an
evidence index pointing at immutable CI artifacts and source revisions. Do not
populate the index with placeholders that look like executed proof.
Usage-only acceptance covers binding, usage, host and applicable operational
rows and does not depend on Paddle credentials or payment phases. Payment
completion adds collection, webhook, payment and credit rows. A usage-only
result keeps collection disabled and makes no payment qualification claim.

### Phase 9 — Scoped rollout, operations and rollback

**Entry:** phase 8 evidence and actual deployment-specific configuration.
**Owner:** the deployment owner with the provider and Commerce owners.

1. Start with one disposable or explicitly scoped sandbox account/connection.
   For a production candidate, establish the exact permitted cohort, image
   digest, schema state, connection bindings and enabled capabilities before
   routing traffic. This bootstrap performs no cutover.
2. Observe shadow usage without granting provider authority over admission or
   spendable credit. Compare counts, amounts, currency, period attribution and
   duplicate/mismatch holds before enabling a newly qualified collection path.
3. Define metrics for oldest unprocessed inbox/operation/outbox item, unknown
   charge age, mapping conflicts, replay refusals, reconciliation lag and
   provider latency. Use bounded identifiers in logs and no raw credentials or
   full payment payloads. Alert thresholds reflect the actual operating SLO.
4. Supply runbooks for an unknown charge, webhook backlog, constraint conflict,
   provider outage, expired replay window and orphaned mapping. Run a scoped
   reconciliation drill that resumes old work without issuing a new charge.
5. Roll back by stopping new dispatch and changing only the routing/image paths
   proven compatible with the current schema. Preserve operation, inbox,
   payment, outbox and receipt evidence. Processing already accepted work must
   remain possible; reverting binaries cannot delete unknown financial effects.
6. Gate further rollout on observed results from the named cohort. Record the
   deployed digest and evidence. A different configuration, upstream version
   or provider capability invalidates affected evidence and triggers targeted
   requalification, not an automatic all-clear.

**Exit:** bounded real operation has met its measured criteria; rollback and
reconciliation have been exercised; production status is recorded for that
specific deployment. Repository bootstrap and local plan completion remain
separate from this outcome.

## 5. Required failure and acceptance matrix

`R` means a real database/stack assertion; `S` additionally requires a Paddle
sandbox observation; `H` includes GetTok/Commerce host integration. Each test
records exact durable keys and independent expected results. Expected counts
must not simply be computed by the implementation under test.

| Case | Scenario and failure boundary | Required observable result | Layer |
| --- | --- | --- | --- |
| B1 | Two accounts share an email; payload tries another account/connection | Explicit configured scope used; no cross-account provider call or ledger change | R, H |
| B2 | Billing entities enabled; missing/wrong customer, invoice or connection scope | Refusal before provider lookup; no default-entity fallback | R |
| B3 | Rebind account after operation/event persisted | Old operation keeps its original scope; new work uses only the new valid binding | R, H |
| C1 | Concurrent same-identity charge requests | One durable operation; at most one actual sandbox charge | R, S |
| C2 | Same operation ID, changed amount/currency/customer | Durable payload conflict; zero new charge | R, S |
| C3 | Provider accepts charge, response lost before local binding | Unknown state survives restart; exact event/lookup binds that charge; no second charge | R, S |
| C4 | Crash after dispatch marker, before observable network response | Retry reconciles or holds; no blind fresh dispatch | R, S |
| C5 | Another transaction lands on the same subscription between charge and lookup | Correct operation correlation or hold; newest unrelated transaction never binds | R, S |
| C6 | Metadata or entity mapping write fails after known charge | Retry repairs mapping from durable reference; one external charge | R, S |
| W1 | Invalid signature, malformed body or wrong connection | No accepted inbox/business mutation; explicit provider-compatible failure | R |
| W2 | Valid event; crash immediately before/after inbox commit | Before commit no durable acceptance; after commit worker resumes exactly the recorded event | R |
| W3 | Duplicate event, same payload, concurrent deliveries and worker restart | One logical receipt, one local business application, resumable processing | R |
| W4 | Duplicate event ID with different immutable content | Hold/mismatch observable; no overwritten receipt or extra payment | R |
| W5 | Paid then older pending/failed observation | Paid outcome preserved; valid later refund/dispute follows its separate contract | R, S |
| P1 | Concurrent identical gateway payment inserts | Database uniqueness resolves to one payment with identical facts | R |
| P2 | Existing payment, invoice stage incomplete after crash | Replay applies the missing invoice stage once and completes receipt | R |
| P3 | Payment update fails; later replay | Evidence remains durable; no delete/recreate cycle or second invoice application | R |
| P4 | Legacy duplicates or null scope during constraint migration | Preflight stops ambiguous migration; no automatic financial row deletion | R |
| P5 | Empty, malformed, overflow, wrong precision, negative or wrong-currency amount | Explicit refusal/hold; zero unintended balance or invoice mutation | R |
| K1 | Browser reports success before verified settlement | No Commerce credit grant | R, H |
| K2 | Valid sandbox purchase; receipt ack lost; repeated verified event | One provider charge, one Commerce receipt application, one credit grant | R, S, H |
| K3 | Expired/wrong-account/wrong-currency purchase receipt | Explicit hold; zero unintended credit | R, H |
| U1 | Usage accepted; HTTP ack lost; host restarts, then a deliberate sandbox replay is authorized for qualification | Default host holds unknown without retry; controlled same-ID replay demonstrates the claimed meter/post-insert effect contract | R, H |
| U2 | Redis unavailable during selected single/bulk ingestion | Chosen fail-closed/durable-dedup contract holds; no hidden duplicate economic effect | R, H |
| U3 | Replay after cache expiry and consumer restart | Durable dedup or explicit enforced horizon; no unsupported universal claim | R, H |
| U4 | Same usage key with changed quantity/account/connection | Durable mismatch before unintended effect | R, H |
| U5 | ClickHouse duplicate rows, aggregates and alerts | Check logical query result, actual meter total and each enabled downstream effect independently | R, H |
| H1 | Crash at host financial completion/staging/outbox/receipt boundaries | Approved local atomicity/recovery contract resumes one financial usage projection | R, H |
| O1 | Disable new collection with unknown operation and inbox backlog | No new charge; accepted work and unknown reconciliation remain recoverable | R, S |
| O2 | Roll back image after candidate has written new durable records | Supported old/new reader behavior or explicit rollout stop; no erased financial evidence | R, H |

## 6. Review passes and concrete corrections

The following design passes were performed while drafting this bootstrap. They
are source/design review findings, not executed runtime tests or independent
GitHub approvals. The next implementation changes require exact-diff review
and their own executed evidence.

| Pass | Question examined | Finding and correction incorporated |
| --- | --- | --- |
| Authority and scope | Can a provider customer, wallet or email become the account authority? | Bound account/connection/customer explicitly; kept credit grant and all spendable funds in Commerce; added B1–B3 and K1–K3. |
| Concurrency and recovery | Does retry after a remote effect or local partial write converge safely? | Replaced newest-transaction inference with operation correlation; made unknown dispatch durable; separated payment existence from invoice completion; added C1–C6 and P1–P3. |
| Delivery and dedup | Does HTTP acceptance prove durable processing and exactly one downstream effect? | Required inbox commit before webhook acknowledgment and separately qualified usage replay, Redis outage, cache expiry and post-insert effects; added W2–W4 and U1–U5. |
| Packaging and governance | Does a fork and a green source check imply admission, build or deployment qualification? | Kept actual fork identity, corrected the inapplicable new-repository bootstrap gate, retained separate pending Docs admission, required build/license proof, and guarded inherited effectful workflows. |
| Rollback and operability | Can reverting an image forget an already accepted financial effect? | Preserved durable unknown/inbox/payment/receipt state, required mixed-version/schema proof and kept reconciliation active after disabling new dispatch. |

For each phase's PR, review the exact head in this order: contract and invariants,
failure/restart cases, data migration and backward compatibility, source and
artifact evidence, then operator-facing behavior. Record findings with severity,
changed paths and the rerun that resolves them. Use a separate reviewer or
subagent where available; never invent a second human identity or an approval.
Stop expanding tests once the actual remaining risk and applicable gates are
covered, and move to the next dependency.

## 7. Evidence and completion rules

Each completed phase records: upstream/fork revision, patch-set digest, image
digest when applicable, migration/configuration identities, exact commands,
executed matrix cases, their result artifacts, review findings and unresolved
limitations. The record distinguishes `planned`, `implemented`, `executed`,
`qualified` and `deployed`. A planned command or a script that validates document
shape cannot be recorded as a passing integration test.

Bootstrap verification commands are in [README.md](README.md). Native commands
follow the actual root [AGENTS.md](../AGENTS.md) and Makefile; use the selected
real Go toolchain and the repository's generation/lint paths. A local tool
missing Docker or sandbox credentials limits runtime evidence, not the ability
to complete source review, concrete plans, fixtures and bounded implementation.
Keep such unexecuted gates explicit, without asking the owner to re-decide the
architecture already delegated here.

Provider capability completion requires the relevant persistence, sandbox and
host evidence together. Production completion additionally requires phase 9.
The local consumer record, source guard and this detailed plan are the
deliverables of the current bootstrap, with provider capabilities still closed
until their own implementation and qualification pass.
