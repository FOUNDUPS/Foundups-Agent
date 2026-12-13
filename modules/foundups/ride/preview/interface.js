"use strict";
const { examples, operators, createPreview } = PickupPreview;
const param = new URLSearchParams(location.search).get("source");
const source = Object.hasOwn(examples, param) ? param : "ride";
const example = examples[source];
const preview = createPreview(source);
const area = document.getElementById("content");
const error = document.getElementById("error");

for (const link of document.querySelectorAll("nav a")) {
  if (new URL(link.href).searchParams.get("source") === source) link.setAttribute("aria-current", "page");
}
document.getElementById("photo").hidden = !example.photo;
document.getElementById("title").textContent = example.title;
document.getElementById("detail").textContent = example.district + " · " + example.sourceId;
function node(tag, text, parent = area) {
  const e = document.createElement(tag);
  if (text) e.textContent = text;
  parent.append(e);
  return e;
}
function action(label, fn, secondary = false) {
  const b = node("button", label);
  if (secondary) b.className = "secondary";
  b.onclick = () => {
    try { fn(); error.textContent = ""; render(); }
    catch (e) { error.textContent = e.message; }
  };
}
function selectInput(label, options) {
  const wrap = node("label", label + " ");
  const select = node("select", "", wrap);
  for (const [value, text] of options) node("option", text, select).value = value;
  return select;
}
const labels = {passenger: "Volunteer passenger ride", move: "Move the chair for its owner",
  transfer: "Let the operator keep the chair", delivery: "Deliver the prepared order"};
function quoteLines(quote, intent) {
  const line = (label, term) => label + " ¥" + term.yen.toLocaleString("en-US") + " (" + term.from + " → " + term.to + ")";
  if (intent === "passenger") return "Volunteer pickup · ¥0";
  const lines = [line("Service fee", quote.serviceFee)];
  if (intent === "transfer") lines.push(line("Item price", quote.itemPrice));
  return lines.join(" · ");
}
function amountField(label, value) {
  const field = node("input", "", node("label", label + " "));
  Object.assign(field, {type:"number", min:"0", max:"100000", step:"1", value});
  return field;
}
function render() {
  const s = preview.snapshot();
  area.replaceChildren();
  if (s.stage === "draft") {
    let intent;
    if (source === "gotjunk") intent = selectInput("Request", [["move", labels.move], ["transfer", labels.transfer]]);
    if (source === "shop") node("p", "The merchant has prepared this fictional order. Keep self-pickup or ask a local operator to deliver it.");
    if (source === "ride") node("p", "Request a volunteer ride to the community centre. Drivers can offer a free pickup. Tips do not affect matching.");
    const consent = node("label", "");
    const check = node("input", "", consent); check.type = "checkbox";
    consent.append(" I approve sharing this sample request and its approximate area.");
    action(source === "shop" ? "Request delivery" : "Open request",
      () => preview.open(example.owner, intent?.value || (source === "shop" ? "delivery" : "passenger"), check.checked));
    if (source === "shop") action("Keep self-pickup", () => preview.selfPickup(example.owner), true);
    return;
  }
  if (s.stage === "self-pickup") {
    node("h3", "Self-pickup selected");
    node("p", "The sample order stays with Shop for collection.");
    node("a", "Change pickup choice").href = "?source=shop";
    return;
  }
  node("h3", labels[s.intent]);
  const direction = s.intent === "transfer" ? "The operator keeps the chair after handoff. Set the hauling fee and purchase price independently. Leave both at zero for a gift." :
    s.intent === "passenger" ? "Operators volunteer for ¥0." : "The requester pays the selected operator’s quoted fee in this example.";
  node("p", direction);
  if (s.stage === "open") {
    const available = operators.filter(id => !s.offers.some(o => o.operator === id));
    if (available.length) {
      const operator = selectInput("Operator", available.map(id => [id,id]));
      const fee = s.intent === "passenger" ? null : amountField("Service fee · requester pays operator (yen)", "500");
      const price = s.intent === "transfer" ? amountField("Item price · operator pays owner (yen)", "0") : null;
      action(s.intent === "passenger" ? "Volunteer" : "Submit proposal", () => preview.offer(operator.value,
        {serviceFeeYen: fee ? fee.valueAsNumber : 0, itemPriceYen: price ? price.valueAsNumber : 0}));
    }
    for (const o of s.offers) {
      node("p", quoteLines(o, s.intent));
      action("Choose " + o.operator, () => preview.select(example.owner, o.operator));
    }
    action("Cancel request", () => preview.cancel(example.owner), true);
  } else if (s.stage === "accepted") {
    node("p", s.selected + " accepted by the requester.");
    node("p", quoteLines(s.offers.find(o => o.operator === s.selected), s.intent));
    action("Confirm pickup as " + s.selected, () => preview.pickup(s.selected));
    action("Cancel request", () => preview.cancel(example.owner), true);
  } else if (s.stage === "collected") {
    node("p", "Pickup confirmed by " + s.selected + ".");
    action("Confirm completion as requester", () => preview.complete(example.owner));
  } else if (s.stage === "complete") {
    node("h3", "Pickup complete"); node("p", "Receipt " + s.receipt.id + ". Charged ¥0.");
    node("p", quoteLines(s.receipt.quote, s.intent));
  } else node("p", "Request cancelled.");
  if (s.itemOwner) node("p", "Recorded owner of sample chair · " + s.itemOwner);
  if (["complete","cancelled"].includes(s.stage)) node("a", "Start this example again").href = "?source=" + source;
}
render();
