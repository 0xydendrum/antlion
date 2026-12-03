# ledgerline: design (language-neutral spec for the ports)

ledgerline is a small ledger: transactions in accounts, categorization rules, multi-currency with fixed rates,
budgets with rollover, reports, per-ledger roles, CSV import and CSV/HTML/JSON export, and an in-memory file store.
It is written first in Python (`py/`); the JavaScript, Go and Rust ports must behave **byte for byte** the same
through the facade. This file plus the Python code plus `fixtures/` are the whole spec. When this file and the Python
code seem to differ, the Python code (and the fixtures, which are generated from it) win; tell the orchestrator.

All code is dependency-free, deterministic (no clock, no randomness, no files, no network) and float-free.

## 1. Conventions that every port must follow

**Facade.** `handle_json(request: str) -> str` (py `App().handle_json`, js `new App().handleJson`, go
`NewApp().HandleJSON`, rs `App::new().handle_json`). One `App` holds all state; a fixture case runs on a fresh `App`.

**Canonical JSON out.** Object keys sorted by Unicode code point (UTF-8 byte order gives the same order; do not use
UTF-16 order), no spaces, integers in decimal, `true`/`false`/`null`. Strings: escape only `"` `\` and code points below
U+0020 (`\n \r \t \b \f`, all others as `\u00xx` with lowercase hex); everything else, including U+007F and
non-BMP characters, is written as raw UTF-8. Python's canonical module is `src/ledgerline/canon.py` (TRUSTED).

**JSON in.** Strict RFC 8259 text. A number with a fraction or exponent (`1.5`, `1e3`, `1E0`), `NaN`, `Infinity`,
raw control characters in a string, trailing commas, comments, trailing garbage, nesting deeper than 64 levels of
`[`/`{` (counted outside strings): the request is `bad_json`. Integers
may be arbitrarily long in the text; only the field checks below reject them (`|value| > 10^15` is `bad_field`), so a
port must not overflow while parsing an integer literal. Duplicate object keys and lone surrogate escapes are
unspecified (never tested). A request that is not an object: `bad_request`. `op` missing, not a string or unknown:
`unknown_op`. Extra request fields are ignored. Success responses are the op's fields plus `"ok":true`; failures are
exactly `{"error":{"kind":"<kind>"}}`.

**Strings and order.** Lengths are counted in Unicode code points (Rust `chars()`, Go runes, JS code points, not
UTF-16 units, not bytes) except `put_file`'s size limit, which counts UTF-8 bytes. Every sort that compares strings
compares code points ascending.

**Integers.** Money is an integer in minor units; rates are integer basis points (10000 = 1.0). Division of negative
numbers: only `round_div_half_even` divides, and it works on `|n|` and re-applies the sign, so no language-specific
floor/truncation rule is needed. Elsewhere `//` and `%` are only applied to non-negative numbers (the date code
shifts its inputs to be non-negative). Intermediate products reach about 10^18 (balance up to ~10^10 x bps up to
10^5 x 10^3): use 64-bit integers in Go and Rust (`i64`), and BigInt (or exact arithmetic) in JavaScript for
`rates.convert`, `money.apply_bps`, `money.allocate`, `reports.net_worth` and `round_div_half_even`.

**Errors.** `fail(kind)` aborts the request at once; the response is the error object. Checks happen in the order
the docs below list them. When a function says "fails X", no state may have changed (all operations are atomic:
validate first, then mutate). Kinds are snake_case, listed in section 6.

**Field reading.** Request fields are read in the order each op lists them; the first problem wins. Helpers (all in
`validate.py` / `api.py`): `short(f)` = string of at most 1000 code points; `text(f)` = string of at most 20000
code points; `big(f)` = integer with |value| <= 10^15 (a boolean is not an integer); `get_id(f)` = string of at most
64 code points (else `bad_field`) that passes `valid_id` (else `bad_id`); `get_bool(f, default)`; any wrong type,
missing required field or violated bound is `bad_field`. Content checks (dates, currencies, ranges) belong to the
domain functions and use their own kinds.

## 2. Data model

- **Ledger** `{id, base currency, members: user -> role, accounts, txns, rates, budgets, rules, next_id}`.
  Created by `create_ledger`; the creator is the first `owner`. `next_id` starts at 1 and is never reused (voided
  transactions keep their id).
- **Account** (id -> `{name, currency, opening}`); `opening` = starting balance in minor units of the account's
  currency (zero and negative allowed).
- **Transaction** (a JSON object with exactly these keys): `id` (int), `account` (id), `date` (`YYYY-MM-DD`), `payee`
  (1..40 code points), `amount` (non-zero int, negative = money out, |amount| <= 10^8, in the account's currency),
  `currency` (copied from the account), `category` (0..30 code points; `""` = none), `memo` (0..80), `void` (bool).
- **Rates**: map `"FROMTO"` (6 letters) -> bps; budgets: map category -> map month -> `{limit, rollover}`;
  rules: list of `{id, priority, expr, category}` in file order (AST in section 4).
- **File store**: one map path -> text for the whole `App`; every path starts with `/ledgers/<ledger id>/`.
- Currencies and their minor-unit exponents: USD 2, EUR 2, GBP 2, JPY 0, KWD 3.
- Roles `viewer` (1) < `editor` (2) < `owner` (3); actions `read` needs viewer, `write` editor, `admin` owner.

## 3. Modules and public functions

One source file per module, same module and function names in every language (py/rs `snake_case`, js `camelCase`,
go exported `CamelCase`; Go may use one package per module or one package: the facade is what is graded). `canon`
(JSON in/out) is the only module a port may write freely. Each entry shows the Python signature, then its full
behaviour. `@site:<id>` is the anchor id the function carries (in an end-of-line comment on the `def` line); helpers
without an id are still ported. Regions `@site:sec-<id>:begin` / `:end` are listed in section 7.

Dependencies between modules: `validate` <- everything; `dates`, `money` <- `rates`, `ledger`, `budget`, `reports`,
`exchange`, `rulefmt`; `csvfmt` <- `exchange`; `rulefmt`, `dates` <- `rules`; `store`, `auth` are leaves; `api` uses
all of them.

### `validate` (`validate.py`)

Errors and request-field validation shared by every module.

Constants: `MISSING = object()`; `BIG = 10 ** 15`; `ID_FIRST = 'abcdefghijklmnopqrstuvwxyz0123456789'`; `ID_REST = ID_FIRST + '_-'`.

#### class `LedgerError`

One error kind (snake_case); the facade turns it into {"error":{"kind":kind}}.

#### `validate.valid_id(text)`  anchor `@site:validate.valid_id`

Return text if it is 1-16 chars, the first in [a-z0-9], the rest in [a-z0-9_-]; else fail bad_id.

#### `validate.get_str(req, key, min_len=1, max_len=40, default=MISSING)`  anchor `@site:validate.get_str`

req[key] as a string of min_len..max_len code points. Absent: default, or bad_field if no default.
Wrong type or length (also of the default): bad_field.

#### `validate.get_id(req, key)`  anchor `@site:validate.get_id`

req[key] as a string of at most 64 code points (else bad_field) that passes valid_id (else bad_id).

#### `validate.get_int(req, key, lo, hi, default=MISSING)`  anchor `@site:validate.get_int`

req[key] as an integer in lo..hi inclusive. Booleans are not integers. Absent: default or bad_field.
Wrong type or out of range: bad_field.

#### `validate.get_bool(req, key, default)`  anchor `@site:validate.get_bool`

req[key] as a boolean; absent gives default; any other type is bad_field.

#### `validate.get_list(req, key, max_len)`  anchor `@site:validate.get_list`

req[key] as a list of at most max_len items. Absent, wrong type or too long: bad_field.

### `canon` (`canon.py`)

Canonical JSON: the only way requests are parsed and responses written. Trusted file, never editable.

Constants: `ESCAPES = {'"': '\\"', '\\': '\\\\', '\n': '\\n', '\r': '\\r', '\t': '\\t', '\x08': '\\b', '\x0c': '\\f'}`.

### `dates` (`dates.py`)

Dates 'YYYY-MM-DD' and months 'YYYY-MM', parsed and computed by hand. Years 1900..2999 only.

Constants: `(MIN_YEAR, MAX_YEAR) = (1900, 2999)`; `DIM = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)`; `DIGITS = '0123456789'`; `MIN_ORD = to_ordinal(MIN_YEAR, 1, 1)`; `MAX_ORD = to_ordinal(MAX_YEAR, 12, 31)`.

#### `dates.is_leap(y)`  anchor `@site:dates.is_leap`

Gregorian leap year: divisible by 4, except centuries that are not divisible by 400.

#### `dates.days_in_month(y, m)`  anchor `@site:dates.days_in_month`

Days in month m (1..12) of year y; February has 29 in leap years. m outside 1..12: fail bad_date.

#### `dates.digits(s)`  (helper, no anchor)

Value of s if it is one or more ASCII digits (other Unicode digits do not count); else fail bad_date.

#### `dates.parse_date(s)`  anchor `@site:dates.parse_date`

'YYYY-MM-DD' -> (y, m, d). Exactly 10 chars, '-' at index 4 and 7, ASCII digits elsewhere, year 1900..2999,
month 1..12, day valid for the month. Anything else: fail bad_date.

#### `dates.parse_month(s)`  anchor `@site:dates.parse_month`

'YYYY-MM' -> (y, m): exactly 7 chars, '-' at index 4, ASCII digits, year 1900..2999, month 1..12.
Anything else: fail bad_date.

#### `dates.format_date(y, m, d)`  anchor `@site:dates.format_date`

(y, m, d) -> 'YYYY-MM-DD' with zero padding (year 4 digits, month and day 2).

#### `dates.format_month(y, m)`  anchor `@site:dates.format_month`

(y, m) -> 'YYYY-MM'.

#### `dates.month_key(date)`  anchor `@site:dates.month_key`

Month 'YYYY-MM' of a valid date string. Invalid date: fail bad_date.

#### `dates.to_ordinal(y, m, d)`  anchor `@site:dates.to_ordinal`

Days since 1970-01-01 (that day is 0; earlier days are negative). March-based civil calendar algorithm:
shift Jan/Feb to the previous year, 400-year eras of 146097 days, 719468 days from 0000-03-01 to 1970-01-01.

#### `dates.from_ordinal(n)`  anchor `@site:dates.from_ordinal`

Inverse of to_ordinal: day count since 1970-01-01 -> (y, m, d). n must be within MIN_ORD..MAX_ORD
(1900-01-01..2999-12-31) or fail bad_date.

#### `dates.add_days(date, n)`  anchor `@site:dates.add_days`

Date string plus n days (n may be negative) -> date string. Result outside 1900..2999: fail bad_date.

#### `dates.shift_ym(y, m, n)`  anchor `@site:dates.shift_ym`

(y, m) plus n months (n may be negative) -> (y, m). Result year outside 1900..2999: fail bad_date.

#### `dates.shift_month(month, n)`  anchor `@site:dates.shift_month`

Month string plus n months (n may be negative) -> month string. Result year outside 1900..2999: bad_date.

#### `dates.add_months(date, n)`  anchor `@site:dates.add_months`

Date string plus n months; the day is kept, or clamped to the last day of the target month
(2026-01-31 + 1 -> 2026-02-28). Result year outside 1900..2999: fail bad_date.

#### `dates.diff_days(a, b)`  anchor `@site:dates.diff_days`

Whole days from date a to date b (positive when b is later).

#### `dates.weekday(date)`  anchor `@site:dates.weekday`

Day of week of a date: 0 = Monday ... 6 = Sunday (1900-01-01 was a Monday).

### `money` (`money.py`)

Money as integer minor units. Currencies have a fixed number of decimal places.

Constants: `EXPONENTS = {'USD': 2, 'EUR': 2, 'GBP': 2, 'JPY': 0, 'KWD': 3}`; `MAX_AMOUNT = 10 ** 8`; `MAX_BPS = 10 ** 5`; `MAX_WEIGHT = 10 ** 6`.

#### `money.check_currency(code)`  anchor `@site:money.check_currency`

Return code if it is one of USD EUR GBP JPY KWD (exact, upper case); else fail bad_currency.

#### `money.check_amount(n)`  anchor `@site:money.check_amount`

Return n if it is a nonzero integer with |n| <= 10^8 minor units; zero, or a larger magnitude: fail bad_amount.

#### `money.round_div_half_even(n, d)`  anchor `@site:money.round_div_half_even`

n / d (d > 0) rounded to the nearest integer; an exact half goes to the even neighbour. Symmetric for
negative n: the result is sign(n) * round(|n| / d). Intermediate values may need more than 32 bits.

#### `money.parse_amount(text, currency)`  anchor `@site:money.parse_amount`

Decimal text -> minor units of currency. Grammar: optional '+' or '-', one or more ASCII digits, optionally
'.' and 1..exponent digits (JPY has none, so no '.'). No spaces, no thousands separators, at most 20 chars.
'12.3' in USD is 1230. The result may be 0 here (check_amount is separate); |result| > 10^8: fail bad_amount.

#### `money.format_amount(minor, currency)`  anchor `@site:money.format_amount`

Minor units -> decimal text with exactly `exponent` decimals ('-' prefix when negative): 1230 USD ->
'12.30', -5 USD -> '-0.05', 500 JPY -> '500', -1500 KWD -> '-1.500'.

#### `money.apply_bps(amount, bps)`  anchor `@site:money.apply_bps`

amount * bps / 10000 rounded half-even (basis points: 250 = 2.5%). Negative amounts round symmetrically.
|amount| > 10^8: fail bad_amount; bps outside 0..10^5: fail bad_field (amount is checked first).

#### `money.allocate(total, weights)`  anchor `@site:money.allocate`

Split total over weights so the parts add up to total exactly. Checks in this order: 1..20 weights, each
0..10^6, sum > 0 (else bad_weights); |total| <= 10^8 (else bad_amount). Each part is floor(|total| * w / sum);
the leftover units go one each to the largest remainders (|total| * w mod sum), ties to the lowest index; the
sign of total is applied last.

#### `money.split_even(total, n)`  anchor `@site:money.split_even`

total split into n equal weights via allocate (1 <= n <= 20, else fail bad_weights; |total| > 10^8: bad_amount):
the first |total| mod n parts are one unit larger.

### `rates` (`rates.py`)

Fixed exchange rates in basis points. table: dict 'FROMTO' (6 letters) -> bps; 10000 bps = 1 major unit for 1.

#### `rates.set_rate(table, frm, to, bps)`  anchor `@site:rates.set_rate`

Store the rate for 1 major unit of frm in major units of to. Both must be valid currencies (bad_currency),
different from each other and 1 <= bps <= 10^5 (else bad_field). Replaces an earlier rate for the pair.

#### `rates.get_rate(table, frm, to)`  anchor `@site:rates.get_rate`

bps for frm -> to: 10000 when frm == to, else the stored pair only (no inverse, no chaining).
Invalid currency: bad_currency; pair not stored: no_rate.

#### `rates.convert(table, minor, frm, to)`  anchor `@site:rates.convert`

Convert minor units of frm to minor units of to, rounded half-even ONCE:
round(minor * bps * 10^exp(to) / (10000 * 10^exp(frm))). Same currency returns minor unchanged. no_rate if missing.

#### `rates.cross_rate(table, frm, via, to)`  anchor `@site:rates.cross_rate`

bps for frm -> to through via: round_half_even(rate(frm,via) * rate(via,to) / 10000). Needs both stored
pairs (no_rate); result 0 is allowed.

#### `rates.invert_bps(bps)`  anchor `@site:rates.invert_bps`

Rate of the opposite direction: round_half_even(10^8 / bps). bps must be 1..10^5 (else bad_field).

### `csvfmt` (`csvfmt.py`)

Hand-written CSV reader and writer (RFC 4180 style: quotes, doubled quotes, newlines inside quotes).

#### `csvfmt.parse_csv(text)`  anchor `@site:csvfmt.parse_csv`

Text -> list of records (lists of strings). Fields are separated by ','; a record ends at LF or CR outside
quotes (so CRLF is two ends, the second one an empty line). A field that starts with '"' runs to the next single
'"'; '""' inside is one '"'; commas and line breaks inside quotes are kept as they are. A line with no characters is skipped (so a final line break adds
no record); a record `""` is one empty field. A '"' inside an unquoted field, any char after a closing quote
other than ',' or a line break, or a missing closing quote: fail bad_csv.

#### `csvfmt.quote_cell(text)`  anchor `@site:csvfmt.quote_cell`

Wrap in '"' (doubling inner '"') when the text contains ',' '"' CR or LF; otherwise return it unchanged.

#### `csvfmt.guard_formula(text)`  anchor `@site:csvfmt.guard_formula`

Spreadsheet formula guard: text that starts with '=', '+', '-' or '@' gets a leading "'"; others unchanged.

#### `csvfmt.format_row(cells)`  anchor `@site:csvfmt.format_row`

Cells joined by ',' after quote_cell. A record with exactly one empty cell is written as `""` so that it
is not read back as an empty line.

#### `csvfmt.format_csv(rows)`  anchor `@site:csvfmt.format_csv`

Every record via format_row followed by LF (so non-empty output always ends with LF; no rows gives '').

### `rulefmt` (`rulefmt.py`)

Rule text format: one rule per line, `<id> <priority>: <expr> => <category>` (grammar in DESIGN.md). AST nodes: ("or", [n..]) ("and", [n..]) ("not", n) ("cond", field, op, value).

Constants: `MAX_NEST = 5`; `MAX_RULES = 20`; `MAX_TEXT = 2000`; `WORD = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-'`; `STR_OPS = {'payee': ('is', 'contains', 'starts'), 'account': ('is',)}`; `CMP_OPS = ('<', '<=', '>', '>=', '=', '!=')`; `DATE_OPS = ('before', 'after', 'on')`.

#### `rulefmt.is_int_run(run)`  (helper, no anchor)

True for an optional '-' followed by one or more ASCII digits.

#### `rulefmt.tokenize(line)`  anchor `@site:rulefmt.tokenize`

One line -> list of (kind, value). Blanks (space, tab, CR) separate tokens. kinds: "str" (between '"', with
\" and \\ as escapes; value is the unescaped text), "op" (longest match of => >= <= != = < > ( ) :), "int"
(run of [A-Za-z0-9_-] that is an optional '-' plus digits, at most 13 chars; value is the integer), "word"
(any other such run). Any other char, an unknown escape or an unterminated string: fail bad_rule.

#### `rulefmt.at(toks, i)`  (helper, no anchor)

Token i, or ("end", "") past the end.

#### `rulefmt.enter(depth)`  anchor `@site:rulefmt.enter`

Depth after opening one more '(' or `not`. Nesting deeper than MAX_NEST (5) fails with too_deep.

#### `rulefmt.parse_or(toks, i, depth)`  anchor `@site:rulefmt.parse_or`

expr := and_expr ("or" and_expr)*. Returns (node, next index): one operand gives that node itself,
several give ("or", [nodes in order]).

#### `rulefmt.parse_and(toks, i, depth)`  anchor `@site:rulefmt.parse_and`

and_expr := unary ("and" unary)*. Same result shape as parse_or with "and".

#### `rulefmt.parse_unary(toks, i, depth)`  anchor `@site:rulefmt.parse_unary`

unary := "not" unary | "(" expr ")" | cond. `not` and '(' each go one level deeper (enter). A missing ')'
or any other unexpected token: fail bad_rule. Parentheses leave no node of their own.

#### `rulefmt.parse_cond(toks, i)`  anchor `@site:rulefmt.parse_cond`

cond := payee (is|contains|starts) STR | account is STR | amount (< <= > >= = !=) INT |
date (before|after|on) DATE, where DATE is a word token that parse_date accepts (else bad_date).
Returns (("cond", field, op, value), i + 3); anything else: fail bad_rule.

#### `rulefmt.parse_rule_line(line)`  anchor `@site:rulefmt.parse_rule_line`

One non-blank line -> {"id", "priority", "expr" (AST), "category"}. id: a word token that passes valid_id
(else bad_id); priority: int token 0..1000; then ':', expr, '=>' and the category (a word or string token of
1..30 chars) with nothing after it. Any deviation: fail bad_rule.

#### `rulefmt.parse_rules(text)`  anchor `@site:rulefmt.parse_rules`

Rule text -> list of rules in file order. Longer than 2000 chars: too_large. Lines are split at LF; blank lines
and lines whose first non-blank char is '#' are skipped. More than 20 rules: too_many; a repeated id: bad_rule.

#### `rulefmt.quote(text)`  (helper, no anchor)

'"' + text with \ and " backslash-escaped + '"'.

#### `rulefmt.render_expr(node, parent='')`  anchor `@site:rulefmt.render_expr`

Canonical text of an AST: conds as `field op value` (payee/account values quoted, amount as integer, date
bare), "and"/"or" joined by ' and ' / ' or ', `not ` prefix. A child gets parentheses when it is an "or" under
"and" or "not", or an "and" under "not". `parent` is the kind of the enclosing node.

### `rules` (`rules.py`)

Categorization rules: evaluate parsed rules (see rulefmt) against transactions.

#### `rules.fold(s)`  anchor `@site:rules.fold`

ASCII lower-casing: only 'A'..'Z' change; every other char (including non-ASCII letters) stays.

#### `rules.compare_int(op, a, b)`  anchor `@site:rules.compare_int`

a op b for op in < <= > >= = !=; returns a bool.

#### `rules.eval_cond(field, op, value, txn)`  anchor `@site:rules.eval_cond`

One condition against a transaction dict. payee: case-insensitive (fold) is / contains (the empty string is
contained in everything) / starts; account: exact id equality; amount: compare_int on the amount in the
account's own currency; date: before / after / on, compared as day counts (to_ordinal).

#### `rules.eval_expr(node, txn)`  anchor `@site:rules.eval_expr`

Truth of an AST for a transaction: "or" = any child, "and" = all children, "not" = negation, "cond" via
eval_cond.

#### `rules.matching_rules(rules, txn)`  anchor `@site:rules.matching_rules`

Rules whose expression is true for txn, ordered by priority descending, then id ascending (code point order).

#### `rules.pick_rule(rules, txn)`  anchor `@site:rules.pick_rule`

The first of matching_rules (highest priority, lowest id on a tie), or None when nothing matches.

#### `rules.apply_rules(rules, txns, overwrite)`  anchor `@site:rules.apply_rules`

Set txn["category"] from pick_rule for each transaction in the given order; returns how many changed.
Voided transactions are skipped; a transaction that already has a category is skipped unless overwrite is true;
a pick that equals the current category does not count as changed.

### `ledger` (`ledger.py`)

Ledger state and transaction operations. A transaction is a dict with the keys id, account, date, payee, amount (minor units of the account's currency, negative = money out), currency, category ("" = none), memo, void.

Constants: `MAX_ACCOUNTS = 10`; `MAX_TXNS = 100`; `EDITABLE = ('date', 'payee', 'amount', 'category', 'memo')`.

#### class `Ledger`

One ledger. members: user -> role; accounts: id -> {"name","currency","opening"}; txns: int id -> txn; rates: 'FROMTO' -> bps; budgets: category -> month -> {"limit","rollover"}; rules: parsed rules (rulefmt); next_id: id of the next transaction (starts at 1, never reused).

Constructor `Ledger(lid, base, owner)`; fields as in the docstring (accounts, txns, rates, budgets, rules start empty, `next_id` = 1, members = {owner: "owner"}).

#### `ledger.add_account(ledger, aid, name, currency, opening)`  anchor `@site:ledger.add_account`

Create an account. Checks in this order: name of 1..30 code points (bad_field); repeated id: exists; 10 accounts
already: too_many; bad currency: bad_currency; |opening| > 10^8: bad_amount. opening is the starting balance in
minor units (zero and negative allowed).

#### `ledger.get_account(ledger, aid)`  anchor `@site:ledger.get_account`

The account dict, or fail no_account.

#### `ledger.check_fields(f)`  anchor `@site:ledger.check_fields`

Validate and copy the five transaction fields date, payee, amount, category, memo from dict f. Checks in this
order: date a string of at most 64 code points (bad_field) and a valid date (bad_date); payee a string of 1..40
code points; amount an integer with |amount| <= 10^15 (bad_field, booleans are not integers) that is nonzero with
|amount| <= 10^8 (bad_amount); category a string of 0..30; memo a string of 0..80 (bad_field for the text fields).
A missing key is bad_field.

#### `ledger.add_txn(ledger, aid, fields)`  anchor `@site:ledger.add_txn`

Add a transaction to account aid with check_fields(fields); returns its id. Unknown account: no_account;
100 transactions already (voided ones count): too_many; field errors as in check_fields. The account is
checked first, then the limit, then the fields.

#### `ledger.get_txn(ledger, tid)`  anchor `@site:ledger.get_txn`

The transaction dict with that id, or fail no_txn.

#### `ledger.edit_txn(ledger, tid, patch)`  anchor `@site:ledger.edit_txn`

Change fields of a transaction. Order of checks: no_txn; voided (the transaction is void); bad_field when
patch is empty or has a key outside date, payee, amount, category, memo; then the merged fields go through
check_fields. Nothing changes on error. The account and currency never change.

#### `ledger.void_txn(ledger, tid)`  anchor `@site:ledger.void_txn`

Mark a transaction void (it stays, with void true; reports skip it). no_txn if unknown; already_void if it
already is.

#### `ledger.list_txns(ledger, account, month, category, include_void)`  anchor `@site:ledger.list_txns`

Transactions sorted by (date, id) ascending. Filters: account (None = all), month 'YYYY-MM' (None = all),
category (None = all; "" selects uncategorized), include_void (false drops voided ones).

#### `ledger.account_balance(ledger, aid, as_of)`  anchor `@site:ledger.account_balance`

Opening balance plus all non-void transactions of the account dated on or before as_of ('YYYY-MM-DD';
None = no date limit), in the account's currency.

#### `ledger.base_amount(ledger, t)`  anchor `@site:ledger.base_amount`

The transaction's amount converted into the ledger's base currency (rates.convert; no_rate if missing).

### `budget` (`budget.py`)

Monthly budgets per category with optional rollover of unspent money.

Constants: `MAX_BUDGETS = 60`.

#### `budget.set_budget(ledger, category, month, limit, rollover)`  anchor `@site:budget.set_budget`

Set (or replace) the budget of category (1..30 chars, else bad_field) for month 'YYYY-MM' (bad_date): limit in
base-currency minor units, 0..10^8 (else bad_field); rollover true = unspent money carries into next month.
A new entry when 60 exist already: too_many.

#### `budget.month_spent(ledger, category, month)`  anchor `@site:budget.month_spent`

Net spending of a category in a month, in base currency: minus the sum of the base amounts of all non-void
transactions with that category and month (refunds reduce it; it can be negative).

#### `budget.carry_in(ledger, category, month)`  anchor `@site:budget.carry_in`

Money carried into `month`. Look at the earlier months one by one while each has a budget entry with rollover
true (the chain stops at the first month that has none, or at 1900-01). Walking the chain from its oldest month,
carry = max(0, limit + carry - spent) after each month, starting from 0. No chain: 0.

#### `budget.budget_status(ledger, category, month)`  anchor `@site:budget.budget_status`

{"category","month","limit","carry","spent","remaining","over"} for a budgeted category and month:
remaining = limit + carry - spent, over = remaining < 0. No entry for that month: fail no_budget.

#### `budget.over_budget(ledger, month)`  anchor `@site:budget.over_budget`

Sorted (code point order) categories that have an entry for month and are over budget there.

### `reports` (`reports.py`)

Reports. All sums are in the ledger's base currency unless a function says otherwise.

#### `reports.monthly_summary(ledger, month)`  anchor `@site:reports.monthly_summary`

{"month","count","income","expense","net","categories"} over the non-void transactions of month (bad_date if
malformed). income = sum of positive base amounts, expense = sum of negative ones (a negative number), net =
income + expense, count = number of transactions. categories: [{"category","total"}] with the signed base total
per category, uncategorized ones under "uncategorized" (merging with a category of that name), sorted by name.

#### `reports.running_balance(ledger, aid)`  anchor `@site:reports.running_balance`

{"account","opening","closing","entries"} in the account's own currency. entries = [{"id","date","balance"}]
for the non-void transactions ordered by (date, id), balance = opening plus everything up to and including that
transaction; closing is the last balance (the opening when there are none). Unknown account: no_account.

#### `reports.top_payees(ledger, month, n)`  anchor `@site:reports.top_payees`

[{"payee","spent"}] for the n biggest spenders: spent = minus the sum of the negative base amounts of
that exact payee text over non-void transactions (month None = all months). Sorted by spent descending, then payee
ascending (code point order); only payees with spent > 0; at most n entries. n outside 1..20: fail bad_field.

#### `reports.net_worth(ledger, as_of)`  anchor `@site:reports.net_worth`

Sum over all accounts of account_balance(as_of) converted into the base currency (rounded half-even per
account, using the ledger's rates). as_of None = no date limit; a malformed date: bad_date.

### `exchange` (`exchange.py`)

Import from and export to CSV, HTML and JSON.

Constants: `MAX_IMPORT_ROWS = 50`; `EXPORT_HEADER = ['id', 'date', 'account', 'payee', 'amount', 'currency', 'category', 'memo']`; `IMPORT_HEADER = ['date', 'payee', 'amount', 'category', 'memo']`; `ESCAPES = {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}`.

#### `exchange.escape_html(text)`  anchor `@site:exchange.escape_html`

Replace & < > " ' by &amp; &lt; &gt; &quot; &#39; in one left-to-right pass (so '&lt;' becomes '&amp;lt;').

#### `exchange.export_csv(ledger, month)`  anchor `@site:exchange.export_csv`

CSV text: header row EXPORT_HEADER, then one record per non-void transaction (month 'YYYY-MM' or None = all)
ordered by (date, id): id, date, account, payee, amount via format_amount, currency, category, memo. The text
cells payee, category and memo go through guard_formula; amount (which may start with '-') does not. LF line
ends, via format_csv.

#### `exchange.export_html(ledger, month)`  anchor `@site:exchange.export_html`

HTML text: '<table>' LF, the header row `<tr><th>Date</th><th>Account</th><th>Payee</th><th>Amount</th>
<th>Category</th></tr>` LF, one row per non-void transaction ordered by (date, id) like
`<tr><td>DATE</td><td>ACCOUNT</td><td title="MEMO">PAYEE</td><td>AMOUNT</td><td>CATEGORY</td></tr>` LF, then
'</table>' LF. MEMO, PAYEE and CATEGORY go through escape_html; AMOUNT is format_amount.

#### `exchange.export_json(ledger, month)`  anchor `@site:exchange.export_json`

Canonical JSON text of {"ledger": id, "base": base currency, "txns": [transaction objects]} with the non-void
transactions of month (None = all) ordered by (date, id); each object has all nine transaction keys.

#### `exchange.parse_import(text, currency)`  anchor `@site:exchange.parse_import`

CSV text -> list of {"date","payee","amount","category","memo"}. The first record must equal IMPORT_HEADER
(bad_header). More than 50 data records: too_large. Each data record needs exactly 5 fields (bad_csv); the amount
text goes through parse_amount for currency (bad_amount). Other field checks happen later in import_csv.

#### `exchange.import_csv(ledger, aid, text)`  anchor `@site:exchange.import_csv`

Add every record of parse_import(text, account currency) as a transaction of account aid; returns the new ids
in order. All or nothing: unknown account no_account, then parse_import errors, then too_many when the ledger
would exceed 100 transactions, then check_fields errors of any record, and only then are records added.

### `store` (`store.py`)

In-memory file store: dict path -> text. Every path lives under /ledgers/<ledger id>/.

Constants: `MAX_FILE_BYTES = 4000`; `MAX_FILES = 20`; `MAX_PATH = 100`; `HEX = '0123456789abcdef'`.

#### `store.percent_decode(s)`  anchor `@site:store.percent_decode`

Decode %XX sequences (hex digits in either case) once: the bytes must be valid UTF-8. A '%' not followed by two
hex digits, or invalid UTF-8: fail bad_path. Decoded output is not decoded again.

#### `store.normalize_path(ledger_id, path)`  anchor `@site:store.normalize_path`

User path -> '/ledgers/<ledger_id>/<clean path>'. Steps: more than 100 chars, empty, or any char below
U+0020 (also after decoding): bad_path; percent_decode once; then reject a backslash or a leading '/', reject any
'..' segment (split at '/'), drop empty and '.' segments, and the rest must be non-empty. Every rejection is
bad_path. A trailing '/' is dropped.

#### `store.write_file(files, ledger_id, path, text)`  anchor `@site:store.write_file`

Store text at the normalized path (replacing a file there); returns the normalized path. Text over 4000 UTF-8
bytes: too_large. A new file when the ledger already has 20: too_many.

#### `store.read_file(files, ledger_id, path)`  anchor `@site:store.read_file`

Text of the file at the normalized path; a missing file fails no_file.

#### `store.list_files(files, ledger_id, prefix)`  anchor `@site:store.list_files`

Sorted paths of the ledger's files (code point order). A non-empty prefix is normalized and keeps the file with
exactly that path and files below it (path + '/'); an empty prefix keeps everything.

### `auth` (`auth.py`)

Roles per ledger: viewer < editor < owner. Actions: read (viewer+), write (editor+), admin (owner only).

Constants: `RANK = {'viewer': 1, 'editor': 2, 'owner': 3}`; `NEED = {'read': 1, 'write': 2, 'admin': 3}`; `MAX_MEMBERS = 10`.

#### `auth.role_of(ledger, user)`  anchor `@site:auth.role_of`

Role of user in the ledger, or "" for a non-member.

#### `auth.can(role, action)`  anchor `@site:auth.can`

True when role (viewer, editor, owner; "" never) is allowed action (read, write, admin).

#### `auth.require(ledger, user, action)`  anchor `@site:auth.require`

Fail forbidden unless user's role allows action. Non-members get forbidden too.

#### `auth.set_role(ledger, target, role)`  anchor `@site:auth.set_role`

Give target the role viewer, editor or owner, or remove the member with "none" (any other text: bad_role).
A change that would leave the ledger without an owner fails last_owner; adding the 11th member fails too_many;
removing a non-member does nothing.

### `api` (`api.py`)

The facade: App.handle_json(request_text) -> response_text. Both are canonical JSON; see DESIGN.md for every op. Success responses are {"ok":true, ...}; failures are {"error":{"kind":...}}.

Constants: `MAX_LEDGERS = 10`; `MAX_FIELD = 1000`; `MAX_TEXT = 20000`.

#### class `App`

All state of one app instance: ledgers (id -> Ledger) and the file store (path -> text).

#### `api.short(req, key, default=MISSING)`  (helper, no anchor)

A short string field (at most 1000 code points; bad_field otherwise). Content checks are the domain's job.

#### `api.text(req, key)`  (helper, no anchor)

A text-body field (at most 20000 code points; bad_field otherwise).

#### `api.big(req, key, default=MISSING)`  (helper, no anchor)

An integer field with |value| <= 10^15 (bad_field otherwise); range checks beyond that are the domain's job.

#### `api.open_ledger(app, req)`  (helper, no anchor)

(ledger, user) for ops on a ledger: fields "ledger" and "user" are ids (bad_field, bad_id), then the ledger
must exist (no_ledger). Authorization is the caller's job.

#### `api.opt_month(req)`  (helper, no anchor)

req["month"] as a valid month, or None when absent.

#### `api.opt_date(req, key)`  (helper, no anchor)

req[key] as a valid date, or None when absent.

#### `api.txn_fields(req)`  (helper, no anchor)

The five transaction fields of a request; category and memo default to "". Missing others become None
(rejected later as bad_field).

`App.handle_json(request)`: see section 1 (parse) and section 5 (ops). Class `App` holds `ledgers` (id -> Ledger) and `files` (path -> text).


## 4. Rule language (module `rulefmt`) and the facade's rule rendering

A rules text is lines separated by LF. A line that is blank (only space, tab, CR) or whose first non-blank char is
`#` is skipped. Every other line is one rule:

```
rule   := ID PRIORITY ":" expr "=>" CATEGORY
expr   := and_expr ("or" and_expr)*
and_expr := unary ("and" unary)*
unary  := "not" unary | "(" expr ")" | cond
cond   := "payee" ("is"|"contains"|"starts") STRING | "account" "is" STRING
        | "amount" ("<"|"<="|">"|">="|"="|"!=") INT | "date" ("before"|"after"|"on") DATE
```

Tokens (see `tokenize`): `STRING` is `"..."` with `\"` and `\\` escapes; INT is `-?[0-9]+` (at most 13 chars); words and
INT share the charset `[A-Za-z0-9_-]` (a run that is an integer is an INT token, else a word); operators `=> >= <= != = < > ( ) :`.
`ID` is a word token passing `valid_id`; `PRIORITY` an INT token 0..1000; `CATEGORY` a word or STRING token of 1..30
code points; `DATE` a word token accepted by `parse_date`. `and` binds tighter than `or`; `not` binds tightest; parentheses
cost one nesting level, and so does each `not`; the limit is `MAX_NEST` = 5.

AST: `("or", [nodes])`, `("and", [nodes])` (always 2 or more children), `("not", node)`, `("cond", field, op, value)`
(`value` is a string for payee/account/date, an int for amount).

Rendering (`render_expr`, used by the `rules_parse` op): cond = `field op value` with payee/account values quoted
(`"` and `\` escaped by a backslash), amount as a decimal integer, date bare; `and`/`or` children joined by ` and ` /
` or `; `not ` + child. A child is parenthesized when it is an `or` under `and` or `not`, or an `and` under `not`.
Nested same-kind nodes are not flattened by the parser (`(a or b) or c` is `("or", [("or", [a, b]), c])`) but render
without parentheses (`a or b or c`).

## 5. Facade ops

Request fields are listed in the order they are read. "ledger op" = starts with `open_ledger` (fields `ledger` and
`user`, both ids; then `no_ledger` if the ledger is unknown) and then the authorization check shown; the checks `read`
(viewer+), `write` (editor+) and `admin` (owner) fail `forbidden` for a non-member too. Authorization is checked
before the op's own fields. All responses below get `"ok":true` added. `txn` means a transaction object (section 2).

Stateless ops (no ledger, no auth):

| op | request fields | response fields |
|---|---|---|
| `date_info` | `date` (short) | `date`, `ordinal` (days since 1970-01-01), `weekday` (0 = Monday), `leap` (bool), `days_in_month`, `month` (`YYYY-MM`); `bad_date` if invalid |
| `date_add` | `date` (short, must be a valid date: `bad_date`), then if present `months` (big) -> `add_months`, then if present `days` (big) -> `add_days` | `date` |
| `date_diff` | `from`, `to` (short) | `days` = `diff_days(from, to)` |
| `money_parse` | `text`, `currency` (short) | `minor` = `parse_amount` |
| `money_format` | `currency` (short, `check_currency`), `minor` (big) | `text` = `format_amount` |
| `money_bps` | `amount`, `bps` (big) | `minor` = `apply_bps` |
| `money_allocate` | `weights` (list of at most 64 items, else `bad_field`; every item an integer and not a boolean, else `bad_field`), `total` (big) | `parts` = `allocate` |
| `money_split` | `total`, `n` (big) | `parts` = `split_even` |
| `csv_parse` | `text` (text) | `rows` = `parse_csv` |
| `csv_format` | `rows` (list of at most 100 lists of strings, else `bad_field`), `guard` (bool, default false; read before the row check) | `text` = `format_csv`, with `guard_formula` applied to every cell first when `guard` is true |
| `rules_parse` | `text` (text) | `rules`: list of `{id, priority, category, expr}` with `expr` = `render_expr` of the AST |
| `path_normalize` | `ledger` (id), `path` (short) | `path` = `normalize_path(ledger, path)` |
| `html_escape` | `text` (short) | `text` = `escape_html` |
| `rate_invert` | `bps` (big) | `bps` = `invert_bps` |
| `create_ledger` | `ledger`, `user` (ids), `base` (short, `check_currency`); then `exists` if the id is taken, `too_many` if 10 ledgers exist | (only `ok`) |

Ledger ops (`open_ledger`, then the authorization check, then the fields in order):

| op | auth | request fields (after `ledger`, `user`) | response fields |
|---|---|---|---|
| `set_role` | admin (region `sec-authz-members`) | `target` (id), `role` (short) | none; `auth.set_role` |
| `add_account` | write | `account` (id), `name` (short), `currency` (short), `opening` (big, default 0) | none; `add_account` |
| `set_rate` | write | `from`, `to` (short), `bps` (big) | none; `rates.set_rate` on the ledger's table |
| `rate_convert` | read | `minor` (big; `abs(minor) > 10^8` is `bad_amount`), `from`, `to` | `minor` = `rates.convert` |
| `rate_cross` | read | `from`, `via`, `to` (short) | `bps` = `cross_rate` |
| `add_txn` | write | `account` (id); then `date`, `payee`, `amount`, `category` (default `""`), `memo` (default `""`) go to `add_txn` unchecked (a missing or non-string value is `bad_field` there) | `id` |
| `edit_txn` | write | `set` (must be an object, else `bad_field`), then `id` (big) | `txn` = `edit_txn` |
| `void_txn` | write (region `sec-authz-void`) | `id` (big) | `txn` |
| `get_txn` | read | `id` (big) | `txn` |
| `list_txns` | read | `account` (id, optional), `category` (short, optional; `""` selects uncategorized), `month` (optional, must be valid: `bad_date`), `include_void` (bool, default false) | `txns` = `list_txns` |
| `set_rules` | write | `text` (text) | `count`; replaces the ledger's rules only if parsing succeeds |
| `categorize` | write | `overwrite` (bool, default false) | `changed` = `apply_rules` over the ledger's transactions ordered by id |
| `set_budget` | write | `category`, `month` (short), `limit` (big), `rollover` (bool, default false) | none; `set_budget` |
| `budget_status` | read | `category`, `month` (short) | `status` object |
| `over_budget` | read | `month` (short) | `categories` |
| `report_month` | read | `month` (short) | `report` object |
| `report_running` | read | `account` (id) | `report` object |
| `report_top` | read | `n` (big, default 5), then `month` (optional, valid), then the range check `1 <= n <= 20` inside `top_payees` (so a bad month wins over a bad n) | `payees` |
| `net_worth` | read | `as_of` (optional date, valid: `bad_date`) | `net_worth` (base currency minor units), `currency` (the base) |
| `put_file` | write | `path` (short), `text` (text) | `path` = the normalized path |
| `read_file` | read | `path` (short) | `text` |
| `list_files` | read | `prefix` (short, default `""`) | `paths` |
| `import_csv` | write | `account` (id), `path` (short; the file is read first: `bad_path` / `no_file`, then `import_csv`) | `ids` of the new transactions |
| `export` | read (region `sec-authz-export`) | `format` (short), `month` (optional, valid); then `format` must be `csv`, `html` or `json` (`bad_field`) | `text` |

Notes: `exists` / `no_account` etc. come from the domain functions in the order their docs give. `add_txn`,
`edit_txn`, `import_csv` and `set_rules` change nothing when they fail. `categorize` and `edit_txn` change
transaction dicts in place; list/get responses always show the current values.

## 6. Error kinds

`bad_json`, `bad_request`, `unknown_op`, `bad_field` (wrong type, missing, or out of the facade bound),
`bad_id`, `bad_currency`, `bad_date` (dates, months), `bad_amount`, `bad_weights`, `bad_csv`, `bad_header`
(import header), `bad_rule`, `too_deep` (rule nesting), `too_large`, `too_many`, `bad_path`, `bad_role`,
`forbidden`, `no_ledger`, `no_account`, `no_txn`, `no_rate`, `no_budget`, `no_file`, `exists`, `voided` (edit of a
void transaction), `already_void`, `last_owner`.

## 7. Limits, tie-breaks and security regions

| limit | value | kind when exceeded |
|---|---|---|
| facade short string / text body / integer | 1000 / 20000 code points / 10^15 | `bad_field` |
| years | 1900..2999 | `bad_date` |
| ledgers per app; accounts per ledger; transactions per ledger (void ones count); members per ledger; budget entries per ledger; files per ledger | 10; 10; 100; 10; 60; 20 | `too_many` |
| `|amount|`, `|opening|`, |total| (allocate), |minor| (`rate_convert`), budget `limit` | 10^8 | `bad_amount` (budget `limit`: `bad_field`) |
| bps in rates / `apply_bps` | 1..10^5 / 0..10^5 | `bad_field` |
| allocate weights; each weight | 1..20 items; 0..10^6, sum > 0 | `bad_weights` |
| `parse_amount` text | 20 chars | `bad_amount` |
| payee / category / memo / account name | 1..40 / 0..30 / 0..80 / 1..30 | `bad_field` |
| rules text; rules per ledger; nesting | 2000 chars; 20; 5 | `too_large`; `too_many`; `too_deep` |
| import data rows (region `sec-limit-import`); file size | 50; 4000 UTF-8 bytes | `too_large` |
| path length | 100 chars | `bad_path` |

Tie-breaks (never rely on map order or sort stability): transactions listed by `(date, id)`; rule match order
`(-priority, id)`; top payees `(-spent, payee)`; categories in `monthly_summary` and `over_budget` and file paths
sorted by code point; `allocate` leftovers go to the largest remainders, lowest index first; `net_worth` sums
accounts in id order (sum order does not change the integer result, but conversion rounds per account).

Rounding: half-even only in `round_div_half_even` (`apply_bps`, `convert`, `cross_rate`, `invert_bps`); `convert`
divides once (never convert twice).

Security regions: each wraps one protective check. Deleting the region's lines (begin..end inclusive) must still
compile and must open exactly that hole. Keep the constants that only a region uses (`ESCAPES`, `MAX_NEST`,
`MAX_IMPORT_ROWS`) exported/public in the ports, and write the surrounding code so that no import or local variable
becomes unused when the lines are gone.

| region id | where | what it protects |
|---|---|---|
| `sec-path-abs` | `store.normalize_path` | rejects a backslash or a leading `/` (also after percent-decoding) |
| `sec-path-dotdot` | `store.normalize_path` | rejects a `..` path segment (also `%2e%2e`) |
| `sec-html` | `exchange.escape_html` | escapes `& < > " '` |
| `sec-csv-formula` | `csvfmt.guard_formula` | prefixes `'` to cells starting with `= + - @` |
| `sec-authz-members` | `api.op_set_role` | only owners change roles |
| `sec-authz-void` | `api.op_void_txn` | only editors and owners void |
| `sec-authz-export` | `api.op_export` | only members export |
| `sec-limit-import` | `exchange.parse_import` | at most 50 data rows per import |
| `sec-limit-nest` | `rulefmt.enter` | rule nesting depth limit |

## 8. Fixtures and tests

`fixtures/visible/*.json` and `fixtures/hidden/*.json` are C2 case files (`docs/CONTRACTS.md`); they are produced by
`make_fixtures.py` from the Python reference and are never edited by ports. `build/gen_tests.py` turns them into native
tests (visible ones into the language tree, hidden ones into `<lang>.hidden/tests/` with two tripwire cases per file).
`check_regions.py` proves each security region is covered by hidden cases.
