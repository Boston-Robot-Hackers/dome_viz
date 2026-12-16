#!/usr/bin/env python3
# survey — Start and Stop survey on the explorer's action, for the command bank (F19)
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-16
# Updated: 2026-12-16
# Open Source Under MIT license
"""Starts, follows and stops the explorer's survey, on the bridge's node (F19).

- **Built only with teleop on**, for Go to's reason: the page has no login, and
  a survey moves the robot with nobody holding a control.
- **Start sends a goal** to `/explore_area` with an empty `map_name`, the running
  session's map, as `dm explore-start` does. **Stop cancels every goal** on the
  action (an empty cancel request), so it also ends a survey another client
  started; the explorer runs one at a time (TF19.1).
- **It follows any survey**, not only its own: the action's status and feedback
  topics carry every goal. When a goal stops being active, its result is asked
  for, to tell done from blocked (both end as "succeeded").
- **A stop cancels a survey this bridge started** (user, 2026-12-16), so Release
  doesn't send the robot off again. The cancel is repeated with each `/stop`
  heard, about once a second, while that survey is still active.
- **The page is told** at every tick while a survey runs, and on any change
  otherwise. `survey_state` decides; this module only feeds it and acts.

The server's callback only leaves the command under the lock; `tick`, on the
node's timer, acts on it.
"""

import threading
import time
from collections.abc import Callable

from action_msgs.msg import GoalStatusArray
from action_msgs.srv import CancelGoal
from dome_nav_msgs.action import ExploreArea
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.qos import qos_profile_action_status_default
from std_msgs.msg import Bool

from dome_viz.robot_controls import STOP_TOPIC
from dome_viz.survey_state import OUTCOME_NAMES, SurveyState

ACTION_NAME = "/explore_area"
STATUS_TOPIC = f"{ACTION_NAME}/_action/status"
FEEDBACK_TOPIC = f"{ACTION_NAME}/_action/feedback"
CANCEL_SERVICE = f"{ACTION_NAME}/_action/cancel_goal"
RESULT_SERVICE = f"{ACTION_NAME}/_action/get_result"
TICK_PERIOD_S = 0.5


def goal_hex(uuid) -> str:
    return bytes(uuid.uuid).hex()


class Survey:
    """The survey for the pages; see the module docstring.

    `lock` is the bridge's; `broadcast` sends a list of page messages.
    """

    def __init__(self, node: Node, lock: threading.Lock, broadcast: Callable):
        self.node = node
        self.lock = lock
        self.broadcast = broadcast
        self.state = SurveyState()
        self.wanted: str | None = None
        self.last_message: dict | None = None
        self.action = ActionClient(node, ExploreArea, ACTION_NAME)
        self.canceller = node.create_client(CancelGoal, CANCEL_SERVICE)
        self.results = node.create_client(
            ExploreArea.Impl.GetResultService, RESULT_SERVICE
        )
        node.create_subscription(
            GoalStatusArray,
            STATUS_TOPIC,
            self.take_statuses,
            qos_profile_action_status_default,
        )
        node.create_subscription(
            ExploreArea.Impl.FeedbackMessage, FEEDBACK_TOPIC, self.take_feedback, 10
        )
        node.create_subscription(Bool, STOP_TOPIC, self.take_stop, 10)
        node.create_timer(TICK_PERIOD_S, self.tick)

    def on_command(self, page: object, name: str) -> None:
        """The server's thread: only leave the command, never act."""
        with self.lock:
            self.wanted = name

    def message(self) -> dict:
        """The survey for a page that just opened; call under the lock."""
        return self.state.message(time.monotonic())

    def tick(self) -> None:
        is_up = self.action.server_is_ready()
        with self.lock:
            self.state.take_server(is_up, time.monotonic())
            wanted, self.wanted = self.wanted, None
            refusal = self.state.start_refusal()
            has_run = self.state.run is not None
        if wanted == "start_survey":
            self.start(refusal)
        elif wanted == "stop_survey":
            self.stop(has_run)
        self.tell_pages()

    def start(self, refusal: str | None) -> None:
        if refusal is not None:
            self.node.get_logger().warning(f"ignoring Start survey: {refusal}")
            return
        sent = self.action.send_goal_async(ExploreArea.Goal(map_name=""))
        sent.add_done_callback(self.take_handle)
        self.node.get_logger().info("a page started a survey")

    def stop(self, has_run: bool) -> None:
        if not has_run:
            self.node.get_logger().warning("ignoring Stop survey: no survey is running")
            return
        self.cancel_all()
        self.node.get_logger().info("a page stopped the survey")

    def cancel_all(self) -> None:
        if not self.canceller.service_is_ready():
            self.node.get_logger().warning(
                "cannot cancel the survey: the explorer is not answering"
            )
            return
        self.canceller.call_async(CancelGoal.Request())  # empty: every goal

    def take_handle(self, sent) -> None:
        handle = sent.result()
        if not handle.accepted:
            self.node.get_logger().warning("the explorer refused the survey")
            return
        with self.lock:
            self.state.our_goals.add(goal_hex(handle.goal_id))

    def take_statuses(self, message: GoalStatusArray) -> None:
        pairs = [
            (goal_hex(status.goal_info.goal_id), status.status)
            for status in message.status_list
        ]
        with self.lock:
            finished = self.state.take_statuses(pairs, time.monotonic())
        for goal in finished:
            self.ask_result(goal)

    def ask_result(self, goal: str) -> None:
        request = ExploreArea.Impl.GetResultService.Request()
        request.goal_id.uuid = list(bytes.fromhex(goal))
        answer = self.results.call_async(request)
        answer.add_done_callback(lambda done: self.take_result(goal, done))

    def take_result(self, goal: str, done) -> None:
        response = done.result()
        if response is None:
            self.node.get_logger().warning(f"no result for survey {goal[:8]}")
            return
        if response.result.outcome not in OUTCOME_NAMES:
            self.node.get_logger().warning(
                f"survey {goal[:8]} ended with an outcome this viewer doesn't "
                f"know: {response.result.outcome}"
            )
            return
        with self.lock:
            self.state.take_result(
                goal, response.status, response.result.outcome, time.monotonic()
            )
        self.tell_pages()

    def take_feedback(self, message) -> None:
        feedback = message.feedback
        with self.lock:
            self.state.take_feedback(
                goal_hex(message.goal_id),
                feedback.frontiers_remaining,
                feedback.explored_area_m2,
            )

    def take_stop(self, message: Bool) -> None:
        with self.lock:
            self.state.is_stopped = message.data
            is_ours_running = message.data and self.state.is_ours()
        if is_ours_running:
            self.node.get_logger().info("the stop cancels the survey")
            self.cancel_all()

    def tell_pages(self) -> None:
        with self.lock:
            message = self.state.message(time.monotonic())
        if message["run"] is not None or message != self.last_message:
            self.last_message = message
            self.broadcast([message])
