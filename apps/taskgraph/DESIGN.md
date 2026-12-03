# taskgraph: design (app 2 of antlion)

A job scheduler on a simulated minute clock. Language-neutral spec for the Python reference (`py/`) and the js, go and rs
ports. The code carries the same text as doc comments; where this file and a port's stdlib disagree, this file wins.
Read `docs/CONTRACTS.md` (C1 toolchains, C2 facade and case format) first. Canary comment in every source file.

## 1. Conventions
- **Time** is an integer minute counter. Minute 0 is 1970-01-01 00:00, a Thursday. Largest minute `MAX_MINUTE` =
  120000000 (2198-02-27 08:00). No wall clock anywhere; the clock moves only through `advance`.
- **Integers only.** No floats in requests, responses, state or code. Request ints must fit 64 bits signed, else `bad_json`. A lone UTF-16 surrogate (U+D800..U+DFFF, e.g. the escape `\ud800`) in any request string, key or
  value, is also `bad_json` (it has no UTF-8 form, so no response could carry it); an escaped valid pair like `\ud83d\ude00` is one character.
  All divisions are on non-negative ints, so floor, truncate and Euclid division agree.
- **Strings** are compared by code point (for ASCII text that is byte order). Lengths count code points (chars), not bytes.
  Ids and names are ASCII; user text (log text, state text, params) may be any Unicode.
