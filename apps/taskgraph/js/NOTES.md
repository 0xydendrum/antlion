# taskgraph JavaScript port: notes

Same 15 modules as `py/` (`src/<module>.mjs`, ESM, Node 22, no dependencies). Facade: `new App().handleJson(text)` in
`src/api.mjs`. Function names are camelCase (`is_name` -> `isName`, `Scheduler.start_next` -> `startNext`);
`@site:` anchors sit on the same logical lines as in `py/` (108 ids, checked by `build/check_port.py`).
Run: `node --test "test/**/*.test.mjs"`. `TRUSTED` lists `src/canon.mjs` and the generated visible case tests.

DESIGN.md and the Python code agree everywhere I looked; no disagreement to report.

## Stdlib differences handled

- **JSON** (`canon.mjs`): own parser and serializer. `JSON.parse` loses integers beyond 2^53 and keeps the last of two
  equal keys, so it is not used. Ints parse from their text: more than 19 digits or outside int64 is `bad_json`; ints
  beyond 2^53 are `BigInt`, all others `Number` (`-0` becomes `0`). `isInt` (common.mjs) accepts both; every range check
  runs before arithmetic, and a BigInt is by construction larger than any limit, so no code mixes it into math.
  Duplicate keys, floats, `NaN`/`Infinity`, nesting over 64 (a raw scan like `json_nesting`) are `bad_json`.
  Lone surrogates are `bad_json` whether escaped (`\ud800`) or raw in the JS string; an escaped high surrogate followed
  by a raw low one is also lone (Python keeps them as two code points).
- **Dicts** are null-prototype objects (`dict()`), so a key such as `constructor` or `__proto__` is plain data;
  parsed objects are the same. `Object.hasOwn` is used where a plain object is checked (ops table, params).
- **String order** is by code point (`cmpStr`); JS `<` and `sort()` compare UTF-16 units, which differs above U+FFFF
  (matters for `meta` keys and store paths, which may hold any Unicode). Responses sort keys the same way.
- **String length** counts code points (`cpLen`), not UTF-16 units: state/file/path/cron/template/param/log limits and
  the 120-char log cut (`Array.from(text).slice(0, 120)`).
- **Integer division** is `Math.floor` (all operands are non-negative, as in Python).
- **Regex `$`** (no multiline flag) matches only at the very end, so a trailing `\n` never passes `isName`, ids or cron numbers.
- **Tuples** in the heap are arrays compared by a small `cmp` (numbers numerically, strings by code point).
- **Heap length** is a getter `heap.length`; Python's `len(heap)`.
- **cron `expandItem`**: a step of 0 (only reachable when `sec-cron-range` is deleted) makes `Array.from` throw
  RangeError, as Python's `range(.., 0)` raises ValueError; a plain `for` loop would hang the grader.
- `require` in `roles.mjs` is an ordinary export name (it is not a keyword in ESM).

## Tests

`test/cases_<stem>.test.mjs` generated from `fixtures/visible/*.json`; hidden ones (`js.hidden/test/`) from
`fixtures/hidden/*.json` with `--tripwires 2` (sidecars `.tripwires.json`; the `json-depth` stem keeps its hyphen).
`test/core.test.mjs`, `services.test.mjs`, `api.test.mjs` port the Python unit tests and add BigInt, `__proto__`,
code-point order and surrogate cases.
