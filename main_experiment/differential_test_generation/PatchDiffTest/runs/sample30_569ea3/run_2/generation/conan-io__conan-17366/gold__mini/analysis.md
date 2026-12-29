# Behavioral comparison

Patch 1 leaves dependency resolution unchanged: conflicting recipe option requests
are recorded, the graph is completed, and the graph printer emits a risk warning.
Patch 2 instead raises GraphOptionsConflictError at the first conflicting diamond
closure. Its string names the reused dependency, option, selected value, requesting
recipe and requested value, followed by consistency advice. The CLI catches this
exception, formats it via __str__, and exception_exit_error reports an error status.

Inputs: export dep/1.0 with Boolean option shared=False; export left/1.0 requiring
dep/1.0 with shared=False and right/1.0 requiring it with shared=True. A consumer
requiring left followed by right selects False first. A CLI graph-info invocation
should expose the warning-versus-error distinction and cover Cli.run,
Cli.exception_exit_error, and GraphOptionsConflictError.__str__ together.

The graph API reaches the changed _expand_require when right's dependency reuses
the dep node. With these conflicting requests and no profile override, Patch 1
returns a complete graph containing options_conflicts; Patch 2 raises. A direct
load_graph_consumer call can exercise this separately if needed.

A second distinct difference is profile precedence in conflict recording. With a
host-profile dep/*:shared=False override, both recipes resolve to False. Patch 1
still records the right recipe's raw True request as a conflict; Patch 2 merges
the matching profile option into the request first, and records no conflict. A
public GraphAPI.load_graph_consumer call and the returned graph.options_conflicts
can distinguish this without relying on CLI formatting.

Tests will share the CLI test across the three CLI/error-string targets to avoid
redundantly testing the same warning-versus-error distinction. A separate API test
will cover profile precedence. All recipes and profiles are local; no network or
binary builds are needed.

# Observations and final coverage

Observed with difftest: the CLI graph-info invocation succeeds on Patch 1 and
prints `WARN: risk: There are options conflicts in the dependency graph`.
Patch 2 returns 1 and prints `ERROR: Option conflict: dep/1.0:shared=False, but
right/1.0 requires shared=True.` followed by consistency advice. The shared CLI
test checks that observed status and diagnostic; it exercises all three CLI and
error-string targets in one invocation.

With the host-profile False override, Patch 1 returns a graph recording the
right/1.0 True request as a conflict against selected False. Patch 2 returns an
empty options_conflicts mapping. The API test asserts the latter observed value.
No assertions depend on recipe revision timestamps appearing in reference reprs.
