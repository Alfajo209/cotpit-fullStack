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

// AI-assisted (Claude)
test("T6: todayISO gives the date in India after midnight", () => {
  // 8 PM UTC on the 12th is 1:30 AM on the 13th in India
  assert.strictEqual(q.todayISO(new Date("2026-12-12T20:00:00Z")), "2026-12-13");
  assert.strictEqual(q.todayISO(new Date("2026-12-12T10:00:00Z")), "2026-12-12");
});

// AI-assisted (Claude)
test("quoteSummary says 1 hour for a single slot", () => {
  const quote = { subtotal: 375, gst: 68, total: 443, lines: [{}] };
  assert.strictEqual(q.quoteSummary(quote), "1 hour: ₹375 + GST ₹68 = ₹443");
});

test("formatRupees uses Indian grouping", () => {
  assert.strictEqual(q.formatRupees(125000), "₹1,25,000");
});
