#!/usr/bin/env python
# Licensed to Cloudera, Inc. under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  Cloudera, Inc. licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import logging
import sys
from io import StringIO

import pytest

import desktop.log
from desktop.conf import DATABASE_LOGGING


@pytest.fixture
def root_console_handler(monkeypatch):
  """Replace the root logger handlers with a single console handler."""
  root_logger = logging.getLogger()
  root_level = root_logger.level
  handler = logging.StreamHandler(sys.stdout)
  monkeypatch.setattr(root_logger, "handlers", [handler])

  yield handler

  root_logger.setLevel(root_level)


def test_find_console_stream_handler_returns_handler(root_console_handler):
  assert desktop.log._find_console_stream_handler(logging.getLogger()) is root_console_handler


@pytest.mark.parametrize("env_level, console_level", [(None, logging.INFO), ("WARNING", logging.WARNING)])
def test_basic_logging_keeps_root_at_debug_with_console_handler(monkeypatch, tmp_path, root_console_handler, env_level, console_level):
  monkeypatch.delenv("DESKTOP_DEBUG", raising=False)
  monkeypatch.delenv("DESKTOP_LOGLEVEL", raising=False)
  if env_level:
    monkeypatch.setenv("DESKTOP_LOGLEVEL", env_level)

  monkeypatch.setattr(desktop.log, "FORCE_DEBUG", False)
  monkeypatch.setattr(desktop.log, "_log_dir", None)
  # The console handler is already attached, and the real fileConfig() would disable the existing loggers.
  monkeypatch.setattr(desktop.log, "_read_log_conf", lambda proc_name, log_dir: StringIO())
  monkeypatch.setattr(logging.config, "fileConfig", lambda conf: None)
  reset = DATABASE_LOGGING.set_for_testing(True)

  try:
    desktop.log.basic_logging("test", str(tmp_path))

    assert logging.getLogger().level == logging.DEBUG
    assert root_console_handler.level == console_level
    # Audit events are logged at DEBUG and the audit logger inherits its level from the root logger.
    assert logging.getLogger("audit").getEffectiveLevel() == logging.DEBUG
  finally:
    reset()
