# Makefile — commands for using dome_viz
#
# Only tool targets live here: what a user of the app runs. Development
# commands (build, tests, ruff) are in CLAUDE.md's Commands section.
#
# view and replay differ in their clock, and mixing them up fails silently
# (no robot drawn): the live robot needs wall time, a bag needs sim time.
#
# The targets source the workspace themselves, so they work in a terminal that
# has not, and from any directory: make -C ~/ros2_ws/src/dome_viz view

SHELL := /bin/bash
WORKSPACE := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)
SETUP := $(WORKSPACE)/install/setup.bash

define source_workspace
test -e "$(SETUP)" || { echo "No $(SETUP). Build the workspace first:"; \
	echo "cd $(WORKSPACE) && colcon build --packages-select dome_viz"; exit 1; }; \
source "$(SETUP)"
endef

define refuse_if_clock
if ros2 topic list 2>/dev/null | grep -qx /clock; then \
	echo "Something is publishing /clock (a bag replay?)."; \
	echo "make $@ is for the live robot. Use: make stop; make replay BAG=<bag>"; \
	exit 1; fi
endef

.PHONY: help

.DEFAULT_GOAL := help

help: ## List targets
	@awk 'BEGIN {FS = ":.*## "} \
		/^[a-zA-Z_-]+:.*## / {printf "  %-8s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

.PHONY: view drive replay stop

view: ## LIVE ROBOT only, on wall time. For a bag use make replay
	@$(source_workspace); $(refuse_if_clock); \
	bl dome_viz remote.launch.py

drive: ## LIVE ROBOT, as view, plus the arrows: anyone with the page can drive
	@$(source_workspace); $(refuse_if_clock); \
	bl dome_viz remote.launch.py --teleop True

# The bracketed first letters stop pkill matching the shell that runs it,
# which otherwise kills this recipe mid-way.
stop: ## Stop the viewer and any bag replay, and free the port
	@pkill -f "[l]ib/dome_viz/bridge_node" || true
	@pkill -f "[d]ome_viz.*remote\.launch\.py" || true
	@pkill -f "[r]os2 bag play" || true
	@sleep 1
	@ss -ltn | grep -q ":8080" && echo "WARNING: 8080 still held" || echo "stopped; 8080 free"

replay: ## BAG REPLAY, on sim time: make replay BAG=~/.dome/bags/viz01
	@test -n "$(BAG)" || { echo "Say which bag: make replay BAG=~/.dome/bags/viz01"; exit 1; }
	@test -e "$(BAG)" || { echo "No bag at $(BAG)"; exit 1; }
	@if pgrep -f "[l]ib/dome_viz/bridge_node" >/dev/null || pgrep -f "[r]os2 bag play" >/dev/null; then \
		echo "A viewer or a bag is already running; two at once confuse the clock (I02)."; \
		echo "Run make stop first."; exit 1; fi
	@echo "Replaying $(BAG) on sim time. Ctrl+C stops both."
	@$(source_workspace); \
	bl dome_viz remote.launch.py --sim_time True --replay True & \
	sleep 4 && ros2 bag play $(BAG) --clock; kill %1
