"use strict";
// Synthetic source excerpts and manually structured fields; no text extraction yet.
const pumpCase = {
  "kind": "traceability",
  "part": "pump-module",
  "before": {
    "ref": "R-042 Rev. B",
    "text": "The lot number must appear on the outer carton.",
    "scope": "carton_lot",
    "record": "lot"
  },
  "after": {
    "ref": "R-042 Rev. C",
    "text": "Each pump module must carry its own serial number as a DataMatrix code. The serial number must be linked to the end-of-line test result.",
    "scope": "unit_datamatrix",
    "record": "serial"
  },
  "instruction": {
    "ref": "AA-017 §4",
    "text": "Print one lot label per outer carton. Store end-of-line test results under the lot number.",
    "scope": "carton_lot",
    "record": "lot"
  }
};
if(typeof module!=="undefined") module.exports=pumpCase;
