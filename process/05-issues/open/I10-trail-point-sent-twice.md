# I10 A page that joins at the wrong moment gets one trail point twice

**Date Created:** 2026-12-23

## Symptom

`dome_viz/run_history.py` promises a joining page "no point sent to it
twice". One point can be. Nothing is lost and nothing shows on the page.

## What has been checked (2026-12-23)

Read from the code; **not reproduced**.

* `BridgeNode.feed` adds the point and takes the delta under the lock, then
  broadcasts after releasing it.
* A page connecting in between takes its snapshot, which already has the
  point, and is added to the server's page list.
* The broadcast is queued for the list as it is when it runs, so the new
  page gets the delta too. The same holds for the graphs' points.

## Theory and proposed fix

Low priority. Either correct the docstring, or have the page drop a delta
point equal to its last point.

## Test

* None practical for the race itself; a page-side test if the page is
  changed.
