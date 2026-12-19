import ael
import ael.impl
import ael.ref

# Intent

ael.Requirement("rfc7807_error_mapping") {
    title = "RFC 7807 error mapping"
    statement = "Bridge HTTP Problem Details payloads map deterministically to typed BridgeError subclasses."
}

ael.Requirement("tool_inventory_stability") {
    title = "Stable MCP tool inventory"
    statement = "Exposed MCP tool names and signatures remain compatible with server/tests/tool_inventory_baseline.txt."
}

ael.Requirement("mcp_server_dispatch") {
    title = "MCP server dispatch"
    statement = "build_server wires SysML v1 tool modules onto the MCP server backed by HttpClient and BridgeClient."
}

ael.Requirement("release_integrity") {
    title = "Release and licence verification"
    statement = "Release checks and Ed25519 licence verification guard packaged artifacts and version consistency."
}

ael.Constraint("core_has_no_upward_deps") {
    title = "Foundation core stays leaf-layered"
    statement = "magic_mcp_core must not import jgsc_sysmlv1_mcp server, tool modules, scripts, or licence tools."
    category = "policy"
    scope = [ref.component("magic_mcp_core")]
}

ael.Invariant("malformed_problem_safe") {
    title = "Malformed Problem Details degrade safely"
    statement = "Non-dict problem payloads degrade to a plain BridgeError with status 0 instead of raising bare ValueError or TypeError."
    scope = [ref.component("magic_mcp_core")]
}

# Reasoning

ael.Decision("layered_core_boundary") {
    title = "Keep magic_mcp_core independent of domain packages"
    statement = "Shared config, errors, HTTP helpers, image utilities, and domain server primitives stay in magic_mcp_core with zero upward imports."
    rationale = "Lets multiple Magic MCP domain servers share core transport and error handling without circular dependencies."
    governs = [ref.component("magic_mcp_core")]
    rejected_alternatives = {inline_core_in_sysmlv1 = "Would duplicate transport, config, and RFC 7807 handling across sibling MCP servers."}
}

ael.Decision("rfc7807_typed_exceptions") {
    title = "Map RFC 7807 problem URIs to typed exceptions"
    statement = "Centralize v1, v2, and DSL problem URI mapping in magic_mcp_core.errors._TYPE_MAP."
    rationale = "Allows MCP tools and callers to handle unauthorized, not-found, tier-denied, and plugin-not-running errors uniformly."
    governs = [ref.component("magic_mcp_core")]
    rejected_alternatives = {raw_http_dicts = "Callers would each parse status codes and error keys differently and miss malformed payloads."}
}

ael.Assumption("live_bridge_gated") {
    title = "Live CATIA Magic bridge tests are environment-gated"
    statement = "Offline unit tests validate dispatch, error maps, Groovy rendering, and tool inventory without a live MSOSA bridge."
    if_broken = "Live HTTP bridge responses, Groovy execution on MSOSA, or plugin timeouts could regress without offline tests failing."
}

# Architecture

ael.Component("magic_mcp_core") {
    title = "Magic MCP core"
    statement = "Foundation library providing config, RFC 7807 errors, shared HTTP client, image utilities, and FastMCP domain server setup."
    preserves = [ref.invariant("malformed_problem_safe")]
    forbids = [
        ael.Forbid(ref.component("mcp_tools")) {per = [ref.decision("layered_core_boundary")]},
        ael.Forbid(ref.component("sysmlv1_server")) {per = [ref.decision("layered_core_boundary")]},
        ael.Forbid(ref.component("server_scripts")) {per = [ref.decision("layered_core_boundary")]},
        ael.Forbid(ref.component("release_scripts")) {per = [ref.decision("layered_core_boundary")]},
        ael.Forbid(ref.component("licence_tool")) {per = [ref.decision("layered_core_boundary")]},
    ]
}

ael.Component("mcp_tools") {
    title = "MCP tool registrations"
    statement = "Thirteen domain tool modules registering read, write, modify, relationship, diagram, lifecycle, quality, safety, macro, batch, v1, and Groovy-backed MCP tools."
    uses = [ael.Use(ref.component("magic_mcp_core")) {purpose = "Uses shared errors, config, and image utilities"}]
}

