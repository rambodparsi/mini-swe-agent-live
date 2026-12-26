# Patch comparison

## shuffle_down
Both patches call `self.clients.shuffle_down()` when there are clients and then
request `group.layout_all()`. Empty layouts do nothing in both. Patch 1 adds only
a docstring relative to Patch 2. No semantic difference is apparent for any
supported client list or focus position, so no distinguishing test is planned.

## shuffle_up
Both patches call `self.clients.shuffle_up()` when there are clients and then
request `group.layout_all()`. Empty layouts do nothing in both. Patch 1 adds only
a docstring relative to Patch 2. No semantic difference is apparent for any
supported client list or focus position, so no distinguishing test is planned.

## rotate_down
Patch 1 adds an exposed command which rotates the final client to the first
position and requests a relayout when the layout is nonempty. Patch 2 adds no
such method or command. A layout with three named clients reveals both the
availability distinction and the rotation's observable order via `info()`.
The test will invoke the public method, not the client-list helper.

## rotate_up
Patch 1 adds an exposed command which rotates the first client to the final
position and requests a relayout when the layout is nonempty. Patch 2 adds no
such method or command. Three named clients reveal this opposite-direction
rotation through `info()`, whereas Patch 2 cannot perform the invocation.

## Validation plan
Use public layout construction, cloning, client insertion, exposed commands,
and layout information. A minimal group and client stand-in may provide the
external objects accepted by these public APIs; do not replace project code.
First observe the resulting orders under difftest, then assert only observed
results. No tests will distinguish the shuffles by documentation or source.

## Observed results
Difftest confirmed that adding alpha, beta, gamma through `add_client` produces
client order gamma, beta, alpha. Under Patch 1, `rotate_down` produces alpha,
gamma, beta and `rotate_up` produces beta, alpha, gamma. Each calls the supplied
group's `layout_all` once. Under Patch 2 both invocations raise AttributeError
because the methods are absent. Final tests assert these observed Patch 1
results and fail on Patch 2 at the public method invocation.
