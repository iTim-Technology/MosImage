from __future__ import annotations

import time
import unittest
from threading import Event
from unittest.mock import patch

from app.idle import IdleUnloader
from app.jobs import JobManager
from tests.test_jobs import wait_for_status


class GpuIdleTimeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manager = JobManager()
        self.addCleanup(self.manager.shutdown)

    def test_a_running_gpu_job_is_not_idle_time(self) -> None:
        release = Event()
        job = self.manager.submit("text-to-image", lambda control: release.wait(2) and None)
        wait_for_status(self.manager, job.id, "running")
        self.assertIsNone(self.manager.gpu_idle_seconds())
        release.set()
        wait_for_status(self.manager, job.id, "completed")
        idle = self.manager.gpu_idle_seconds()
        self.assertIsNotNone(idle)
        self.assertLess(idle, 1.0)

    def test_idle_time_counts_from_the_end_of_the_last_gpu_job(self) -> None:
        clock = [100.0]
        with patch("app.jobs.monotonic", side_effect=lambda: clock[0]):
            job = self.manager.submit("text-to-image", lambda control: None)
            wait_for_status(self.manager, job.id, "completed")
            clock[0] = 160.0
            self.assertEqual(self.manager.gpu_idle_seconds(), 60.0)

    def test_selection_on_the_cpu_does_not_keep_the_models(self) -> None:
        clock = [100.0]
        with patch("app.jobs.monotonic", side_effect=lambda: clock[0]):
            manager = JobManager()
            self.addCleanup(manager.shutdown)
            clock[0] = 400.0
            job = manager.submit("select", lambda control: None)
            wait_for_status(manager, job.id, "completed")
            self.assertEqual(manager.gpu_idle_seconds(), 300.0)


class FakeLane:
    def __init__(self, idle: float | None) -> None:
        self.idle = idle
        self.queued: list = []

    def gpu_idle_seconds(self) -> float | None:
        return self.idle

    def run_gpu(self, fn) -> None:
        self.queued.append(fn)

    def drain(self) -> None:
        while self.queued:
            self.queued.pop(0)()


class IdleUnloaderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.loaded = True
        self.unloads = 0

    def unloader(self, lane: FakeLane) -> IdleUnloader:
        def unload() -> None:
            self.unloads += 1
            self.loaded = False
        return IdleUnloader(lane, lambda: self.loaded, unload, idle_seconds=600)

    def test_unloads_on_the_gpu_lane_after_the_idle_time(self) -> None:
        lane = FakeLane(idle=600)
        unloader = self.unloader(lane)
        self.assertTrue(unloader.check())
        self.assertEqual(self.unloads, 0)  # Queued behind GPU work, not run on the watch thread.
        lane.drain()
        self.assertEqual(self.unloads, 1)

    def test_keeps_the_models_before_the_idle_time(self) -> None:
        lane = FakeLane(idle=599)
        self.assertFalse(self.unloader(lane).check())
        self.assertEqual(lane.queued, [])

    def test_keeps_the_models_while_a_job_is_queued_or_running(self) -> None:
        lane = FakeLane(idle=None)
        self.assertFalse(self.unloader(lane).check())

    def test_an_edit_queued_after_the_check_keeps_the_models(self) -> None:
        lane = FakeLane(idle=600)
        unloader = self.unloader(lane)
        unloader.check()
        lane.idle = None
        lane.drain()
        self.assertEqual(self.unloads, 0)
        lane.idle = 600
        self.assertTrue(unloader.check())  # The next check tries again.

    def test_does_nothing_when_no_model_is_loaded(self) -> None:
        self.loaded = False
        lane = FakeLane(idle=10_000)
        self.assertFalse(self.unloader(lane).check())

    def test_queues_one_unload_at_a_time(self) -> None:
        lane = FakeLane(idle=600)
        unloader = self.unloader(lane)
        unloader.check()
        self.assertFalse(unloader.check())
        self.assertEqual(len(lane.queued), 1)

    def test_watch_thread_checks_until_stopped(self) -> None:
        lane = FakeLane(idle=600)
        unloader = IdleUnloader(lane, lambda: True, lambda: None, idle_seconds=600, interval=0.01)
        unloader.start()
        deadline = time.monotonic() + 2
        while not lane.queued and time.monotonic() < deadline:
            time.sleep(0.01)
        unloader.stop()
        self.assertEqual(len(lane.queued), 1)


if __name__ == "__main__":
    unittest.main()
