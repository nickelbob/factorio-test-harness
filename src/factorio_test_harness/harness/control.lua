-- Factorio Test Harness - Control
-- Discovers and loads test files during control.lua parsing,
-- then runs them in on_init

local framework = require("__factorio-test-harness__/test_framework")

-- Discover and load test mods during control.lua parsing
-- This happens BEFORE on_init, while require() is still available
for mod_name, _ in pairs(script.active_mods) do
    if mod_name ~= "base" and mod_name ~= "factorio-test-harness" then
        local test_init_path = "__" .. mod_name .. "__/tests/harness_init"
        local success, err = pcall(function()
            framework.set_mod_context(mod_name)
            require(test_init_path)
        end)
        if success then
            log("HARNESS: Loaded tests from " .. mod_name)
        end
    end
end
log("HARNESS: Total tests registered during load: " .. framework.get_test_count())

-- Output helper - uses log() which gets captured in stdout during --create
local function harness_print(msg)
    log(msg)
end

-- Run tests when the save is first created (during --create)
-- This runs in the same Factorio process where tests were registered
script.on_init(function()
    harness_print("HARNESS: INIT")

    -- Check if any tests were registered
    local test_count = framework.get_test_count()
    harness_print("HARNESS: DEBUG test count = " .. test_count)

    if test_count == 0 then
        harness_print("HARNESS: NO_TESTS No tests registered")
        harness_print("HARNESS: COMPLETE")
        return
    end

    harness_print("HARNESS: FOUND " .. test_count .. " test(s)")

    -- Run all registered tests
    framework.run_tests()
end)
