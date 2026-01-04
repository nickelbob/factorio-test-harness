-- Factorio Test Harness - Test Framework
-- Provides test() and assert API compatible with busted/FactorioTest

local framework = {}

-- Output helper - uses log() which gets captured in stdout during --create
local function harness_print(msg)
    log(msg)
end

-- Storage for registered tests and current mod context
-- Since the harness loads all tests in its own context, simple module-level storage works
local registered_tests = {}
local current_mod_context = nil

-- Helper to get the tests table
local function get_registered_tests()
    return registered_tests
end

local test_results = {
    passed = 0,
    failed = 0,
    errors = {},
}

-- Current test context (stored locally since it's per-module)
local current_test_name = nil

-- Deep equality check
local function deep_equals(a, b)
    if type(a) ~= type(b) then
        return false
    end
    if type(a) ~= "table" then
        return a == b
    end
    -- Check all keys in a exist in b with same value
    for k, v in pairs(a) do
        if not deep_equals(v, b[k]) then
            return false
        end
    end
    -- Check all keys in b exist in a
    for k, _ in pairs(b) do
        if a[k] == nil then
            return false
        end
    end
    return true
end

-- Format a value for error messages
local function format_value(v)
    if type(v) == "string" then
        return '"' .. v .. '"'
    elseif type(v) == "table" then
        return "table"
    elseif type(v) == "nil" then
        return "nil"
    else
        return tostring(v)
    end
end

-- Assert namespace (busted-compatible)
local assert_mt = {}
assert_mt.__index = assert_mt

function assert_mt.is_table(value, message)
    if type(value) ~= "table" then
        error(message or ("expected table, got " .. type(value)), 2)
    end
end

function assert_mt.is_number(value, message)
    if type(value) ~= "number" then
        error(message or ("expected number, got " .. type(value)), 2)
    end
end

function assert_mt.is_string(value, message)
    if type(value) ~= "string" then
        error(message or ("expected string, got " .. type(value)), 2)
    end
end

function assert_mt.is_boolean(value, message)
    if type(value) ~= "boolean" then
        error(message or ("expected boolean, got " .. type(value)), 2)
    end
end

function assert_mt.is_function(value, message)
    if type(value) ~= "function" then
        error(message or ("expected function, got " .. type(value)), 2)
    end
end

function assert_mt.is_nil(value, message)
    if value ~= nil then
        error(message or ("expected nil, got " .. format_value(value)), 2)
    end
end

function assert_mt.is_not_nil(value, message)
    if value == nil then
        error(message or "expected non-nil value", 2)
    end
end

function assert_mt.is_true(value, message)
    if value ~= true then
        error(message or ("expected true, got " .. format_value(value)), 2)
    end
end

function assert_mt.is_false(value, message)
    if value ~= false then
        error(message or ("expected false, got " .. format_value(value)), 2)
    end
end

function assert_mt.equals(expected, actual, message)
    if expected ~= actual then
        error(message or ("expected " .. format_value(expected) .. ", got " .. format_value(actual)), 2)
    end
end

function assert_mt.not_equals(expected, actual, message)
    if expected == actual then
        error(message or ("expected value to not equal " .. format_value(expected)), 2)
    end
end

function assert_mt.same(expected, actual, message)
    if not deep_equals(expected, actual) then
        error(message or ("expected tables to be deeply equal"), 2)
    end
end

function assert_mt.truthy(value, message)
    if not value then
        error(message or ("expected truthy value, got " .. format_value(value)), 2)
    end
end

function assert_mt.falsy(value, message)
    if value then
        error(message or ("expected falsy value, got " .. format_value(value)), 2)
    end
end

-- Make assert callable for basic assertions
setmetatable(assert_mt, {
    __call = function(_, condition, message)
        if not condition then
            error(message or "assertion failed", 2)
        end
    end
})

-- Global assert object
_G.assert = assert_mt

-- Register a test
function framework.test(name, fn)
    table.insert(registered_tests, {
        name = name,
        fn = fn,
        mod = current_mod_context or "unknown",
    })
end

-- Make test() available globally
_G.test = framework.test

-- Set current mod context (called before loading test files)
function framework.set_mod_context(mod_name)
    current_mod_context = mod_name
end

-- Run all registered tests
function framework.run_tests()
    test_results = {
        passed = 0,
        failed = 0,
        errors = {},
    }

    local current_mod = nil
    local tests = get_registered_tests()

    for _, test_entry in ipairs(tests) do
        -- Print mod header if changed
        if test_entry.mod ~= current_mod then
            current_mod = test_entry.mod
            harness_print("HARNESS: START " .. (current_mod or "unknown"))
        end

        current_test_name = test_entry.name

        local success, err = pcall(test_entry.fn)

        if success then
            test_results.passed = test_results.passed + 1
            harness_print("HARNESS: PASS " .. test_entry.name)
        else
            test_results.failed = test_results.failed + 1
            local error_msg = tostring(err)
            table.insert(test_results.errors, {
                name = test_entry.name,
                error = error_msg,
            })
            harness_print("HARNESS: FAIL " .. test_entry.name .. ": " .. error_msg)
        end
    end

    -- Print summary
    harness_print("HARNESS: SUMMARY " .. test_results.passed .. " passed, " .. test_results.failed .. " failed")
    harness_print("HARNESS: COMPLETE")

    return test_results
end

-- Get test results
function framework.get_results()
    return test_results
end

-- Get the number of registered tests
function framework.get_test_count()
    return #get_registered_tests()
end

-- Clear all registered tests (useful for re-running)
function framework.clear()
    registered_tests = {}
    test_results = {
        passed = 0,
        failed = 0,
        errors = {},
    }
end

return framework
