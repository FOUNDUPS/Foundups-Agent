# Offline native request-profile qualification

This slice exercises the pinned public Hermes AIAgent and SDK client factory
with canned `httpx.MockTransport` responses. Each profile ran in a fresh existing
container with **network none**, a read-only root/source/runtime, UID1000,
dropped capabilities and no host key, home, repository, production profile or
Docker-socket mount. It performs no provider inference and uses no native budget.

The actual 8,691-byte staged public prompt was passed unchanged to both public
attempts. The original v1 probe rejected Sonnet's structured content before a
response. A fresh v2 probe with explicit structured-text support completed both
public native conversations: one intercepted request and canned response each.
Both reported synthetic100/10/110 counters and worker exit0. Response
usage is explicitly synthetic, never a provider bill or model-quality result.
Twenty native source hashes match the frozen Hermes0.22.5 qualifier.

`offline_profile_qualification` is a data-only profile/transcript validator and
receipt writer. It has no transport, ask, execution or admission interface.
It checks exact route/provider/price caps, model, context/output limits, denied
tools, nonstreaming, retries, actual wire bytes, strict decoded body, synthetic
usage/counters and pinned provenance. Every receipt retains NOT_ADMITTED and
zero actual spend, even when an offline request-shape check passes.

The standalone `offline_hermes_fixture.py` is an explicitly container-only mock
entry point. The host retained actual Docker inspection before starting it;
the fixture's own network-mode label is not independent isolation evidence.
The source image and existing runtime are reused with no package/model download.

## Structured-text repair

`default_profile(model, content_variant='structured_text')` selects version2.
Only text strings or bounded text blocks are admitted. Blocks accept exactly
type/text and optional ephemeral cache_control; image, tool, nested/unknown and
oversized content remains rejected. The original version1 string-only contract
is preserved. Actual UTF8 and canonical serialized byte limits, route, retry,
tool and accounting checks still apply.

The fresh `layer-command-structured-profile-20261103` run independently verified
both successful conversations, exact source and isolation bindings, 4,820
unchanged historical files and two isolated WRE databases with one research
event each and no skill outcomes/variations. Qwen passes the offline profile.
Sonnet passes the body/conversation checks but remains
NOT_QUALIFIED_NONREASONING under the deliberately synthetic reasoning evidence.
This optional candidate does not block the previously qualified Qwen route.

Sonnet's emitted cache_control can incur cache-write pricing. The earlier
catalog's ordinary input-rate illustration is not a sufficient live spending
reservation for those blocks. A future live profile must bound the admitted
cache/reasoning prices and reconcile actual provider accounting.

## Preserved v1 findings and truth limits

Native SDK framing contains UTF8 U+2014 em dashes even though the task prompt is
ASCII. Initial qualifier receipts refused both packets because an added raw-ASCII
assertion rejected that framing. Those receipts and snapshots are preserved.
The frozen native owner's existing rule bounds canonical ASCII serialization;
it does not require the raw SDK wire to be ASCII. A separate consumer repair
keeps both actual UTF8 and conservative canonical-ASCII byte limits, plus strict
JSON/body agreement, and revalidates the same immutable packets without rerunning
either conversation.

The v1 Qwen mock counters report one call and synthetic100/10/110 tokens. Sonnet
emits structured text/cache-control blocks instead of the strict profile's
plain text strings. It remains NOT_QUALIFIED with text_messages_only; its
rejected-request status is zero, worker exit is2 and token counters are null.
Launcher cleanup success is not conversation success. No missing counter is
filled or treated as zero. Version2 addresses structured-message support;
reasoning and real-provider accounting remain open. The v1 receipts are retained.

Reasoning support/mandatory flags are deliberately seeded **synthetic fixture
inputs**, exercised by the public native code. They do not prove live Sonnet
endpoint behavior. Absence of a reasoning field does not establish disabled
reasoning; reasoning and real-provider accounting remain separate qualification
requirements. No live compatibility, billing, performance or policy improvement
is claimed by either canned conversation.

Both containers were removed after execution. Historical artifacts, original
native allocation, incumbent and retired seeds remain unchanged. Existing
production/runtime owners and UI sources are preserved. The actual receipt
records initial and repaired-consumer outcomes separately, source/inspection
bindings, tests, independent audit and isolated WRE observations.
