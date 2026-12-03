# taskgraph (Rust port): notes

Same 15 modules as the Python reference, one file each in `src/`, same public function names (snake_case), same
`@site:` anchors. Facade: `App::new()` + `handle_json(&mut self, &str) -> String` (`src/api.rs`, re-exported at the
crate root). No dependencies, no `unsafe`, no floats.

## Where Rust differs from Python (and what was done)
- **JSON** (`canon.rs`, trusted): own parser and serializer. `Json` is `Null | Bool | Int(i64) | Str | List | Obj(BTreeMap)`.
  Integer literals are read as digits and range-checked (more than 19 digits, or outside -2^63..2^63-1, is `bad_json`),
  so nothing wraps. A fraction or exponent is `bad_json` (float). Duplicate keys, `NaN`/`Infinity`, a raw control char
  in a string and any bad escape are `bad_json`. Nesting over 64 is checked by a pre-scan, like Python, before parsing.
  `-0` parses as 0 (same as Python's `int("-0")`).
- **Lone surrogates**: `\ud800`-style escapes are decoded by hand; a high surrogate must be followed by `\u` + a low
  one (then it is one char), any other surrogate escape is `bad_json`. A Rust `&str` cannot hold a raw lone surrogate,
  so that Python test case (`"\ud800"` as a raw char) has no Rust equivalent.
- **Key order**: objects are `BTreeMap<String, _>`; UTF-8 byte order equals code point order, so responses are sorted
  by code point with no extra work. The same holds for every sorted id list.
- **Lengths** count chars (`chars().count()`, helper `common::clen`), never bytes: state size, file size, log text
  cut, path, cron, template and param limits.
- **Dynamic types**: Python validators take any value. Here `validate_id/priority/deps/task/stored` take `&Json`;
  typed inputs (`&str`, `i64`) are used where the facade has already checked the type. `tasks::is_id(&str)` is the
  boolean form of `validate_id` (used by `logfmt::format_line`). `validate_task` returns a `Defn` (the 8 definition
  fields); a stored `Task` wraps a `Defn` plus the 6 runtime fields (`task.defn.deps`). `Defn::to_json` is the
  normal form that `validate_stored` compares against (so unsorted deps are `bad_task`).
- **Return types**: errors are `Result<T, TgError>` (`TgError { kind: &'static str }`). `Heap::pop` returns `Option`
  (Python raises on empty). Python's "None" is `Option`. `tasks::task_view` returns a `Result` because it builds the argv.
- **Division / modulo**: every use is on non-negative `i64`, so Rust's truncating `/` and `%` agree with Python's floor
  versions, as DESIGN.md requires. All arithmetic is `i64`; the largest products (bucket refill, clock) stay far below 2^63.
- **Name collisions**: none; each module is its own namespace, so no prefixes were needed.
- `cron::expand_item` uses `step_by(step.max(1))`: `step_by(0)` panics in Rust, and with the `sec-cron-range` region cut
  out `*/0` must be accepted (the hole the region closes), not crash.

## DESIGN.md vs the Python code
No disagreement found that changes behaviour. (DESIGN says `Heap.pop` returns the old root; the Rust one wraps it in `Option`.)

## Tests
`tests/cases.rs` (all visible fixtures merged into one binary) and `tests/unit.rs` (ports of `test_api.py`, `test_core.py`,
`test_services.py`) are the visible set; the generated hidden file goes to `../rs.hidden/tests/hidden_cases.rs` (one
binary) with its `.tripwires.json`. The generated files emit `non_snake_case` warnings (`case_<stem>__<id>`); that is
the generator's naming, left alone.
