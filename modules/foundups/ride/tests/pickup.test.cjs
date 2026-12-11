"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { createPreview, examples } = require("../preview/pickup.js");
const owner = "member-A", a = "operator-A", b = "operator-B";

const quote = (serviceFeeYen, itemPriceYen = 0) => ({serviceFeeYen, itemPriceYen});
for (const [source, intent, fee, price] of [
  ["ride","passenger",0,0], ["gotjunk","move",800,0], ["gotjunk","transfer",0,2200],
  ["gotjunk","transfer",500,0], ["gotjunk","transfer",0,0], ["gotjunk","transfer",20,600], ["shop","delivery",350,0]
]) {
  test(source + " " + intent + " ¥" + fee + "/¥" + price + " consent, quote, pickup and replay", () => {
    const p = createPreview(source);
    assert.throws(() => p.offer(a, quote(fee,price)));
    assert.throws(() => p.open(a, intent, true));
    assert.throws(() => p.open(owner, intent, false));
    p.open(owner, intent, true);
    p.offer(a, quote(fee,price));
    assert.equal(p.offer(a, quote(fee,price)).offers.length, 1);
    assert.throws(() => p.offer(a, quote(fee+1,price)));
    p.offer(b, quote(source === "ride" ? 0 : fee+1,price));
    const before = p.snapshot();
    assert.deepEqual(before.offers[0].serviceFee,{yen:fee,from:owner,to:a});
    assert.deepEqual(before.offers[0].itemPrice,{yen:price,from:a,to:owner});
    assert.throws(() => p.select(b,a));
    assert.deepEqual(before, p.snapshot());
    p.select(owner,a);
    assert.throws(() => p.select(owner,b));
    assert.throws(() => p.pickup(b));
    assert.throws(() => p.complete(owner));
    p.pickup(a);
    assert.throws(() => p.cancel(owner));
    assert.throws(() => p.complete(a));
    const done = p.complete(owner);
    assert.equal(done.receipt.sourceId, examples[source].sourceId);
    assert.deepEqual(done.receipt.quote,before.offers[0]);
    assert.equal(done.receipt.chargedYen, 0);
    assert.equal(done.itemOwner, intent === "transfer" ? a : intent === "move" ? owner : null);
    assert.deepEqual(p.complete(owner), done);
    assert.deepEqual(p.pickup(a), done);
    assert.deepEqual(p.select(owner,a), done);
    assert.deepEqual(p.open(owner,intent,true),done);
  });
}
test("Shop self-pickup creates no delivery offer and the source cannot be changed", () => {
  const p=createPreview("shop");
  assert.throws(()=>p.open(owner,"transfer",true));
  const result=p.selfPickup(owner);
  assert.equal(result.stage,"self-pickup");
  assert.deepEqual(result.offers,[]);
  assert.equal(result.receipt,null);
  assert.throws(()=>p.open(owner,"delivery",true));
  assert.throws(()=>p.offer(a,quote(10)));
});
test("Volunteer rides exclude priced offers and cancellations close bidding", () => {
  const p=createPreview("ride");
  p.open(owner,"passenger",true);
  assert.throws(()=>p.offer(a,quote(1)));
  assert.throws(()=>p.selfPickup(owner));
  p.offer(a,quote(0));
  p.select(owner,a);
  p.cancel(owner);
  assert.throws(()=>p.pickup(a));
  assert.throws(()=>p.select(owner,a));
  assert.throws(()=>p.offer(b,quote(0)));
});
test("fixture rejects unknown identities, invalid prices and unsupported sources", () => {
  for (const source of ["constructor","__proto__","external"]) assert.throws(()=>createPreview(source));
  const p=createPreview("gotjunk");
  p.open(owner,"move",true);
  for(const qty of [NaN,Infinity,-1,1.5,100001,"200"]) assert.throws(()=>p.offer(a,quote(qty)));
  assert.throws(()=>p.offer(owner,quote(0)));
  assert.throws(()=>p.offer("unknown",quote(0)));
  assert.throws(()=>p.offer(a,quote(0,200)));
  assert.equal(p.snapshot().photo,"chair-fixture.jpg");
  assert.throws(()=>p.open(owner,"transfer",true));
});

