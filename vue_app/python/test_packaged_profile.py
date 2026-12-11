"""Retry transient Windows sharing locks without hiding verification failures."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

spec = importlib.util.spec_from_file_location('packaged_test_profile', Path(__file__).resolve().parents[1] / 'scripts' / 'packaged_test_profile.py')
profile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile)


def sharing_error():
    error = PermissionError('worker.log is still open')
    error.winerror = 32
    return error


class PackagedProfileTests(unittest.TestCase):
    def test_retries_sharing_locks_until_worker_releases_log(self):
        directory = Mock()
        directory.name = 'test-profile'
        directory.cleanup.side_effect = [sharing_error(), sharing_error(), None]
        with patch.object(profile.tempfile, 'TemporaryDirectory', return_value=directory), patch.object(profile.time, 'sleep') as sleep:
            with profile.temporary_profile() as name:
                self.assertEqual(name, directory.name)
            self.assertEqual(directory.cleanup.call_count, 3)
            self.assertEqual(sleep.call_count, 2)

    def test_permanent_sharing_lock_still_fails(self):
        directory = Mock()
        directory.cleanup.side_effect = sharing_error()
        with patch.object(profile.tempfile, 'TemporaryDirectory', return_value=directory), patch.object(profile.time, 'sleep') as sleep:
            with self.assertRaises(PermissionError), profile.temporary_profile():
                pass
            self.assertEqual(directory.cleanup.call_count, 51)
            self.assertEqual(sleep.call_count, 50)

    def test_other_cleanup_errors_are_not_retried(self):
        directory = Mock()
        directory.cleanup.side_effect = PermissionError('access denied')
        with patch.object(profile.tempfile, 'TemporaryDirectory', return_value=directory), patch.object(profile.time, 'sleep') as sleep:
            with self.assertRaises(PermissionError), profile.temporary_profile():
                pass
            directory.cleanup.assert_called_once()
            sleep.assert_not_called()

    def test_verification_failure_is_preserved_after_cleanup(self):
        directory = Mock()
        with patch.object(profile.tempfile, 'TemporaryDirectory', return_value=directory):
            with self.assertRaisesRegex(AssertionError, 'verification failed'), profile.temporary_profile():
                raise AssertionError('verification failed')
            directory.cleanup.assert_called_once()
