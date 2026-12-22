// Расчёт для калькулятора, те же формулы, что в lib.py
(function (root) {
  function toNumber(text) {
    const s = String(text).replace(/\s/g, "").replace(",", ".");
    return /^\d+(\.\d+)?$/.test(s) && Number(s) > 0 ? Number(s) : null;
  }
  function calc(input) {
    const before = toNumber(input.before), after = toNumber(input.after);
    if (before === null || after === null) return null;
    const out = {
      lessPct: ((before - after) / before) * 100,
      samePricePct: (before / after - 1) * 100,
      before, after, price: null,
    };
    const pb = toNumber(input.priceBefore), pa = toNumber(input.priceAfter);
    if (pb !== null && pa !== null) {
      const a = (pb / before) * 100, b = (pa / after) * 100;
      out.price = { perBefore: a, perAfter: b, changePct: (b / a - 1) * 100 };
    }
    return out;
  }
  const api = { calc, toNumber };
  if (typeof module !== "undefined") module.exports = api;
  else root.Pohudelo = api;
})(this);
