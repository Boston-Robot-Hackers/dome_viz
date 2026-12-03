---
version: "1.0"
generated: "2026-12-02"
---

# nav_inputs: Nav2 messages in, plain values out

`nav_inputs` is the thin **ROS side of F04**. Three small functions take a message type and return the plain values `nav_state` wants. It is kept out of `bridge_node` so that file does not keep growing, and so each conversion can be tested with a hand-built message and no running node.

## Where it sits

```mermaid
flowchart LR
    A[GoalStatusArray] --> G[goals_of]
    P[Path] --> L[plan_points_of]
    S[String JSON] --> X[explore_state_of]
    G -- list of GoalData --> N[NavState.on_status]
    L -- (x, y) list or None --> M[NavState.on_plan]
    X -- state string --> O[NavState.on_explore]
```

The bridge subscribes, calls one converter per message, and feeds the result to `view.nav`. This module imports message types, so unlike `nav_state` it is not pure; it does import `nav_state`'s `ACTIVE` and `GoalData`, so the dependency runs one way.

## Goal states: many statuses, four meanings

Nav2's `GoalStatus` has seven codes, and the page needs only four states. A table does the mapping.

```python
STATE_OF_STATUS = {
    GoalStatus.STATUS_ACCEPTED: ACTIVE,
    GoalStatus.STATUS_EXECUTING: ACTIVE,
    GoalStatus.STATUS_CANCELING: ACTIVE,
    GoalStatus.STATUS_SUCCEEDED: "succeeded",
    GoalStatus.STATUS_CANCELED: "cancelled",
    GoalStatus.STATUS_ABORTED: "aborted",
}
```

**Accepted, executing and canceling all count as active**: the robot is still on that goal until the cancel completes. Marking *canceling* as an ending would announce the end a moment early.

`STATUS_UNKNOWN` carries no goal state, so such an entry is filtered out rather than guessed at.

## The status list

Each entry becomes a `GoalData` of id, stamp and state. The 16-byte UUID is turned into hex so it can be compared and hashed as a string, and the stamp is folded to float seconds.

```python
GoalData(
    goal_id=bytes(entry.goal_info.goal_id.uuid).hex(),
    stamp_s=entry.goal_info.stamp.sec + entry.goal_info.stamp.nanosec * 1e-9,
    state=STATE_OF_STATUS[entry.status],
)
```

The **whole list** goes on, not just the newest entry. Choosing the newest by stamp is `nav_state`'s rule, so the converter stays a plain translation. The topic is transient local, so a late subscriber gets the last list at once, which is why `nav_state` must ignore endings of goals it never saw running.

## The plan: refuse, do not guess

`/plan` was seen in `map` (TF04.0), and `nav_state` treats its points as `map` metres. A plan in another frame would draw in the wrong place, so it is **refused rather than transformed by guess**.

```python
def plan_points_of(path: Path) -> list | None:
    if path.poses and path.header.frame_id != MAP_FRAME:
        return None
    return [(pose.pose.position.x, pose.pose.position.y) for pose in path.poses]
```

The distinction matters: `None` means *wrong frame, log it once*, while `[]` means *an empty plan*, which is legitimate and passes the frame check because there is nothing to misplace. Only x and y are kept; the page is 2D.

## The explorer's state

The explorer publishes JSON as a `String` at about 1 Hz. The converter extracts `state` and turns every way that can go wrong into one error type.

```python
except (json.JSONDecodeError, KeyError, TypeError) as error:
    raise ValueError(f"not explorer status JSON: {message.data!r}") from error
```

- **Not JSON** gives `JSONDecodeError`.
- **JSON without `state`** gives `KeyError`.
- **JSON that is not an object** (a list or a number) gives `TypeError`.

The bridge needs to catch only `ValueError` to log and skip, and the original error stays chained for debugging.

## Observations

- **`STATE_OF_STATUS[entry.status]` raises `KeyError` for a code outside the table.** The unknown case is filtered, but a future Nav2 status code would break the whole callback; `.get` with a skip would be safer.
- **A refused plan returns `None`, but the caller must remember to log it only once.** That policy lives in the bridge, away from the rule that causes it; a small named exception or a result type would keep it together.
- **`explore_state_of` does not check that `state` is a string.** A JSON `{"state": 5}` passes through and simply never equals `"EXPL"`.
- **Frame comparison is exact.** A leading slash or a namespaced `map` would be refused; likely fine today, but worth a test if the robot is ever namespaced.
