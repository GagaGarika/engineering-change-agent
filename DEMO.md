# Local demo

Double-click `demo.html` in Explorer. No installation, API key or internet connection required.

1. Choose **Tighter tolerance**. The revision changes B → C and the tolerance tightens from ±0.20 mm to ±0.10 mm. Plan IP-001 still references B.
2. Select **Create Quality review (local)**, type an example response and select **Record response**. This records a simulated handoff, never a release.
3. Switch to the matching plan and missing plan cases. The former creates no task; the latter blocks and requests the missing document.

Run tests from this directory: `node --test change-core.test.js`.

This is a deterministic exercise with synthetic documents, not a production tool or a language-model integration. The app does not open or modify actual documents, contact anyone, or persist the review log after reload. Field paths show why each result was produced.

## Production example

Select **04 · Pump module / unit traceability**. Inspect the old requirement, new requirement and work instruction, then check the two tasks and the unresolved scanner question. The synthetic source excerpts and hand-structured comparison fields live in `examples/pump-module.js`. This is a rules demonstration, not yet free-text or image extraction.

## Checklist view

The pump module opens by default. Work through Engineering Changes in the checklist: **Open**, **Under review**, or **Complete**. Expand **View evidence** to see source excerpts. Checklist status stays in the current browser when local storage is available; otherwise it resets on reload. Source documents and simulated handoff are below the checklist. A checked item is not a release.