ael.Component("sysmlv1_server") {
    title = "SysML v1 MCP server"
    statement = "Server entry point, HttpClient, and BridgeClient wiring MCP tool modules to the live CATIA Magic bridge plugin."
    uses = [
        ael.Use(ref.component("magic_mcp_core")) {purpose = "Uses core config, errors, domain server, and HTTP primitives"},
        ael.Use(ref.component("mcp_tools")) {purpose = "Registers all SysML v1 MCP tool modules"},
    ]
}

ael.Component("server_scripts") {
    title = "Server inventory scripts"
    statement = "Generates live MCP tool inventory rows from registered server tools."
    uses = [
        ael.Use(ref.component("magic_mcp_core")) {purpose = "Uses core server types"},
        ael.Use(ref.component("mcp_tools")) {purpose = "Introspects registered MCP tool modules"},
    ]
}

ael.Component("release_scripts") {
    title = "Release and docs checks"
    statement = "Validates release metadata, forbidden paths/content, and docs site consistency."
}

ael.Component("licence_tool") {
    title = "Licence verifier CLI"
    statement = "Verifies Ed25519-signed entitlement licence files against an out-of-band sibling jgs-sysmlv1.pub or --pub path."
}

# Behavior

ael.Operation(ref.component("magic_mcp_core"), "problem_to_exception") {
    title = "Map RFC 7807 problem dict to BridgeError"
    statement = "Translates a Problem Details dict to a matching typed BridgeError, degrading malformed non-dict inputs to plain BridgeError."
    description = "Maps unauthorized, not-found, tier-denied, and plugin-not-running URIs across v1, v2, and DSL namespaces."
    satisfies = [ref.requirement("rfc7807_error_mapping")]
}

ael.Operation(ref.component("sysmlv1_server"), "build_server") {
    title = "Build MCP server"
    statement = "Constructs the FastMCP server instance and attaches SysML v1 tool modules."
    description = "Preserves the baseline tool inventory checked against server/tests/tool_inventory_baseline.txt."
    satisfies = [ref.requirement("mcp_server_dispatch"), ref.requirement("tool_inventory_stability")]
}

ael.Operation(ref.component("licence_tool"), "verify") {
    title = "Verify licence signature"
    statement = "Validates an Ed25519 signature over the entitlement payload."
    satisfies = [ref.requirement("release_integrity")]
}

# Bindings

impl.Bind(ref.component("magic_mcp_core")) {
    owns = [impl.glob("server/src/magic_mcp_core/**")]
}

impl.Bind(ref.component("mcp_tools")) {
    owns = [impl.glob("server/src/jgsc_sysmlv1_mcp/tools/**")]
}

impl.Bind(ref.component("sysmlv1_server")) {
    owns = [impl.glob("server/src/jgsc_sysmlv1_mcp/*.py")]
}

impl.Bind(ref.component("server_scripts")) {
    owns = [impl.glob("server/scripts/**")]
}

impl.Bind(ref.component("release_scripts")) {
    owns = [impl.glob("scripts/**")]
}

impl.Bind(ref.component("licence_tool")) {
    owns = [impl.glob("tools/**")]
}

impl.Bind(ref.component("magic_mcp_core").operation("problem_to_exception")) {
    code = [impl.symbol("problem_to_exception")]
    verified_by = [
        impl.symbol("test_404_problem_map_raises"),
        impl.symbol("test_error_key_raises"),
        impl.symbol("test_profile_unavailable_raises"),
    ]
    unverified = [
        impl.Gap {reason = "No dedicated test passes a non-dict problem payload directly to problem_to_exception."},
        impl.Gap {reason = "test_error_maps.py asserts base BridgeError on jgs-sysmlv1-bridge URIs absent from _TYPE_MAP; typed subclass dispatch is unverified."}
    ]
}

impl.Bind(ref.component("sysmlv1_server").operation("build_server")) {
    code = [impl.symbol("build_server")]
    verified_by = [
        impl.symbol("test_baseline_covers_head_tool_count"),
        impl.symbol("test_inventory_no_removals_or_signature_changes"),
        impl.symbol("test_m2_client_methods_distinct"),
    ]
}

impl.Bind(ref.component("licence_tool").operation("verify")) {
    code = [impl.symbol("verify")]
    unverified = [
        impl.Gap {reason = "No pytest module under server/tests exercises tools/verify_licence.py."}
    ]
}

impl.Bind(ref.invariant("malformed_problem_safe")) {
    unverified = [
        impl.Gap {reason = "No dedicated unit test passes a non-dict payload directly to problem_to_exception."}
    ]
}
