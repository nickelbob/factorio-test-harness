# Factorio Test Harness

Automated test runner for Factorio mods. Launches Factorio, runs tests automatically, and reports results.

## Features

- **Automated execution** - No manual clicking required
- **busted-compatible API** - `test()` and `assert.*` functions
- **stdout protocol** - Easy to parse results for CI
- **Timeout safety** - Kills Factorio if tests hang
- **Exit codes** - 0 for success, 1 for failure

## Installation

Clone or copy this repo somewhere accessible:

```bash
git clone https://github.com/nickelbob/factorio-test-harness.git
```

## Usage

### 1. Create test files in your mod

Create a `tests/harness_init.lua` file that loads your tests:

```lua
-- tests/harness_init.lua
-- Loaded by the test harness to register tests

require("tests/my_tests")
```

Create your test files using the familiar `test()` and `assert.*` API:

```lua
-- tests/my_tests.lua
local my_module = require("my_module")

test("my function works", function()
    local result = my_module.my_function(1, 2)
    assert.equals(3, result)
end)

test("returns a table", function()
    local result = my_module.get_data()
    assert.is_table(result)
    assert.is_not_nil(result.name)
end)
```

### 2. Run the tests

```bash
python3 run_tests.py \
    --factorio "/Applications/factorio.app/Contents/MacOS/factorio" \
    --mod-dir "$HOME/Library/Application Support/factorio/mods" \
    --test-mod "my-mod-name"
```

### Output

```
Launching Factorio...

Running tests for: my-mod-name
  ✓ my function works
  ✓ returns a table

2 passed, 0 failed

Tests completed successfully!
```

## Assert API

All assertions follow the busted/FactorioTest conventions:

```lua
assert(condition, message)           -- Basic assertion
assert.is_table(value)               -- Type checks
assert.is_number(value)
assert.is_string(value)
assert.is_boolean(value)
assert.is_function(value)
assert.is_nil(value)
assert.is_not_nil(value)
assert.is_true(value)
assert.is_false(value)
assert.equals(expected, actual)      -- Equality
assert.not_equals(expected, actual)
assert.same(expected, actual)        -- Deep equality for tables
assert.truthy(value)                 -- Truthy/falsy
assert.falsy(value)
```

## CLI Options

```
--factorio, -f    Path to Factorio executable (required)
--mod-dir, -m     Path to mods directory (required)
--test-mod, -t    Mod to test (required, can repeat for multiple mods)
--timeout         Timeout in seconds (default: 60)
--verbose, -v     Enable verbose output
```

## How It Works

1. Copies the `harness/` mod to your mods folder
2. Updates `mod-list.json` to enable harness and test mods
3. Launches Factorio with `--load-scenario base/freeplay`
4. Monitors stdout for `HARNESS:` prefixed lines
5. Parses test results (PASS/FAIL)
6. Terminates Factorio on `HARNESS: COMPLETE`
7. Restores original `mod-list.json`
8. Exits with code 0 (pass) or 1 (fail)

## License

MIT License - see LICENSE file
