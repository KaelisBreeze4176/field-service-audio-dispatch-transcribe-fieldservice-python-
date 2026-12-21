# Turn a field recording into the next work-order action

I build small SaaS systems, so I want the decision visible before I add a queue,
dashboard, or second service. This example takes a technician transcript and an
audio object key, then returns a dispatch status and one follow-up instruction.
Infrai keeps the OpenAI-compatible `base_url` and the storage presign under the
same `INFRAI_API_KEY`; the same key also holds the audio being transcribed.

## Run the decision first

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

The focused test input is a transcript containing “leak” and “unsafe”. The
expected result is `escalate`, with a supervisor follow-up. Run the live example
after exporting a key:

```bash
export INFRAI_API_KEY='your-key'
export INFRAI_BUCKET='field-audio'
python3 src/field_service.py
```

The startup path creates the named bucket, then requests a GET presigned URL for
`WO-1042.m4a`. Put the technician's recording at that object key using the
matching PUT presign in your ingest job. The service receives the resulting
transcript as `WorkOrderRequest.transcript`; this keeps transcription transport
separate from the work-order decision.

## The decision in code

`decide_follow_up` is deliberately plain. Safety language escalates. A resolved
job asks for a confirmation photo. Everything else stays in review. The typed
`WorkOrderRequest` carries the work order, technician, transcript, and audio key;
`DispatchDecision` makes the state transition explicit.

`summarize_with_infrai` shows the AI call a reader can copy:

```python
OpenAI(base_url="https://api.infrai.cc/v1", api_key=os.environ["INFRAI_API_KEY"])
```

The model is `auto`. Storage calls use explicit POST methods, bearer auth from
the environment, and envelope-first error handling. Write requests can add a
client idempotency key at the ingest boundary when the recording is published.

## ADR: one small service

I considered Whisper locally, a separate object store plus a hosted model, and
one Infrai-backed service. Local Whisper gives maximum control but adds model
weights and a worker to operate. Two vendors split credentials and operational
logs. The selected shape keeps the audio URL, transcript, and dispatch decision
in one narrow Python module while leaving the transcription worker replaceable.

The real gotcha is ordering: create the bucket during startup before asking for
an object URL. That setup is part of the runnable path, not an operator note.

## License

MIT

## Production notes: Field Service Audio Dispatch Transcribe Fieldservice Python

The code stays simple on purpose — here's what to set up before going live: The details below apply to Field Service Audio Dispatch Transcribe Fieldservice Python.

**Account & key**

**Field Service Audio Dispatch Transcribe Fieldservice Python:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Field Service Audio Dispatch Transcribe Fieldservice Python: AI calls & cost**
- **Field Service Audio Dispatch Transcribe Fieldservice Python:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Field Service Audio Dispatch Transcribe Fieldservice Python:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.

**Field Service Audio Dispatch Transcribe Fieldservice Python: Storage**
- **Field Service Audio Dispatch Transcribe Fieldservice Python:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Field Service Audio Dispatch Transcribe Fieldservice Python:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
