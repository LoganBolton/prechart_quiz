// Pure range logic: notation parsing, per-hand action lookup, and the
// "marginal hand" filter. No DOM access, so it also runs under node.
(function (root) {
  'use strict';

  var RANKS = 'AKQJT98765432';
  var idx = function (c) { return RANKS.indexOf(c); };

  // hi and lo are rank indexes with hi <= lo (0 = Ace). type: 'p' | 's' | 'o'.
  function key(hi, lo, type) {
    return hi === lo ? RANKS[hi] + RANKS[lo] : RANKS[hi] + RANKS[lo] + type;
  }

  function allHands() {
    var out = [];
    for (var hi = 0; hi < 13; hi++) {
      out.push({ key: key(hi, hi), hi: hi, lo: hi, type: 'p', combos: 6 });
      for (var lo = hi + 1; lo < 13; lo++) {
        out.push({ key: key(hi, lo, 's'), hi: hi, lo: lo, type: 's', combos: 4 });
        out.push({ key: key(hi, lo, 'o'), hi: hi, lo: lo, type: 'o', combos: 12 });
      }
    }
    return out;
  }
  var HANDS = allHands();
  var BY_KEY = {};
  HANDS.forEach(function (h) { BY_KEY[h.key] = h; });

  // Parses standard notation: "22+, 77-55, ATs+, A5s-A2s, KQo".
  // "XYs+" means the same high card with every kicker from Y up.
  function parse(str) {
    var set = new Set();
    if (!str) return set;
    str.split(',').forEach(function (raw) {
      var t = raw.trim();
      if (!t) return;
      var r = '([AKQJT2-9])';
      var m, a, b, k;
      if ((m = t.match(new RegExp('^' + r + '\\1(\\+)?$')))) {
        a = idx(m[1]);
        for (k = m[2] ? 0 : a; k <= a; k++) set.add(key(k, k));
      } else if ((m = t.match(new RegExp('^' + r + '\\1-' + r + '\\2$')))) {
        a = Math.min(idx(m[1]), idx(m[2])); b = Math.max(idx(m[1]), idx(m[2]));
        for (k = a; k <= b; k++) set.add(key(k, k));
      } else if ((m = t.match(new RegExp('^' + r + r + '([so])(\\+)?$')))) {
        a = Math.min(idx(m[1]), idx(m[2])); b = Math.max(idx(m[1]), idx(m[2]));
        if (a === b) throw new Error('Bad range token: ' + t);
        for (k = m[4] ? a + 1 : b; k <= b; k++) set.add(key(a, k, m[3]));
      } else if ((m = t.match(new RegExp('^' + r + r + '([so])-' + r + r + '([so])$')))) {
        if (m[1] !== m[4] || m[3] !== m[6]) throw new Error('Bad range token: ' + t);
        a = idx(m[1]);
        var k1 = Math.min(idx(m[2]), idx(m[5])), k2 = Math.max(idx(m[2]), idx(m[5]));
        if (k1 <= a) throw new Error('Bad range token: ' + t);
        for (k = k1; k <= k2; k++) set.add(key(a, k, m[3]));
      } else {
        throw new Error('Bad range token: ' + t);
      }
    });
    return set;
  }

  var NAME = { r: 'raise', c: 'call', f: 'fold' };

  // Compiles a spot's range strings.
  //   ranges.raise / ranges.call   hands played that way every time
  //   ranges.mix                   { rf: '...', rc: '...', cf: '...' } 50/50 hands
  //   ranges.out                   hands that never reach this spot (facing a
  //                                3-bet with a hand hero does not open)
  // accept(hand) lists every action that counts as correct: one for a pure
  // hand, both for a 50/50 hand. category(hand) is 'raise' | 'call' | 'fold'
  // for a pure hand, the mix code ('rf', 'rc', 'cf'), or 'out'.
  function compile(spot) {
    var raise = parse(spot.ranges.raise), call = parse(spot.ranges.call), out = parse(spot.ranges.out), mix = {};
    Object.keys(spot.ranges.mix || {}).forEach(function (code) {
      if (!/^(rf|rc|cf)$/.test(code)) throw new Error('Bad mix code: ' + code);
      parse(spot.ranges.mix[code]).forEach(function (k) {
        if (mix[k]) throw new Error('Hand in two mixes: ' + k + ' (' + spot.id + ')');
        mix[k] = code;
      });
    });
    HANDS.forEach(function (h) {
      var n = (raise.has(h.key) ? 1 : 0) + (call.has(h.key) ? 1 : 0) + (mix[h.key] ? 1 : 0) + (out.has(h.key) ? 1 : 0);
      if (n > 1) throw new Error('Hand listed twice: ' + h.key + ' (' + spot.id + ')');
    });
    function category(k) { return out.has(k) ? 'out' : mix[k] || (raise.has(k) ? 'raise' : call.has(k) ? 'call' : 'fold'); }
    var anyCall = call.size > 0 || Object.keys(mix).some(function (k) { return mix[k].indexOf('c') >= 0; });
    return {
      raise: raise,
      call: call,
      mix: mix,
      out: out,
      actions: spot.type === 'push' ? ['fold', 'raise'] : spot.type === 'vspush' ? ['fold', 'call'] :
        anyCall || spot.type !== 'rfi' ? ['fold', 'call', 'raise'] : ['fold', 'raise'],
      category: category,
      accept: function (k) {
        var c = category(k);
        return c.length === 2 ? [NAME[c[0]], NAME[c[1]]] : [c];
      }
    };
  }

  // Hands one step away in strength: next kicker up or down with the same
  // high card, or the same gap one rank up or down (98s <-> 87s).
  function rowNeighbors(h) {
    var out = [];
    if (h.type === 'p') {
      if (h.hi > 0) out.push(key(h.hi - 1, h.hi - 1));
      if (h.hi < 12) out.push(key(h.hi + 1, h.hi + 1));
      return out;
    }
    if (h.lo - 1 > h.hi) out.push(key(h.hi, h.lo - 1, h.type));
    if (h.lo + 1 < 13) out.push(key(h.hi, h.lo + 1, h.type));
    return out;
  }
  function neighbors(h) {
    var out = rowNeighbors(h);
    // The same-gap link only means something for connected hands of jack-high
    // or lower; K8s is not "next to" A9s in any useful sense.
    if (h.type !== 'p' && h.lo - h.hi <= 3) {
      if (h.hi - 1 >= 3) out.push(key(h.hi - 1, h.lo - 1, h.type));
      if (h.hi >= 3 && h.lo < 12) out.push(key(h.hi + 1, h.lo + 1, h.type));
    }
    return out;
  }

  // Marginal hands for a compiled spot, with a dealing weight.
  //   3  the chart mixes this hand 50/50
  //   2  a neighbour is played differently (the hand sits on a border)
  //   1  one kicker further out from a border or a mixed hand
  // Everything else (AA, 72o) is never dealt. Neither is an 'out' hand, and
  // sitting next to one does not make a hand marginal.
  function marginal(compiled) {
    var edge = new Set();
    HANDS.forEach(function (h) {
      var mine = compiled.category(h.key);
      if (mine === 'out') return;
      if (mine.length === 2 || neighbors(h).some(function (n) {
        var theirs = compiled.category(n);
        return theirs !== 'out' && theirs !== mine;
      })) edge.add(h.key);
    });
    var out = [];
    HANDS.forEach(function (h) {
      if (compiled.category(h.key) === 'out') return;
      if (edge.has(h.key)) out.push({ hand: h.key, w: compiled.category(h.key).length === 2 ? 3 : 2 });
      else if (rowNeighbors(h).some(function (n) { return edge.has(n); })) out.push({ hand: h.key, w: 1 });
    });
    return out;
  }

  var api = {
    RANKS: RANKS, HANDS: HANDS, BY_KEY: BY_KEY, key: key,
    parse: parse, compile: compile, marginal: marginal
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.Logic = api;
})(typeof window !== 'undefined' ? window : this);
