const test = require("node:test");
const assert = require("node:assert");
const { calc, toNumber } = require("../static/calc.js");

test("числа с запятой и пробелами", () => {
  assert.strictEqual(toNumber("1 000,5"), 1000.5);
  for (const bad of ["", "0", "-5", "abc", "1e3"]) assert.strictEqual(toNumber(bad), null);
});

test("без цен считается только вес", () => {
  const r = calc({ before: "100", after: "75" });
  assert.strictEqual(r.lessPct, 25);
  assert.ok(Math.abs(r.samePricePct - 33.333) < 0.01);
  assert.strictEqual(r.price, null);
});

test("одной цены мало", () => {
  assert.strictEqual(calc({ before: "85", after: "75", priceBefore: "129,99" }).price, null);
});

test("две настоящие цены", () => {
  const r = calc({ before: "85", after: "75", priceBefore: "129,99", priceAfter: "117,99" });
  assert.ok(Math.abs(r.price.perBefore - 152.93) < 0.01);
  assert.ok(Math.abs(r.price.changePct - 2.87) < 0.01);
});

test("без веса ответа нет", () => assert.strictEqual(calc({ before: "100" }), null));
