/* An offline fixture with no transport, account or payment adapter. */
"use strict";

(function (scope) {
  const examples = Object.freeze({
    ride: Object.freeze({ sourceId: "ride-demo-passenger", title: "Community centre", owner: "member-A", district: "Harbour ward" }),
    gotjunk: Object.freeze({ sourceId: "gotjunk-demo-chair", title: "Oak chair", owner: "member-A", district: "Harbour ward", photo: "chair-fixture.jpg" }),
    shop: Object.freeze({ sourceId: "shop-demo-order", title: "Prepared grocery order", owner: "member-A", district: "Harbour ward" })
  });
  const operators = Object.freeze(["operator-A", "operator-B"]);
  const intents = { ride: ["passenger"], gotjunk: ["move", "transfer"], shop: ["delivery"] };
  const insist = (ok, message) => { if (!ok) throw new Error(message); };

  function createPreview(source) {
    insist(Object.hasOwn(examples, source), "Choose a known fixture.");
    const example = examples[source];
    let job = null;
    const offers = new Map();

    function snapshot() {
      return Object.freeze({
        source, sourceId: example.sourceId, district: example.district,
        title: example.title, photo: example.photo || null,
        stage: job?.stage || "draft", intent: job?.intent || null,
        selected: job?.selected || null, itemOwner: source === "gotjunk" ? job?.itemOwner || example.owner : null,
        offers: Object.freeze(Array.from(offers.values())),
        receipt: job?.receipt || null
      });
    }

    function open(actor, intent, consent) {
      insist(actor === example.owner, "Only the fixture requester can publish.");
      insist(consent === true, "Requester consent is required.");
      insist(intents[source].includes(intent), "Intent is unavailable for this source.");
      if (job) {
        insist(job.intent === intent && job.stage !== "cancelled", "Start a fresh fixture to change the request.");
        return snapshot();
      }
      job = { intent, stage: "open", selected: null, receipt: null, itemOwner: example.owner };
      return snapshot();
    }

    function selfPickup(actor) {
      insist(source === "shop" && actor === example.owner, "Only the order owner can select self-pickup.");
      if (job?.stage === "self-pickup") return snapshot();
      insist(!job, "Decide on self-pickup before requesting delivery.");
      job = { intent: null, stage: "self-pickup", selected: null, receipt: null };
      return snapshot();
    }

    function offer(operator, terms) {
      insist(operators.includes(operator), "Select a fixture operator.");
      insist(terms && Object.keys(terms).length === 2 &&
        Object.hasOwn(terms, "serviceFeeYen") && Object.hasOwn(terms, "itemPriceYen"), "Specify the two quote lines.");
      const { serviceFeeYen, itemPriceYen } = terms;
      for (const amount of [serviceFeeYen, itemPriceYen]) {
        insist(Number.isSafeInteger(amount) && amount >= 0 && amount <= 100000, "Enter whole yen from 0 to 100,000 per line.");
      }
      insist(job && (job.intent !== "passenger" || serviceFeeYen === 0), "Volunteer rides have no fare or tip.");
      insist(job.intent === "transfer" || itemPriceYen === 0, "An item price requires an ownership transfer.");
      if (offers.has(operator)) {
        const existing = offers.get(operator);
        insist(existing.serviceFee.yen === serviceFeeYen && existing.itemPrice.yen === itemPriceYen,
          "This operator already submitted different terms.");
        return snapshot();
      }
      insist(job.stage === "open", "Request is closed to offers.");
      const serviceFee = Object.freeze({ yen: serviceFeeYen, from: example.owner, to: operator });
      const itemPrice = Object.freeze({ yen: itemPriceYen, from: operator, to: example.owner });
      offers.set(operator, Object.freeze({ operator, serviceFee, itemPrice }));
      return snapshot();
    }

    function select(actor, operator) {
      insist(actor === example.owner && job && offers.has(operator), "Requester must select a submitted offer.");
      if (job.selected === operator && job.stage !== "cancelled") return snapshot();
      insist(job.stage === "open", "An operator has already been chosen or the request is closed.");
      job.selected = operator;
      job.stage = "accepted";
      return snapshot();
    }

    function pickup(operator) {
      insist(job && job.selected === operator && operators.includes(operator), "Only the selected operator can confirm pickup.");
      if (["collected", "complete"].includes(job.stage)) return snapshot();
      insist(job.stage === "accepted", "Accept a request before pickup.");
      job.stage = "collected";
      return snapshot();
    }

    function complete(actor) {
      insist(job && actor === example.owner, "Requester confirmation is required.");
      if (job.stage === "complete") return snapshot();
      insist(job.stage === "collected", "Confirm pickup before completion.");
      job.stage = "complete";
      if (job.intent === "transfer") job.itemOwner = job.selected;
      job.receipt = Object.freeze({ id: example.sourceId + "-completion", sourceId: example.sourceId, intent: job.intent,
        quote: offers.get(job.selected), chargedYen: 0 });
      return snapshot();
    }

    function cancel(actor) {
      insist(job && actor === example.owner, "Only the requester can cancel.");
      if (job.stage === "cancelled") return snapshot();
      insist(["open", "accepted"].includes(job.stage), "A collected request needs a handoff.");
      job.stage = "cancelled";
      return snapshot();
    }
    return Object.freeze({ snapshot, open, selfPickup, offer, select, pickup, complete, cancel });
  }

  const api = Object.freeze({ examples, operators, createPreview });
  if (typeof module === "object" && module.exports) module.exports = api;
  else scope.PickupPreview = api;
})(globalThis);