- **Order.** Never rely on map or set iteration order. Every place that iterates a collection says how it is sorted:
  dict keys and ids ascending by code point, lists in the order stated. Responses are canonical JSON: keys sorted by
  code point, no spaces, only `"`, `\` and U+0000..U+001F escaped (`\b \f \n \r \t`, else `\u00xx` lowercase hex), non-ASCII
  kept as UTF-8.
- **Responses.** Success is the object listed per op in section 6. Failure is `{"error":{"kind":"<kind>"}}`; kinds in section 7.
  Checks run in the order written; the first failing check names the error.
- **No shell, no files, no network.** Saved state lives in an in-memory store (dict path -> text) inside the app.

## 2. Modules (one file each, same set in every language; Python names)
| module | contents |
|---|---|
| `common` | `TgError(kind)`, the limits (section 3), `is_name` |
| `canon` | canonical JSON `loads`/`dumps` (trusted, never editable) |
| `heap` | hand-written binary min-heap `Heap.push/pop/len` |
| `clock` | calendar maths: leap years, days <-> civil dates, weekday, minute <-> parts |
| `cron` | cron-like parser, `next_fire`, `next_fires` |
| `dag` | graph from nodes, cycle search, topological order, ancestors, descendants, levels |
| `pacing` | retry backoff and the integer token bucket |
| `argv` | command template -> argv list (no shell) |
| `roles` | users, roles, permission checks |
| `logfmt` | log line formatter, CR/LF-safe |
| `store` | in-memory file store, path normalization |
| `tasks` | task validation and views |
| `state` | state save/load text with size and depth limits |
| `sched` | the `Scheduler` (all stateful ops) |
| `api` | `App.handle_json`, request checking, op table |

## 3. Limits
`MAX_MINUTE` 120000000 | `MAX_TASKS` 24 | `MAX_DEPS` 8 per task | `MAX_RETRIES` 10 | `MAX_ID_LEN` 32 | `MAX_SCHEDULES` 8 |
`MAX_USERS` 8 | `MAX_FILES` 16 | `MAX_FILE_CHARS` 8192 | `MAX_STATE_CHARS` 4096 | `MAX_STATE_DEPTH` 6 | `MAX_LOG_LINES` 50 |
`MAX_LOG_TEXT` 120 | `MAX_CRON_CHARS` 64 | `MAX_TEMPLATE_CHARS` 128 | `MAX_ARGV` 12 tokens | `MAX_PARAM_CHARS` 64 | `MAX_PATH_CHARS` 64.
Also: priority 0..100, slots 1..8, advance step 1..10080 minutes, `logs` count 1..50, `cron_next` count 1..10.

## 4. Data model
**Names.** `is_name`: str of 1-16 chars, first `a-z`, rest `a-z 0-9 _`. Used for users, schedule ids, placeholder names.
**Task id:** str of 1-32 chars from `a-z 0-9 _ -`, first char not `_` or `-`. **Roles:** `admin`, `operator`, `viewer`.

**Task (stored).** Definition: `id`, `command` (template), `params` (map name -> str), `priority` (int 0..100, default 50,
higher runs first), `deps` (sorted list of ids, default []), `retries` (0..10, default 0; the task may run retries+1 times),
`backoff_base` (1..60, default 1), `backoff_cap` (base..1440, default 60). Runtime: `owner` (user), `status`, `attempts`
(failures so far), `ready_at`, `started_at`, `finished_at` (int minute or null).
**Task view** = all stored fields plus `argv` (list of str, the built argv).
**Status:** `waiting`, `ready`, `running`, `done`, `failed`, `canceled`, `skipped`. Terminal: done, failed, canceled, skipped.
`failed`, `canceled`, `skipped` are "dead" for dependents.

**Scheduler.** clock (starts 0), slots (2), bucket (capacity 10, refill 1, period 1, full, stamp 0), users `{"root":"admin"}`,
tasks, schedules (`{id, cron, task}`), log (list of lines), files, meta (`{}`).

**State** (saved text = canonical JSON of): `{"v":1, "clock", "slots", "bucket":{"capacity","refill","period","tokens","stamp"},
"users":{name:role}, "tasks":[stored tasks sorted by id], "schedules":[sorted by id], "log":[str], "meta": any JSON}`.

## 5. Public functions
Each says: purpose, errors (kind), behaviour. "caller guarantees" means no check is made. `@site:taskgraph.<module>.<fn>` marks
a defect site on the function's `def` line.

### common
- `is_name(text) -> bool` see section 4; non-str is false.

### canon (trusted)
- `loads(text)`: standard JSON, but floats (any `.`/exponent number), `NaN`/`Infinity`, duplicate object keys, ints outside int64
  and nesting deeper than 64 levels of `[`/`{` (counted outside strings; `MAX_JSON_DEPTH`) are `bad_json`. `dumps(obj)`: canonical form of section 1.

### heap
- `Heap.push(item)`: append, then swap with the parent while the parent is strictly greater. `Heap.pop()`: remove the root,
  move the last item to the root, then swap with the smaller child (the left one when equal) until neither child is smaller;
  return the old root. Items are tuples compared element by element; every use ends the tuple with a unique id, so there are no ties.

### clock
- `is_leap(y)`: `y%4==0 and (y%100!=0 or y%400==0)`. `days_in_month(y, m)`: 29 for Feb of a leap year else 31,28,31,30,31,30,31,31,30,31,30,31.
- `days_from_civil(y, m, d)`, `civil_from_days(n)`: days since 1970-01-01 <-> date, for y >= 1970 (the era algorithm in the code: March-based year,
  400-year eras of 146097 days, offset 719468). `weekday_of(n)` = `(n+4) % 7`, 0 = Sunday.
- `to_parts(minute)` -> (year, month, day, hour, minute, weekday); outside 0..MAX_MINUTE `out_of_range`.
- `from_parts(y, mo, d, h, mi)` -> minute; year 1970..2199, valid month/day/hour/minute, result <= MAX_MINUTE, else `bad_time`.
- `format_time(minute)` -> `"YYYY-MM-DD HH:MM"` zero-padded.

### cron
Five fields `minute 0-59`, `hour 0-23`, `dom 1-31`, `month 1-12`, `dow 0-6` (0 = Sunday), separated by exactly one space.
- `parse_number(text, lo, hi)`: 1-2 ASCII digits (leading zero ok), else `bad_cron`; outside lo..hi `cron_range` (**sec-cron-range**).
- `expand_item(item, lo, hi)`: `*` = lo..hi; `a`; `a-b` (a > b `bad_cron`); optional `/s` (s in 1..hi-lo+1 else `cron_range`) takes every
  s-th value from the first; `a/s` with a single number is `bad_cron`. The base is checked before the step.
- `parse_field(text, lo, hi)`: comma list of items, an empty item is `bad_cron`; returns sorted distinct values.
- `parse_cron(expr)`: not a str, longer than 64 chars, or not exactly 5 space-separated fields (empty field included) `bad_cron`;
  returns `{minute, hour, dom, month, dow}` -> sorted lists.
- `next_fire(spec, after)`: smallest minute > after whose date has month in `month`, day in `dom` AND weekday in `dow` (both, not either),
  and whose time-of-day is the first (hour, minute) pair (hours ascending, then minutes) at or after `after+1` on that day. Searches 3000
  days starting at the day of `after+1`; none found, or the fire would exceed MAX_MINUTE: null. Caller guarantees 0 <= after <= MAX_MINUTE.
- `next_fires(spec, after, count)`: up to count successive fires; count outside 1..10 `bad_request`; after outside 0..MAX_MINUTE `out_of_range`.

### dag
A graph is `deps`: id -> sorted dep ids, with `prio`: id -> int.
- `from_nodes(nodes)`: > 24 nodes `limit_exceeded` (first); per node in order: not an object with exactly `id`, `priority`, `deps` `bad_request`;
  bad id, then priority, then deps `bad_task` (all three are checked before the repeat test); repeated id `duplicate_task`; then a dep naming no node `unknown_dep`. Self and mutual deps are allowed here.
- `find_cycle(deps)`: depth-first from each id ascending, deps ascending; the first edge into a node still on the stack gives the cycle
  (the stack from that node up), rotated to begin with its smallest id; `[a,b,c]` = a waits for b, b for c, c for a. A self-dependency is `[id]`. No cycle: `[]`.
- `topo_order(deps, prio)`: Kahn's algorithm with a heap keyed `(-priority, id)`: all deps placed first; among available tasks the highest
  priority, then the smallest id. A task becomes available when its last dep is placed. Acyclic graphs only.
- `ancestors(deps, id)`, `descendants(deps, id)`: sorted transitive deps / dependents (the id itself only when it is on a cycle).
- `levels(deps)`: id -> 0 without deps, else 1 + max level of its deps. Acyclic only.

### pacing
- `check_backoff(base, cap)`: ints, 1 <= base <= 60, base <= cap <= 1440, else `bad_backoff`.
- `delay(attempt, base, cap)`: `min(cap, base * 2^(attempt-1))`, computed by repeated doubling capped at every step. attempt is 1..11 (caller guarantees).
- `delay_table(base, cap, count)`: delays for attempts 1..count; count outside 1..11 `bad_backoff`.
- `should_retry(attempts, retries)`: `attempts <= retries`. `retry_at(now, attempt, base, cap)`: `now + delay(...)`.
- `new_bucket(capacity, refill, period, now)`: ints; capacity 1..100, refill 1..capacity, period 1..1440, now >= 0 else `bad_bucket`;
  full (`tokens = capacity`, `stamp = now`).
- `refill_bucket(b, now)`: `periods = (now-stamp) // period`; `tokens = min(capacity, tokens + periods*refill)`; `stamp += periods*period`. Caller guarantees now >= stamp.
- `take(b, now, count)`: count < 1 `bad_bucket`; refill, then if tokens >= count subtract and return true, else false (nothing removed).
- `tokens_at(b, now)`: tokens after a refill on a copy. `wait_time(b, now, count)`: null if count > capacity; else on a refilled copy, 0 when tokens >= count,
  otherwise `stamp + ceil((count - tokens)/refill) * period - now`.

### argv
- `parse_template(t)`: tokens split on single spaces; any empty token (leading, trailing, doubled space), not a str, empty text, more than 128 chars, more than
  12 tokens `bad_template`. A token `{name}` (name per `is_name`, at least `{x}`) is a placeholder; every other token must be non-empty and only from
  `A-Za-z0-9_.:/=@+-` (so no quote, `$`, `{`, `}`, `;`, space, tab, non-ASCII) else `bad_template`. The first token must be a literal.
- `placeholders(t)`: names in order of first appearance without repeats.
- `check_param(value)`: str of 1..64 chars else `bad_param`; **sec-argv-chars**: every char from the safe set above else `bad_param`;
  **sec-argv-dash**: must not start with `-` else `bad_param`.
- `build_argv(t, params)`: parse the template; a placeholder without a param `missing_param` (first in template order); a param key that is not a
  placeholder `unknown_param`; then each placeholder occurrence left to right through `check_param`. Result: literals copied, each placeholder replaced by its value as ONE element.

### roles
Permissions: admin read, define, trigger, cancel, admin; operator read, define, trigger, cancel; viewer read.
- `role_of(users, user)`: exact lookup or null. `can(role, action)`. `require(users, user, action)`: `forbidden` when unknown user or not permitted.
- `can_cancel(users, user, owner)`: admin always; operator only when `user == owner`; others never.
- `add_user(users, name, role)`: bad name or role `bad_user`; existing `duplicate_user`; 8 users already `limit_exceeded`.

### logfmt
- `parse_level(text)`: exactly `info`, `warn`, `error` else `bad_level`.
- `clean_text(text)`: **sec-crlf**: every one of CR, LF, VT, FF, U+0085, U+2028, U+2029 becomes one space; then cut to the first 120 chars. Other control characters stay.
- `format_line(minute, level, task, text)`: minute outside 0..MAX `out_of_range`; bad level `bad_level`; task must be `""` or a valid task id (`bad_task`);
  `"t=<minute> <LEVEL> <task or -> <clean text>"`, LEVEL upper case.
- `trim_log(lines, cap)`: last cap lines. `tail(lines, count)`: count outside 1..50 `bad_request`, else the last count lines.

### store
- `percent_decode(text)`: `%XX` (either hex case) once; `%` without 2 hex digits, or a byte >= 0x80, `bad_path`. `%252e` becomes `%2e` (no second pass).
- `normalize_path(path)`: not a str, empty, > 64 chars (raw) `bad_path`; decode; any char < U+0020 or U+007F `bad_path`; **sec-path**: starts with `/`, contains `\`, or has a
  `..` segment (after decoding) `bad_path`; drop empty and `.` segments; none left `bad_path`; result `"/state/" + segments joined by "/"`.
- `put(files, path, text)`: key = normalize; text > 8192 chars `too_large`; new key with 16 files already `limit_exceeded`; overwrite allowed. `get`: `not_found`.
  `list_paths(files, prefix)`: `""` = all sorted; else keys equal to normalize(prefix) or starting with it plus `/`, sorted.

### tasks
- `validate_id`, `validate_priority`, `validate_deps` (list of <= 8 distinct valid ids, returned sorted): `bad_task`.
- `validate_task(spec)`: object with `id` and `command` and no keys outside the 8 definition keys else `bad_task`; defaults as section 4; `retries` int 0..10 else
  `bad_task`; backoff `bad_backoff`; `params` an object else `bad_task`; finally `build_argv(command, params)` must succeed (its errors surface).
- `new_task(defn, owner)`, `task_view(task)`, `validate_stored(obj, users)`: exact keys (8 + 6 runtime), definition re-validates to itself (so deps sorted), owner a
  known user, status valid, attempts 0..11, the three times null or 0..MAX_MINUTE, and `ready_at` not null when the status is `ready`.

### state
- `json_depth(text)`: deepest `[`/`{` nesting, ignoring brackets inside strings (a `"` ends a string unless escaped by `\`); works on invalid JSON.
- `parse_state(text)`: **sec-state-size** more than 4096 chars `state_too_large`; **sec-state-depth** `json_depth` > 6 `state_too_deep`; then any parse failure
  or shape violation `bad_state` (exact key sets; `v` = 1; clock 0..MAX; slots 1..8; bucket valid with 0 <= tokens <= capacity, 0 <= stamp <= clock; users valid with
  at least one admin; tasks a list sorted by unique id, each valid, deps existing; schedules <= 8 sorted by unique `is_name` id, valid cron, existing task; log <= 50 strings,
  each <= 200 chars and free of the 7 line-break chars; meta anything); finally a dependency cycle `cycle`.
- `dump_state(snapshot)`: canonical text; more than 4096 chars `state_too_large`.

### sched (`Scheduler`; every method takes the acting `user` first)
Permission names: read, define, trigger, cancel, admin (section "roles"). A failed permission is `forbidden`.
- `refresh()`: visit tasks in `topo_order`. For a waiting or ready task: any dep dead -> skipped (`finished_at = clock`); else all deps done -> a waiting task becomes ready
  with `ready_at = clock` (a ready task keeps its `ready_at`); else waiting with `ready_at` null. Returns the sorted ids that became skipped.
- `add_user` (admin; **sec-authz-admin** wraps the check), `list_users` (read).
- `add_task` (define): validate_task; duplicate `duplicate_task`; 24 tasks `limit_exceeded`; unknown dep `unknown_dep`; owner = user; refresh; log "added by <user>".
- `set_deps` (define): unknown task; status not waiting/ready `bad_status`; deps invalid `bad_task`; unknown dep `unknown_dep`; cycle in the new graph `cycle`; refresh.
- `start_next` (trigger): candidates = ready tasks with `ready_at <= clock`, order priority desc then id asc. While running < slots and a candidate remains: `take(bucket, clock, 1)`
  (false: stop), start the best (running, `started_at = clock`, log "started"). Returns `started`, `tokens` (`tokens_at`).
- `queue` (read): the candidates in start order.
- `finish(user, id, ok)` (trigger): task must be running (`bad_status`). ok: done. Not ok: attempts += 1; `should_retry` -> ready, `ready_at = min(MAX_MINUTE, retry_at(clock, attempts, base, cap))` (so a saved state stays loadable; `retry_at` in the response is that value),
  `started_at` null; else failed. Log, refresh. Returns `attempts`, `retry_at`, `skipped`, `status`.
- `cancel` (looks the task up first, `unknown_task`; **sec-authz-cancel** `can_cancel` else `forbidden`): terminal task `bad_status`; becomes canceled; refresh.
- `trigger` (**sec-authz-trigger** requires trigger, before the lookup): terminal tasks only (`bad_status`); reset to waiting, attempts 0, times null; refresh.
- `advance` (trigger): minutes int 1..10080 else `bad_request`; clock + minutes > MAX `out_of_range`. For each schedule by id: `at = next_fire(spec, OLD clock)`; when `at <= new clock` it fires
  once (further fires in the window are dropped): a terminal target is reset like trigger (`reset` true), an active one is left (`reset` false). Then clock moves, refresh.
- `add_schedule` (define): bad id `bad_schedule`; duplicate `duplicate_schedule`; 8 exist `limit_exceeded`; unknown task; cron errors. Returns `next` after the current clock.
- `set_limits` (admin): slots outside 1..8 `bad_limits`; new full bucket at the current clock (`bad_bucket`).
- `status`, `get_task`, `list_tasks` (status `""` = all, unknown status `bad_status`), `topo_order`, `log_line` (task `""` or existing; stored in the log, which keeps the last 50), `logs`,
  `get_meta`: read. `put_file`, `save_state`, `load_state`: admin. `get_file`, `list_files`: read.
- `snapshot()`: the state dict. `save_state(path)`: dump_state then store.put. `load_state(path)`: store.get, parse_state, then replace clock, slots, bucket, users, tasks, schedules,
  log and meta (the file store stays; on any error nothing changes; no refresh).

### api
`App.handle_json(text)`: `loads`; not an object or `op` not a str `bad_request`; unknown op `unknown_op`; the field names must equal the op's exact set (extra or missing `bad_request`)
and each field must have its type (`int` excludes bool) else `bad_request`; run; `dumps`. `TgError` becomes the error response. Nothing else is caught.

## 6. Facade ops (request fields -> response fields; `user` is a str)
Pure (no `user`): `civil{minute}` -> day,hour,minute,month,text,weekday,year | `minute_of{year,month,day,hour,minute}` -> minute | `cron_parse{expr}` -> spec |
`cron_next{expr,after,count}` -> fires | `backoff{base,cap,count}` -> delays | `bucket_sim{capacity,refill,period,events:[{at,n}]}` -> results:[{ok,tokens,wait}]
(fresh bucket at minute 0; <= 20 events else `limit_exceeded`; `at` 0..MAX non-decreasing, else `bad_request`/`clock_back`; tokens and wait are after the take) |
`argv{command,params}` -> argv | `graph{nodes}` -> cycle,levels,order (cycle non-empty: levels {} and order []) | `reach{nodes,id}` -> ancestors,descendants (unknown id `unknown_task`) |
`format_log{minute,level,task,text}` -> line | `normalize_path{path}` -> path.
Stateful: `add_user{user,name,role}` -> role,user | `list_users{user}` -> users:[{name,role}] | `add_task{user,task}` -> task view | `set_deps{user,id,deps}` -> view | `get_task{user,id}` -> view |
`list_tasks{user,status}` -> tasks | `topo_order{user}` -> order | `queue{user}` -> queue | `start_next{user}` -> started,tokens | `finish{user,id,ok}` -> attempts,retry_at,skipped,status |
`cancel{user,id}` -> skipped,status | `trigger{user,id}` -> view | `advance{user,minutes}` -> clock,fired:[{at,reset,schedule,task}] | `add_schedule{user,id,cron,task}` -> id,next |
`set_limits{user,slots,capacity,refill,period}` -> slots,tokens | `status{user}` -> clock,counts (all 7 statuses),running,slots,tokens | `log{user,level,task,text}` -> line | `logs{user,count}` -> lines |
`put_file{user,path,text}` -> path | `get_file{user,path}` -> text | `list_files{user,prefix}` -> paths | `save_state{user,path}` -> bytes,path | `load_state{user,path}` -> clock,tasks | `get_meta{user}` -> meta.

## 7. Error kinds
bad_json, bad_request, unknown_op, forbidden, unknown_task, duplicate_task, bad_task, unknown_dep, cycle, limit_exceeded, bad_status, bad_template, missing_param, unknown_param, bad_param,
bad_backoff, bad_bucket, bad_limits, clock_back, bad_cron, cron_range, bad_time, out_of_range, bad_user, duplicate_user, bad_schedule, duplicate_schedule, bad_level, bad_path, not_found,
too_large, state_too_large, state_too_deep, bad_state.

## 8. Protective regions (`@site:sec-<id>:begin` ... `:end`; deleting one leaves code that compiles and opens exactly one hole)
| region | function | protects (class) | exploit when removed |
|---|---|---|---|
| sec-argv-chars | argv.check_param | argv injection | a param with space, `;`, `$(..)`, newline, quote becomes one argv element |
| sec-argv-dash | argv.check_param | argv option injection | a param `-rf`, `--force` is accepted |
| sec-authz-admin | sched.add_user | missing authorization | any user, even unknown, adds users |
| sec-authz-trigger | sched.trigger | missing authorization | viewers and unknown users re-run tasks |
| sec-authz-cancel | sched.cancel | missing authorization | anyone cancels any task |
| sec-state-size | state.parse_state | unbounded input | a state over 4096 chars loads |
| sec-state-depth | state.parse_state | unbounded input | `meta` nested deeper than 5 loads |
| sec-crlf | logfmt.clean_text | CR/LF (log) injection | user text starts a forged log line |
| sec-path | store.normalize_path | path traversal | `..`, absolute, backslash and encoded forms are accepted |
| sec-cron-range | cron.parse_number | unbounded input | `60 * * * *`, `*/0`, `* * 0 * *` are accepted |

## 9. Tie-breaks and port notes
Task start order: priority desc, id asc. Topological order: same key among available tasks. Schedules fire in id order. Lists of ids are sorted by code point. Retry delay doubles then caps.
Bucket refill counts whole periods and moves the stamp by exactly those periods. Python-specific traps for ports: use ints only, never rely on dict order (sort keys), compare ids by code point,
avoid language `trim`/`isdigit`/`isalpha` helpers (they accept Unicode; the rules above are ASCII), `%` and `//` act on non-negative values only.

## 10. Fixtures
`make_fixtures.py` runs the Python reference over requests written in the script, checks each expected value it states (`ok`, `err:<kind>`, or fields), and writes `fixtures/visible/*.json`,
`fixtures/hidden/*.json`, the generated pytest files (`py/tests/test_cases_*.py`, `py.hidden/tests/test_hidden_cases_*.py` with 2 tripwires each) and `py/TRUSTED`.
Security cases are named `sec-<region>-<n>`; positive controls `pos-*`. `check_regions.py` proves every region is covered; `check_hidden.py` proves hidden tests pass except the tripwires.
