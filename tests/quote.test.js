process.env.TZ = "Asia/Kolkata";   // the arena is in India - set this before any Date is used
const test = require("node:test");
const assert = require("node:assert");
const q = require("../static/quote.js");

test("slotLabel shows 12 PM for noon", () => {
  assert.strictEqual(q.slotLabel(12), "12 PM");
});


// AI-assisted (Claude)
test("T1: buildQuoteUrl uses the names in the API contract", () => {
  assert.strictEqual(
    q.buildQuoteUrl(1, "2026-12-12", 18, 2),
    "/api/quote?court_id=1&date=2026-12-12&start_hour=18&hours=2"
  );
});

// AI-assisted (Claude)
test("T2: quoteSummary shows the total from the API response", () => {
  const quote = { subtotal: 3200, gst: 576, total: 3776, lines: [{}, {}] };
  assert.strictEqual(q.quoteSummary(quote), "2 hours: ₹3,200 + GST ₹576 = ₹3,776");
});
