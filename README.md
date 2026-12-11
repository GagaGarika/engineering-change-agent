# Engineering Change Agent

A local prototype for managing changes to production orders already in progress. This version does not use an AI model.

## Why we built it

A customer sends a new revision after work has already started. This prototype shows which revision still applies, who needs to review the change, and where the evidence is recorded. It follows the request from customer email to documented responses. It never makes a release decision.

## Try it

1. On Windows with Python 3 installed, run **Auftrags-App-starten.cmd**. Or run `python auftragsserver.py --open`.
2. Select **+ Log a change → Fill in example → Save case**. Fictional order 4720 shows the current revision for lot L-019, the customer's request, and the teams that still need to review it.
3. Record a response with evidence under **Purchasing**. Check the history and reload the page to see that the response persists. The separate sample case 4711 also shows a simulated switch from Rev. C to Rev. D.

**What it does:** Manually capture customer requests and review tasks. Save revisions, lots, responses, evidence, and history locally in SQLite, outside the repository.

**What it does not do:** No mailbox, AI, ERP, or machine integrations. No automated release or shared team access. Use only fictional or explicitly approved data. This prototype does not establish production readiness or market demand.

[Running the local app](AUFTRAGS-APP.md) · [Earlier browser demo](DEMO.md)

Tests: `python -B -m unittest -v test_auftragsserver` and `node --test change-core.test.js`. The tests do not use personal order data.
