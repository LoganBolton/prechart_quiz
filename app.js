// Quiz UI: deals marginal hands, draws the pixel table, grades the answer.
(function () {
  'use strict';

  var L = window.Logic, SETS = window.RANGE_SETS;
  var $ = function (id) { return document.getElementById(id); };
  var css = getComputedStyle(document.documentElement);
  var C = function (n) { return css.getPropertyValue('--' + n).trim(); };

  // Seat names by table size. A chart set is only dealt at the table size it
  // was solved for (set.seats, 6 unless it says otherwise). The cash charts are
  // 6-max; the tournament push/fold solves are 8 seats.
  var POS = {
    6: ['LJ', 'HJ', 'CO', 'BTN', 'SB', 'BB'],
    8: ['UTG', 'UTG1', 'LJ', 'HJ', 'CO', 'BTN', 'SB', 'BB']
  };
  var TAG = { UTG1: 'UTG+1' };
  // Stage is 118x138 logical pixels. The table is a stadium: a 24-wide
  // straight section with a radius-32 half circle on each end.
  var STAGE_W = 118, STAGE_H = 138, CX = 59, CY = 54, HALF_STRAIGHT = 12, R_TABLE = 32, R_FELT = 27;
  // Seat centres, clockwise from hero at the bottom centre.
  var SEATS = {
    6: [[59, 92], [15, 72], [15, 36], [59, 16], [103, 36], [103, 72]]
  };
  // Tournament table, 8 seats, same order: centre of the player's box, of the
  // chips they have bet, and of the dealer button when they have it.
  var MTT_AT = [
    { box: [59, 94], bet: [59, 75], d: [75, 91] },
    { box: [23, 84], bet: [37, 66], d: [39, 86] },
    { box: [11, 54], bet: [34, 52], d: [14, 41] },
    { box: [24, 22], bet: [38, 39], d: [40, 20] },
    { box: [59, 14], bet: [59, 32], d: [75, 16] },
    { box: [94, 22], bet: [80, 39], d: [78, 20] },
    { box: [107, 54], bet: [84, 52], d: [104, 41] },
    { box: [95, 84], bet: [81, 66], d: [79, 86] }
  ];

  // ---------- sprites ----------
  var SPR = {
    chip: [
      '  ooooo  ',
      ' occwcco ',
      'occrrrcco',
      'ocrcccrco',
      'owrcccrwo',
      'ocrcccrco',
      'occrrrcco',
      ' occwcco ',
      '  ooooo  '],
    dealer: [
      '  ooooo  ',
      ' owwwwwo ',
      'owwddwwwo',
      'owwdwdwwo',
      'owwdwdwwo',
      'owwdwdwwo',
      'owwddwwwo',
      ' owwwwwo ',
      '  ooooo  '],
    fold: [
      'xx     xx',
      'xxx   xxx',
      ' xxx xxx ',
      '  xxxxx  ',
      '   xxx   ',
      '  xxxxx  ',
      ' xxx xxx ',
      'xxx   xxx',
      'xx     xx'],
    call: [
      '  xxxxx  ',
      ' xxxxxxx ',
      'xxx   xxx',
      'xx     xx',
      'xx     xx',
      'xx     xx',
      'xxx   xxx',
      ' xxxxxxx ',
      '  xxxxx  '],
    raise: [
      '    x    ',
      '   xxx   ',
      '  xxxxx  ',
      ' xxxxxxx ',
      'xxxxxxxxx',
      '   xxx   ',
      '   xxx   ',
      '   xxx   ',
      '   xxx   '],
    threebet: [
      '    x    ',
      '   xxx   ',
      '  xx xx  ',
      ' xx   xx ',
      '         ',
      '    x    ',
      '   xxx   ',
      '  xx xx  ',
      ' xx   xx '],
    fourbet: [
      '    x    ',
      '   xxx   ',
      '  xx xx  ',
      ' xx   xx ',
      '    x    ',
      '   xxx   ',
      '  xx xx  ',
      ' xx   xx ',
      '    x    ',
      '   xxx   ',
      '  xx xx  ',
      ' xx   xx '],
    back: [
      '   x   ',
      '  xx   ',
      ' xxxxxx',
      'xxxxxxx',
      ' xxxxxx',
      '  xx   ',
      '   x   '],
    help: [
      ' xxxxx ',
      'xx   xx',
      'xx   xx',
      '    xx ',
      '   xx  ',
      '   xx  ',
      '       ',
      '   xx  ',
      '   xx  '],
    gear: [
      '      xxx      ',
      '   x  xxx  x   ',
      '  xxx xxx xxx  ',
      ' xxxxxxxxxxxxx ',
      '  xxxxxxxxxxx  ',
      '  xxxx   xxxx  ',
      'xxxxx     xxxxx',
      'xxxxx     xxxxx',
      'xxxxx     xxxxx',
      '  xxxx   xxxx  ',
      '  xxxxxxxxxxx  ',
      ' xxxxxxxxxxxxx ',
      '  xxx xxx xxx  ',
      '   x  xxx  x   ',
      '      xxx      '],
    next: [
      'xx       ',
      'xxxx     ',
      'xxxxxx   ',
      'xxxxxxxx ',
      'xxxxxxxxx',
      'xxxxxxxx ',
      'xxxxxx   ',
      'xxxx     ',
      'xx       '],
    lock: [
      '  xxx  ',
      ' x   x ',
      ' x   x ',
      'xxxxxxx',
      'xxxxxxx',
      'xxx xxx',
      'xxxxxxx',
      'xxxxxxx'],
    flame: [
      '   f   ',
      '   ff  ',
      '  fff  ',
      ' ffff f',
      ' ffffff',
      'fffyfff',
      'ffyyyff',
      ' fyyyf ',
      '  fff  '],
    s: [
      '   x   ',
      '  xxx  ',
      ' xxxxx ',
      'xxxxxxx',
      'xx x xx',
      '   x   ',
      '  xxx  '],
    h: [
      ' xx xx ',
      'xxxxxxx',
      'xxxxxxx',
      'xxxxxxx',
      ' xxxxx ',
      '  xxx  ',
      '   x   '],
    d: [
      '   x   ',
      '  xxx  ',
      ' xxxxx ',
      'xxxxxxx',
      ' xxxxx ',
      '  xxx  ',
      '   x   '],
    c: [
      '  xxx  ',
      '  xxx  ',
      'xxxxxxx',
      'xxxxxxx',
      'xx x xx',
      '   x   ',
      '  xxx  ']
  };
  var SUIT_COLOR = { s: '#151b2b', h: '#e0304e', d: '#2f6fe0', c: '#1f9a55' };
  var CHIP = {
    blind: { o: '#05070d', c: '#3b6fd9', r: '#9cc0ff', w: '#ffffff' },
    raise: { o: '#05070d', c: '#e0304e', r: '#ffa3b3', w: '#ffffff' },
    limp: { o: '#05070d', c: '#1f9a55', r: '#8feebb', w: '#ffffff' },
    ante: { o: '#05070d', c: '#d9a900', r: '#ffe88f', w: '#ffffff' }
  };

  // Builds a sprite as an inline SVG, one square per cell (runs of one colour
  // in a row are merged). `size` is a CSS length for one cell, so stage
  // sprites pass "var(--u)" and UI sprites pass "var(--p) * 4". Each sprite and
  // palette is built once and cloned after that; a canvas per sprite would
  // run the browser out of canvas memory over a long session.
  var SVG = 'http://www.w3.org/2000/svg', sprCache = {};
  function spr(name, pal, size) {
    var rows = SPR[name], w = rows[0].length, h = rows.length, key = name + '|' + JSON.stringify(pal), svg = sprCache[key];
    if (!svg) {
      svg = sprCache[key] = document.createElementNS(SVG, 'svg');
      svg.setAttribute('viewBox', '0 0 ' + w + ' ' + h);
      svg.setAttribute('shape-rendering', 'crispEdges');
      svg.setAttribute('class', 'px');
      svg.setAttribute('aria-hidden', 'true');
      rows.forEach(function (row, y) {
        for (var x = 0; x < row.length;) {
          var col = pal[row[x]], x0 = x;
          while (x < row.length && pal[row[x]] === col) x++;
          if (!col) continue;
          var r = document.createElementNS(SVG, 'rect');
          r.setAttribute('x', x0); r.setAttribute('y', y); r.setAttribute('width', x - x0); r.setAttribute('height', 1);
          r.setAttribute('fill', col);
          svg.appendChild(r);
        }
      });
    }
    var c = svg.cloneNode(true);
    c.style.width = 'calc(' + size + ' * ' + w + ')';
    c.style.height = 'calc(' + size + ' * ' + h + ')';
    return c;
  }
  var U = 'var(--u)';
  function place(el, x, y) {
    el.style.left = 'calc(' + U + ' * ' + Math.round(x) + ')';
    el.style.top = 'calc(' + U + ' * ' + Math.round(y) + ')';
    return el;
  }

  // ---------- state ----------
  var store = {
    get: function (k, d) { try { var v = localStorage.getItem('pet.' + k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
    set: function (k, v) { try { localStorage.setItem('pet.' + k, JSON.stringify(v)); } catch (e) { /* storage may be unavailable */ } }
  };
  // game: 'cash' uses seats/depth/rake/modes/limp/ante; 'mtt' uses mtt.*, where
  // stacks 'mixed' reads stage and you, and stacks 'even' reads depth and ante.
  var DEFAULTS = { game: 'cash', seats: 6, depth: 200, rake: 'low', modes: ['open'], limp: false, ante: false,
    mtt: { stacks: 'mixed', stage: 'early', you: ['short', 'mid', 'big'], depth: 10, ante: true, modes: ['shove', 'call'] } };
  function fresh() { return JSON.parse(JSON.stringify(DEFAULTS)); } // nothing shared with DEFAULTS
  var settings = Object.assign(fresh(), store.get('settings', {}));
  settings.mtt = Object.assign(fresh().mtt, settings.mtt);
  if (!window.MTT_TABLES) settings.mtt.stacks = 'even';
  settings.ante = false; // no cash ante charts; a saved ON would leave nothing to deal
  var misses = store.get('misses', {});
  var streak = 0, history = [], current = null, answered = false, lastKey = '', timer = 0;
  // past: every hand played this session, oldest first. While one of them is
  // back on the table, review holds the live hand and pos is the index into past.
  var past = [], review = null, pos = 0;

  // Compile every spot once.
  SETS.forEach(function (set) {
    set.spots.forEach(function (sp) {
      sp.set = set;
      sp.key = set.id + '/' + sp.id; // the same spot id exists in every set
      sp.compiled = L.compile(sp);
      sp.pool = L.marginal(sp.compiled);
    });
  });
  function seatsOf(set) { return set.seats || 6; }
  function gameOf(set) { return set.game || 'cash'; }
  var MTT_SETS = SETS.filter(function (set) { return gameOf(set) === 'mtt'; });
  var MTT_SEATS = MTT_SETS.length ? seatsOf(MTT_SETS[0]) : 8;
  // Tournament tables with uneven stacks (mtt.js). A spot is
  // [type, hero seat, shover's seat, chart], the chart packing three hands to a
  // character. There are thousands, so each is only unpacked when it is dealt.
  var CODE = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
  var MIXED = [];
  ((window.MTT_TABLES || {}).tables || []).forEach(function (t) {
    var set = { id: t.stage + '-' + t.stacks.join('.'), game: 'mtt', ante: true, bbAnte: true, stacks: t.stacks, stage: t.stage };
    t.spots.forEach(function (a) {
      var bb = t.stacks[a[1]];
      MIXED.push({ set: set, type: a[0], hero: POS[8][a[1]], opener: a[2] === null ? undefined : POS[8][a[2]], code: a[3],
        you: bb <= 12 ? 'short' : bb <= 20 ? 'mid' : 'big', key: set.id + '/' + a[0] + '-' + a[2] + '-' + a[1] });
    });
  });
  function unpack(sp) {
    if (sp.compiled) return sp;
    var play = [], both = [];
    window.MTT_TABLES.hands.forEach(function (h, i) {
      var v = CODE.indexOf(sp.code[Math.floor(i / 3)]) >> (4 - 2 * (i % 3)) & 3;
      if (v === 2) play.push(h); else if (v === 1) both.push(h);
    });
    var push = sp.type === 'push', mix = {};
    if (both.length) mix[push ? 'rf' : 'cf'] = both.join(',');
    sp.ranges = { raise: push ? play.join(',') : '', call: push ? '' : play.join(','), mix: mix };
    sp.compiled = L.compile(sp);
    sp.pool = L.marginal(sp.compiled);
    return sp;
  }
  function tableSize(s) { return (s || settings).game === 'mtt' ? MTT_SEATS : (s || settings).seats; }
  var TABLES = []; // cash table sizes
  SETS.forEach(function (set) { if (gameOf(set) === 'cash' && TABLES.indexOf(seatsOf(set)) < 0) TABLES.push(seatsOf(set)); });
  TABLES.sort(function (a, b) { return a - b; });
  if (TABLES.indexOf(settings.seats) < 0) settings.seats = TABLES[0]; // a saved table size with no charts

  function spotsFor(s) {
    var out = [];
    if (s.game === 'mtt' && s.mtt.stacks === 'mixed') {
      return MIXED.filter(function (sp) {
        return sp.set.stage === s.mtt.stage && s.mtt.you.indexOf(sp.you) >= 0 &&
          s.mtt.modes.indexOf(sp.type === 'push' ? 'shove' : 'call') >= 0;
      });
    }
    if (s.game === 'mtt') {
      MTT_SETS.forEach(function (set) {
        if (set.depthBb !== s.mtt.depth || !!set.ante !== !!s.mtt.ante) return;
        set.spots.forEach(function (sp) {
          if (!sp.pool.length) return;
          if ((sp.type === 'push' && s.mtt.modes.indexOf('shove') >= 0) ||
              (sp.type === 'vspush' && s.mtt.modes.indexOf('call') >= 0)) out.push(sp);
        });
      });
      return out;
    }
    SETS.forEach(function (set) {
      if (gameOf(set) !== 'cash' || seatsOf(set) !== s.seats || !!set.ante !== !!s.ante || set.depthBb !== s.depth || (set.rake || 'low') !== s.rake) return;
      set.spots.forEach(function (sp) {
        if (POS[s.seats].indexOf(sp.hero) < 0 || !sp.pool.length) return;
        var open = s.modes.indexOf('open') >= 0, three = s.modes.indexOf('3bet') >= 0, four = s.modes.indexOf('4bet') >= 0;
        if ((sp.type === 'rfi' && open) || (sp.type === 'limp' && open && s.limp) ||
            (sp.type === 'vsopen' && three) || (sp.type === 'vs3bet' && four)) out.push(sp);
      });
    });
    return out;
  }
  function withSetting(patch) { return Object.assign({}, settings, patch); }
  if (!spotsFor(settings).length) settings = fresh();

  // ---------- dealing ----------
  function pickWeighted(items, weight) {
    var total = 0, i;
    for (i = 0; i < items.length; i++) total += weight(items[i]);
    var r = Math.random() * total;
    for (i = 0; i < items.length; i++) { r -= weight(items[i]); if (r <= 0) return items[i]; }
    return items[items.length - 1];
  }
  function deal() {
    if (current && answered) { past.push(current); if (past.length > 500) past.shift(); }
    // Pick the kind of decision first, so each quiz that is switched on comes
    // up equally often however many charts it has.
    var all = spotsFor(settings), kinds = [];
    function kindOf(sp) { return sp.type + (sp.you || ''); } // short, middling and big stacks count as kinds too
    all.forEach(function (sp) { if (kinds.indexOf(kindOf(sp)) < 0) kinds.push(kindOf(sp)); });
    // Mixed tournament kinds with only a handful of spots come up less, so they don't repeat.
    var kind = pickWeighted(kinds, function (k) {
      return settings.game === 'mtt' ? Math.min(1, all.filter(function (sp) { return kindOf(sp) === k; }).length / 25) : 1;
    });
    var spots = all.filter(function (sp) { return kindOf(sp) === kind; }), spot, pool;
    do {
      spot = unpack(spots[Math.floor(Math.random() * spots.length)]);
      pool = spot.pool.filter(function (p) { return spot.key + ':' + p.hand !== lastKey; });
    } while (!pool.length);
    var pick = pickWeighted(pool, function (p) {
      return p.w * (1 + 2 * Math.min(misses[spot.key + ':' + p.hand] || 0, 3));
    });
    var h = L.BY_KEY[pick.hand], suits = ['s', 'h', 'd', 'c'];
    var s1 = suits[Math.floor(Math.random() * 4)], s2 = s1;
    if (h.type !== 's') { var rest = suits.filter(function (x) { return x !== s1; }); s2 = rest[Math.floor(Math.random() * 3)]; }
    lastKey = spot.key + ':' + pick.hand;
    current = {
      spot: spot, hand: pick.hand, key: lastKey,
      cards: [{ r: L.RANKS[h.hi], s: s1 }, { r: L.RANKS[h.lo], s: s2 }],
      accept: spot.compiled.accept(pick.hand)
    };
    answered = false;
    render();
  }

  // ---------- drawing ----------
  function tableDist(x, y) {
    var dx = Math.max(Math.abs(x - CX) - HALF_STRAIGHT, 0), dy = y - CY;
    return Math.sqrt(dx * dx + dy * dy);
  }
  function drawFelt() {
    var g = $('felt').getContext('2d');
    g.clearRect(0, 0, STAGE_W, STAGE_H);
    for (var y = 0; y < STAGE_H; y++) {
      for (var x = 0; x < STAGE_W; x++) {
        var d = tableDist(x + 0.5, y + 0.5);
        if (d > R_TABLE + 1) continue;
        var col;
        if (d > R_TABLE) col = '#05070d';
        else if (d > R_FELT + 1) col = y + 0.5 < CY - 6 ? '#3a4467' : '#2b3454';
        else if (d > R_FELT) col = '#05070d';
        else if (d > R_FELT - 7 && d <= R_FELT - 6) col = '#17725f';
        else col = '#12614f';
        g.fillStyle = col; g.fillRect(x, y, 1, 1);
      }
    }
  }
  // A point on the line from a seat to the table centre: 0 = seat, 1 = centre.
  function inFront(seat, f) {
    // Seats on the top and bottom rows keep their chips almost straight in
    // front of the plate instead of drifting toward the middle of the table.
    var row = Math.abs(seat[1] - CY) > 30 && f < 0.6;
    return [seat[0] + (CX - seat[0]) * (row ? 0.25 : f), seat[1] + (CY - seat[1]) * (row ? f + 0.05 : f)];
  }
  // The same point pushed `n` logical pixels further toward the table centre.
  function ahead(seat, f, n) {
    var p = inFront(seat, f), vx = CX - p[0], vy = CY - p[1], len = Math.sqrt(vx * vx + vy * vy) || 1;
    return [p[0] + (vx / len) * n, p[1] + (vy / len) * n];
  }
  // The same point moved `side` logical pixels to either side:
  // [further inside the table, nearer the rail].
  function sides(seat, f, side) {
    var p = inFront(seat, f), vx = CX - seat[0], vy = CY - seat[1], len = Math.sqrt(vx * vx + vy * vy) || 1;
    var a = [p[0] - (vy / len) * side, p[1] + (vx / len) * side], b = [p[0] + (vy / len) * side, p[1] - (vx / len) * side];
    return tableDist(a[0], a[1]) <= tableDist(b[0], b[1]) ? [a, b] : [b, a];
  }
  // The smallest move toward the table centre that puts every stack in
  // `list` ([x, y, chips]) wholly on the felt, clear of the rail.
  function ontoFelt(list) {
    var mx = 0, my = 0;
    list.forEach(function (p) { mx += p[0] / list.length; my += p[1] / list.length; });
    var vx = CX - mx, vy = CY - my, len = Math.sqrt(vx * vx + vy * vy) || 1, t = 0;
    function fits() {
      return list.every(function (p) {
        var x = Math.round(p[0] + (vx / len) * t - 4.5) + 4.5, y = p[1] + (vy / len) * t, h = 4.5 + (p[2] - 1);
        // Outline of a stack: a 9-wide column with its corners cut by 2.
        return [[-2.5, -h], [2.5, -h], [-4.5, 2 - h], [4.5, 2 - h], [-4.5, h - 2], [4.5, h - 2], [-2.5, h], [2.5, h]]
          .every(function (c) { return tableDist(x + c[0], y + c[1]) <= R_FELT - 0.5; });
      });
    }
    while (t < 30 && !fits()) t += 0.5;
    return [(vx / len) * t, (vy / len) * t];
  }
  function chipStack(n, pal, x, y) {
    var box = document.createElement('div');
    box.className = 'stack';
    for (var i = 0; i < n; i++) {
      var c = spr('chip', pal, U);
      c.style.top = 'calc(' + U + ' * ' + (2 * (n - 1 - i)) + ')';
      box.appendChild(c);
    }
    return place(box, x - 4.5, y - 4.5 - (n - 1));
  }

  // What each seat has done before the action reaches hero.
  function seatState(spot, pos, order) {
    var hero = order.indexOf(spot.hero), i = order.indexOf(pos);
    if ((spot.type === 'vsopen' || spot.type === 'vspush') && pos === spot.opener) return 'raise';
    // Facing a 3-bet: hero opened, one seat re-raised, everyone else is out.
    if (spot.type === 'vs3bet') return pos === spot.threebettor ? 'raise' : 'folded';
    if (spot.type === 'limp' && spot.limpers.indexOf(pos) >= 0) return 'limp';
    if (pos === 'SB' || pos === 'BB') return i < hero ? 'folded' : 'blind';
    return i < hero ? 'folded' : 'wait';
  }

  function div(cls, text) {
    var el = document.createElement('div');
    el.className = cls;
    if (text !== undefined) el.textContent = text;
    return el;
  }
  // Tournament table. Here the sizes are the question, so everything has its
  // number, in big blinds: a player's box holds what they have left, the chips
  // in front of them carry what they have bet, and the middle is the whole pot.
  function renderMtt() {
    var spot = current.spot, set = spot.set, order = POS[8], heroIdx = order.indexOf(spot.hero), seats = $('seats');
    var pot = set.bbAnte ? 1 : 0; // the big blind's ante goes straight to the middle
    seats.textContent = '';
    for (var k = 0; k < 8; k++) {
      var i = (heroIdx + k) % 8, pos = order[i], at = MTT_AT[k], stack = set.stacks ? set.stacks[i] : set.depthBb;
      var state = seatState(spot, pos, order), shoved = state === 'raise';
      var bet = shoved ? stack : pos === 'SB' ? 0.5 : pos === 'BB' ? 1 : 0;
      var box = div('player ' + (k === 0 ? 'hero' : state));
      box.appendChild(div('name', TAG[pos] || pos));
      box.appendChild(div('left', shoved ? 'ALL IN' : String(stack - bet - (pos === 'BB' && set.bbAnte ? 1 : 0))));
      seats.appendChild(place(box, at.box[0] - 10.5, at.box[1] - 7.5));
      if (bet) {
        pot += bet;
        var chips = bet < 1 ? 1 : bet === 1 ? 2 : bet <= 10 ? 3 : 4, label = String(bet), tag = div('amount', label);
        var x = at.bet[0] - (10 + label.length * 4 + 2) / 2; // chips, then the number, centred together
        seats.appendChild(chipStack(chips, shoved ? CHIP.raise : CHIP.blind, x + 4.5, at.bet[1]));
        if (shoved) tag.className += ' shove';
        seats.appendChild(place(tag, x + 10, at.bet[1] - 3.5));
      }
      if (pos === 'BTN') seats.appendChild(place(spr('dealer', { o: '#05070d', w: '#ffffff', d: '#05070d' }, U), at.d[0] - 4.5, at.d[1] - 4.5));
    }
    var mid = div('pot');
    mid.appendChild(div('name', 'POT'));
    mid.appendChild(div('left', String(pot)));
    seats.appendChild(place(mid, CX - 10, CY - 6));
  }

  // Seats, chips and the dealer button for the current hand.
  function renderSeats() {
    if (current.spot.set.game === 'mtt') { renderMtt(); return; }
    var spot = current.spot, n = tableSize(), order = POS[n], heroIdx = order.indexOf(spot.hero);
    var seats = $('seats');
    seats.textContent = '';
    var placed = [], dealerSpots = []; // chip stacks put down so far: [x, y, chips]
    for (var k = 0; k < n; k++) {
      var pos = order[(heroIdx + k) % n], at = SEATS[n][k];
      var state = k === 0 ? 'hero' : seatState(spot, pos, order);
      var seat = document.createElement('div'), plate = document.createElement('div');
      var label = TAG[pos] || pos, wide = label.length > 4;
      seat.className = 'seat ' + state + (wide ? ' wide' : '');
      plate.className = 'plate';
      plate.textContent = label;
      seat.appendChild(plate);
      seats.appendChild(place(seat, at[0] - (wide ? 10.5 : 8.5), at[1] - 2));

      // Chips sit right in front of the seat that put them in.
      var bet = inFront(at, 0.4), twoStacks = state === 'raise' && spot.type === 'vs3bet';
      var out = null, pal = CHIP.blind; // out: [x, y, chips] per stack
      if (twoStacks) {
        // A 3-bet is two stacks, so it reads as bigger than hero's open. They
        // sit side by side, tight against the seat that made it.
        var pair = sides(at, 0.36, 5).sort(function (p, q) { return p[1] - q[1]; }); // nearer stack drawn last
        out = [[pair[0][0], pair[0][1], 5], [pair[1][0], pair[1][1], 4]]; pal = CHIP.raise;
      }
      else if (state === 'raise' || (k === 0 && spot.type === 'vs3bet')) { out = [[bet[0], bet[1], 4]]; pal = CHIP.raise; }
      else if (state === 'limp') { out = [[bet[0], bet[1], 2]]; pal = CHIP.limp; }
      else if (pos === 'SB') out = [[bet[0], bet[1], 1]];
      else if (pos === 'BB') out = [[bet[0], bet[1], 2]];
      var shift = out ? ontoFelt(out) : [0, 0];
      (out || []).forEach(function (st) {
        seats.appendChild(chipStack(st[2], pal, st[0] + shift[0], st[1] + shift[1]));
        placed.push([st[0] + shift[0], st[1] + shift[1], st[2]]);
      });
      if (spot.set.ante) {
        var an = inFront(at, 0.82);
        seats.appendChild(chipStack(1, CHIP.ante, an[0], an[1]));
      }
      if (pos === 'BTN') {
        // The dealer button also sits right in front of its seat. With chips
        // out it tries beside them, then further in, until it is clear.
        var near = sides(at, 0.4, 11), far = sides(at, 0.4, 16);
        dealerSpots = (out ? [] : [inFront(at, 0.4)]).concat(
          twoStacks ? [ahead(at, 0.36, 14), near[0], near[1]] : [near[0], near[1], ahead(at, 0.4, 13)],
          [far[0], far[1], ahead(at, 0.4, 19)]
        ).map(function (d) {
          d = [d[0] + shift[0], d[1] + shift[1]];
          var ds = ontoFelt([[d[0], d[1], 1]]);
          return [d[0] + ds[0], d[1] + ds[1]];
        });
      }
    }
    // Placed after every seat's chips are down, so it never covers any of them.
    var clear = dealerSpots.filter(function (d) {
      return placed.every(function (st) { return Math.abs(d[0] - st[0]) >= 10 || Math.abs(d[1] - st[1]) >= 10 + (st[2] - 1); });
    })[0] || dealerSpots[0];
    if (clear) seats.appendChild(place(spr('dealer', { o: '#05070d', w: '#ffffff', d: '#05070d' }, U), clear[0] - 4.5, clear[1] - 4.5));
  }

  function renderCards() {
    var cards = $('cards');
    cards.textContent = '';
    current.cards.forEach(function (c) {
      var el = document.createElement('div');
      el.className = 'card';
      var b = document.createElement('b');
      b.textContent = c.r;
      b.style.color = SUIT_COLOR[c.s];
      el.appendChild(b);
      el.appendChild(spr(c.s, { x: SUIT_COLOR[c.s] }, 'var(--u) * 2'));
      cards.appendChild(el);
    });
    var names = { s: 'spades', h: 'hearts', d: 'diamonds', c: 'clubs' };
    cards.setAttribute('aria-label', current.cards.map(function (c) { return c.r + ' of ' + names[c.s]; }).join(', '));
  }

  var ICON = { fold: 'fold', call: 'call', raise: 'raise' };
  var FILL = { r: C('raise'), c: C('call'), f: '#202a49' };
  var LABEL = { fold: 'Fold', call: 'Call', raise: 'Raise' };
  var RAISE_ICON = { vsopen: 'threebet', vs3bet: 'fourbet' }, RAISE_LABEL = { vsopen: '3-bet', vs3bet: '4-bet', push: 'All in' };
  var CALL_LABEL = { vspush: 'Call all in' };
  function icon(a, spot) { return (a === 'raise' && RAISE_ICON[spot.type]) || ICON[a]; }
  function actionButton(a, spot) {
    var b = document.createElement('button');
    b.className = 'act ' + a;
    b.dataset.a = a;
    b.setAttribute('aria-label', (a === 'raise' && RAISE_LABEL[spot.type]) || (a === 'call' && CALL_LABEL[spot.type]) || LABEL[a]);
    b.appendChild(spr(icon(a, spot), { x: C('bg') }, 'var(--p) * 5'));
    b.addEventListener('click', function () { answer(a); });
    return b;
  }
  function renderActions() {
    var box = $('actions');
    box.textContent = '';
    current.spot.compiled.actions.forEach(function (a) { box.appendChild(actionButton(a, current.spot)); });
  }

  function renderChart() {
    var grid = $('grid'), R = L.RANKS, comp = current.spot.compiled;
    grid.textContent = '';
    for (var i = -1; i < 13; i++) {
      for (var j = -1; j < 13; j++) {
        var el;
        if (i < 0 || j < 0) {
          el = document.createElement('span');
          el.textContent = i < 0 && j < 0 ? '' : R[i < 0 ? j : i];
        } else {
          var k = i === j ? R[i] + R[j] : i < j ? R[i] + R[j] + 's' : R[j] + R[i] + 'o';
          el = document.createElement('i');
          var cat = comp.category(k);
          if (cat.length === 2) {
            el.style.background = 'linear-gradient(90deg, ' + FILL[cat[0]] + ' 50%, ' + FILL[cat[1]] + ' 50%)';
          } else {
            el.className = cat;
          }
          if (k === current.hand) el.className += ' me';
        }
        grid.appendChild(el);
      }
    }
    var legend = $('legend');
    legend.textContent = '';
    var tag = document.createElement('span'), versus = current.spot.opener || current.spot.threebettor;
    tag.textContent = (TAG[current.spot.hero] || current.spot.hero) + (versus ? ' v ' + (TAG[versus] || versus) : '');
    legend.appendChild(tag);
    comp.actions.slice().reverse().forEach(function (a) {
      var d = document.createElement('div'), sw = document.createElement('i');
      sw.className = a;
      d.appendChild(sw);
      d.appendChild(spr(icon(a, current.spot), { x: C(a) }, 'var(--u) * 0.6'));
      legend.appendChild(d);
    });
  }

  function renderBar() {
    $('streak').textContent = streak;
    var pips = $('pips');
    pips.textContent = '';
    for (var i = 0; i < 12; i++) {
      var p = document.createElement('i'), h = history[history.length - 12 + i];
      var slot = history.length >= 12 ? h : history[i];
      if (slot === true) p.className = 'ok'; else if (slot === false) p.className = 'bad';
      pips.appendChild(p);
    }
  }

  function render() {
    $('chart').hidden = true;
    $('peekBtn').setAttribute('aria-pressed', 'false');
    $('backBtn').setAttribute('aria-pressed', String(!!review));
    $('backBtn').hidden = review ? pos === 0 : !past.length; // nothing further back than the first hand
    $('stage').className = '';
    renderSeats();
    renderCards();
    renderActions();
    renderBar();
  }

  // ---------- answering ----------
  // A miss shows the chart, then puts the same hand back until it is played
  // right. Only the first answer to a hand scores: a replay, or a hand gone
  // back to, moves no pip, streak or miss count.
  function answer(a) {
    if (answered) return;
    answered = true;
    $('peekBtn').setAttribute('aria-pressed', 'false');
    var ok = current.accept.indexOf(a) >= 0;
    if (!review && !current.missed) {
      history.push(ok);
      if (history.length > 60) history.shift();
      streak = ok ? streak + 1 : 0;
      if (ok) { if (misses[current.key]) misses[current.key]--; }
      else misses[current.key] = (misses[current.key] || 0) + 1;
      store.set('misses', misses);
      renderBar();
    }
    if (!ok && !review) current.missed = true;
    var stage = $('stage');
    stage.className = '';
    void stage.offsetWidth; // restart the flash animation
    stage.className = ok ? 'ok' : 'bad';
    Array.prototype.forEach.call($('actions').children, function (b) {
      b.disabled = true;
      if (current.accept.indexOf(b.dataset.a) >= 0) b.classList.add('right'); else b.classList.add('dim');
    });
    clearTimeout(timer);
    if (ok) {
      timer = setTimeout(review ? forward : deal, 550);
    } else {
      renderChart();
      $('chart').hidden = false;
      timer = setTimeout(showNext, 700);
    }
  }
  // Peeking at the chart before answering: it pops up over the table and a
  // second tap puts it away, with the same hand still waiting for an answer.
  // No pip and no streak change, but the hand is marked to come back sooner.
  function togglePeek() {
    if (answered) return;
    var chart = $('chart'), opening = chart.hidden;
    if (opening) {
      if (!review && !current.peeked && !current.missed) {
        current.peeked = true;
        misses[current.key] = (misses[current.key] || 0) + 1;
        store.set('misses', misses);
      }
      renderChart();
    }
    chart.hidden = !opening;
    $('peekBtn').setAttribute('aria-pressed', String(opening));
  }
  // Back through the hands already played, one per press, as far as the
  // first. Each is dealt again as it was, to be played like any other hand;
  // getting it right moves on to the one after it, and in the end to the hand
  // that was waiting.
  function goBack() {
    if (review) { if (pos > 0) { clearTimeout(timer); pos--; showPast(); } return; }
    if (answered || !past.length) return;
    review = current; pos = past.length - 1;
    showPast();
  }
  function showPast() {
    current = past[pos]; answered = false;
    render();
  }
  function forward() {
    if (!review) return;
    clearTimeout(timer);
    if (pos < past.length - 1) { pos++; showPast(); }
    else { current = review; review = null; answered = false; render(); }
  }
  // Leaves the chart that is up after a miss: the same hand again.
  function advance() {
    if (!answered || $('chart').hidden) return;
    clearTimeout(timer);
    if (review || current.missed) { answered = false; render(); } else deal();
  }
  function showNext() {
    var box = $('actions');
    box.textContent = '';
    var b = document.createElement('button');
    b.className = 'act next';
    b.setAttribute('aria-label', 'Try this hand again');
    b.appendChild(spr('next', { x: C('bg') }, 'var(--p) * 5'));
    b.addEventListener('click', advance);
    box.appendChild(b);
  }

  // ---------- sheets ----------
  function openSheet(build) {
    var body = $('sheetBody');
    body.textContent = '';
    build(body);
    var close = document.createElement('button');
    close.className = 'close';
    close.setAttribute('aria-label', 'Close');
    close.appendChild(spr('fold', { x: C('ink') }, 'var(--p) * 3'));
    close.addEventListener('click', closeSheet);
    body.appendChild(close);
    $('sheet').hidden = false;
  }
  function closeSheet() { $('sheet').hidden = true; }

  function segRow(label, options) {
    var row = document.createElement('div'), name = document.createElement('span'), seg = document.createElement('div');
    row.className = 'row';
    seg.className = 'seg' + (options.length > 2 && options.some(function (o) { return (o.text || '').length > 4; }) ? ' tight' : '');
    name.textContent = label;
    row.appendChild(name);
    options.forEach(function (o) {
      var b = document.createElement('button');
      b.id = 'opt-' + label.toLowerCase() + '-' + o.id;
      b.setAttribute('aria-label', o.aria);
      b.setAttribute('aria-pressed', String(o.on));
      if (o.text) b.appendChild(document.createTextNode(o.text));
      if (o.locked) {
        b.disabled = true;
        b.dataset.tip = 'Not available for this configuration'; // shown on hover by index.html
        b.setAttribute('aria-label', o.aria + ', not available for this configuration');
        b.appendChild(spr('lock', { x: C('dim') }, 'var(--p) * 2'));
      }
      b.addEventListener('click', function () { o.pick(); saveSettings(); });
      seg.appendChild(b);
    });
    row.appendChild(seg);
    return row;
  }
  function saveSettings() {
    store.set('settings', settings);
    clearTimeout(timer);
    past = []; review = null; current = null; // old hands may not fit the new table
    openSettings();
    deal();
  }
  function has(patch) { return spotsFor(withSetting(patch)).length > 0; }
  function anySpot(test) { return SETS.some(function (set) { return gameOf(set) === 'cash' && set.spots.some(function (sp) { return test(sp, set); }); }); }
  function openSettings() {
    openSheet(function (body) {
      // Cash charts or tournament push/fold, offered when both exist.
      if (MTT_SETS.length) {
        body.appendChild(segRow('GAME', [
          { id: 'cash', text: 'CASH', aria: 'Cash game charts', on: settings.game === 'cash', locked: false, pick: function () { settings.game = 'cash'; } },
          { id: 'mtt', text: 'MTT', aria: 'Tournament push or fold', on: settings.game === 'mtt', locked: false, pick: function () { settings.game = 'mtt'; } }
        ]));
      }
      if (settings.game === 'mtt') { mttRows(body); return; }
      // Table size, offered only when chart sets exist for more than one.
      if (TABLES.length > 1) {
        body.appendChild(segRow('SEATS', TABLES.map(function (n) {
          return { id: n, text: String(n), aria: n + ' seats', on: settings.seats === n, locked: !has({ seats: n }) && settings.seats !== n,
            pick: function () { settings.seats = n; } };
        })));
      }
      // Stack depth the ranges were solved for. A depth with no data is locked.
      function hasSet(d, r) { return SETS.some(function (set) { return set.depthBb === d && (set.rake || 'low') === r; }); }
      body.appendChild(segRow('BB', [100, 200].map(function (d) {
        return { id: d, text: String(d), aria: d + ' big blinds deep', on: settings.depth === d,
          locked: !SETS.some(function (set) { return set.depthBb === d; }),
          pick: function () {
            settings.depth = d;
            // Keep the rake choice if this depth has it, otherwise fall back.
            if (!hasSet(d, settings.rake)) settings.rake = settings.rake === 'low' ? 'high' : 'low';
          } };
      })));
      // Rake the charts were solved for: LOW is the source's "500z" setting,
      // HIGH is 5% with a 2.5bb cap (small stakes). Locked where no chart set exists.
      body.appendChild(segRow('RAKE', ['low', 'high'].map(function (r) {
        return { id: r, text: r.toUpperCase(), aria: r + ' rake charts', on: settings.rake === r,
          locked: !hasSet(settings.depth, r), pick: function () { settings.rake = r; } };
      })));
      // Which decisions get dealt. Any mix, but at least one stays on.
      body.appendChild(segRow('SPOT', [
        { id: 'open', text: 'OPEN', aria: 'Open raise', type: 'rfi' },
        { id: '3bet', text: '3BET', aria: '3-bet, facing an open', type: 'vsopen' },
        { id: '4bet', text: '4BET', aria: '4-bet, facing a 3-bet', type: 'vs3bet' }
      ].map(function (m) {
        var on = settings.modes.indexOf(m.id) >= 0;
        return { id: m.id, text: m.text, aria: m.aria, on: on,
          locked: !anySpot(function (sp) { return sp.type === m.type; }),
          pick: function () {
            if (!on) settings.modes.push(m.id);
            else if (settings.modes.length > 1) settings.modes = settings.modes.filter(function (x) { return x !== m.id; });
          } };
      })));
      // Limped pots and ante games have no charts yet, so their rows stay
      // hidden until a set that covers them is added to ranges.js.
      if (anySpot(function (sp) { return sp.type === 'limp'; })) {
        body.appendChild(segRow('LIMPERS', [
          { id: 'off', text: 'OFF', aria: 'No limpers', on: !settings.limp, locked: false, pick: function () { settings.limp = false; } },
          { id: 'on', text: 'ON', aria: 'Limpers in the pot', on: settings.limp, locked: false, pick: function () { settings.limp = true; } }
        ]));
      }
      if (anySpot(function (sp, set) { return set.ante; })) {
        body.appendChild(segRow('ANTE', [
          { id: 'off', text: 'OFF', aria: 'No ante', on: !settings.ante, locked: false, pick: function () { settings.ante = false; } },
          { id: 'on', text: 'ON', aria: 'Ante game', on: settings.ante, locked: false, pick: function () { settings.ante = true; } }
        ]));
      }
    });
  }
  // Tournament settings: the stack everyone has, the ante, and which side of
  // the shove gets dealt. Every option is its own solve (tools/pushfold).
  function mttRows(body) {
    var depths = [];
    MTT_SETS.forEach(function (set) { if (depths.indexOf(set.depthBb) < 0) depths.push(set.depthBb); });
    depths.sort(function (a, b) { return a - b; });
    function pick(label, key, options) { // one choice
      body.appendChild(segRow(label, options.map(function (o) {
        return { id: o[0], text: o[1], aria: o[2], on: settings.mtt[key] === o[0], locked: false, pick: function () { settings.mtt[key] = o[0]; } };
      })));
    }
    function toggles(label, key, options) { // any mix, but at least one stays on
      body.appendChild(segRow(label, options.map(function (o) {
        var list = settings.mtt[key], on = list.indexOf(o[0]) >= 0;
        return { id: o[0], text: o[1], aria: o[2], on: on, locked: false,
          pick: function () {
            if (!on) list.push(o[0]);
            else if (list.length > 1) settings.mtt[key] = list.filter(function (x) { return x !== o[0]; });
          } };
      })));
    }
    var SPOT = [['shove', 'SHOVE', 'Shove or fold'], ['call', 'CALL', 'Call a shove or fold']];
    if (MIXED.length) pick('STACKS', 'stacks', [['mixed', 'MIXED', 'Every player has a different stack'], ['even', 'EVEN', 'Every player has the same stack']]);
    if (settings.mtt.stacks === 'mixed') {
      pick('STAGE', 'stage', [['early', 'EARLY', 'Early on, chips only'], ['bubble', 'BUBBLE', 'One player from the money, ICM'], ['final', 'FINAL', 'Final table, ICM']]);
      toggles('YOU', 'you', [['short', 'SHORT', 'Your stack is 12 big blinds or less'], ['mid', 'MID', 'Your stack is 13 to 20 big blinds'], ['big', 'BIG', 'Your stack is over 20 big blinds']]);
      toggles('SPOT', 'modes', SPOT);
      return;
    }
    function hasMtt(d, a) { return MTT_SETS.some(function (set) { return set.depthBb === d && !!set.ante === a; }); }
    body.appendChild(segRow('BB', depths.map(function (d) {
      return { id: d, text: String(d), aria: d + ' big blind stacks', on: settings.mtt.depth === d,
        locked: !hasMtt(d, settings.mtt.ante), pick: function () { settings.mtt.depth = d; } };
    })));
    body.appendChild(segRow('ANTE', [
      { id: 'on', text: 'BB', aria: 'Big blind ante', on: settings.mtt.ante, locked: !hasMtt(settings.mtt.depth, true), pick: function () { settings.mtt.ante = true; } },
      { id: 'off', text: 'NONE', aria: 'No ante', on: !settings.mtt.ante, locked: !hasMtt(settings.mtt.depth, false), pick: function () { settings.mtt.ante = false; } }
    ]));
    toggles('SPOT', 'modes', SPOT);
  }

  // ---------- sizing ----------
  // The page is one column: status strip (60 tall), stage, action buttons
  // (116), with 8 of padding around the stage. Those are --p units and mirror
  // index.html. This picks the biggest stage pixel that fits the window.
  // Sizes go up in whole device pixels, not whole CSS pixels, so the art stays
  // sharp on a high-density screen and still gets steps like 4.5. --p keeps
  // the phone's proportion to --u (a third), and may drop to a quarter where
  // that buys a bigger table.
  var CHROME_W = 16, CHROME_H = 184;
  function fit() {
    var w = window.innerWidth, h = window.innerHeight, dpr = window.devicePixelRatio || 1;
    var u = 2, p = 1;
    search: for (var n = Math.floor(Math.min(w / STAGE_W, h / STAGE_H) * dpr); n >= 2 * dpr; n--) {
      var hi = Math.max(dpr, Math.floor(n / 3)), lo = Math.min(hi, Math.max(dpr, Math.ceil(n / 4)));
      for (var m = hi; m >= lo; m--) {
        if (CHROME_W * m + STAGE_W * n <= w * dpr && CHROME_H * m + STAGE_H * n <= h * dpr) { u = n / dpr; p = m / dpr; break search; }
      }
    }
    var root = document.documentElement.style;
    root.setProperty('--u', u + 'px');
    root.setProperty('--p', p + 'px');
    root.setProperty('--fs', Math.round(u * 3.4) + 'px');
  }

  // ---------- boot ----------
  $('flame').appendChild(spr('flame', { f: '#ff7a3d', y: C('hero') }, 'var(--p) * 2'));
  $('gearBtn').appendChild(spr('gear', { x: C('ink') }, 'var(--p) * 2'));
  $('gearBtn').addEventListener('click', openSettings);
  $('sheet').addEventListener('click', function (e) { if (e.target === $('sheet')) closeSheet(); });
  $('chart').addEventListener('click', function () { if (answered) advance(); else togglePeek(); });
  $('backBtn').appendChild(spr('back', { x: C('ink') }, U));
  $('backBtn').addEventListener('click', goBack);
  $('peekBtn').appendChild(spr('help', { x: C('ink') }, U));
  $('peekBtn').addEventListener('click', togglePeek);
  document.addEventListener('keydown', function (e) {
    if (!$('sheet').hidden) { if (e.key === 'Escape') closeSheet(); return; }
    var map = { f: 'fold', c: 'call', r: 'raise' }, a = map[e.key.toLowerCase()];
    if (e.key === '?') togglePeek();
    else if (a && !answered && current.spot.compiled.actions.indexOf(a) >= 0) answer(a);
    else if (e.key === 'Backspace' || e.key === 'ArrowLeft') goBack();
    else if (e.key === 'ArrowRight') forward();
    else if ((e.key === 'Enter' || e.key === ' ') && answered && !$('chart').hidden) { e.preventDefault(); advance(); }
  });
  window.addEventListener('resize', fit);
  fit();
  drawFelt();
  deal();
})();
