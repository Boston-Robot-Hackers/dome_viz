#!/usr/bin/env python3
# conftest — keeps the test run off the robot's ROS network
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-11-30
# Updated: 2026-11-30
# Open Source Under MIT license
"""Puts every test on its own ROS domain, before anything initialises rclpy.

The tests may run on the robot's own computer while its drivers are up, and
some of them publish velocity commands on `/cmd_vel`. On the robot's domain
those would move the real robot. A domain nothing else uses, kept to this
machine, means a test's messages reach only the test's own nodes.
"""

import os

TEST_DOMAIN_ID = "97"

os.environ["ROS_DOMAIN_ID"] = TEST_DOMAIN_ID
os.environ["ROS_AUTOMATIC_DISCOVERY_RANGE"] = "LOCALHOST"
