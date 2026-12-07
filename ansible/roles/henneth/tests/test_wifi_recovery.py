import importlib.machinery
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

script = Path(__file__).resolve().parents[1] / 'files' / 'henneth-wifi-recovery'
loader = importlib.machinery.SourceFileLoader('recovery', str(script))
spec = importlib.util.spec_from_loader(loader.name, loader)
recovery = importlib.util.module_from_spec(spec)
loader.exec_module(recovery)


class RecoveryTests(unittest.TestCase):
    def test_escalation_and_cooldowns(self):
        state = {}
        actions = []
        for check in range(1, 21):
            action = recovery.decide(state, False, check * 30)
            if action:
                actions.append((check, action))
        self.assertEqual(actions, [(3, 'reconnect'), (10, 'manager'), (13, 'reconnect'), (20, 'adapter')])
        for check in range(21, 140):
            self.assertNotEqual(recovery.decide(state, False, check * 30), 'adapter')
        self.assertEqual(recovery.decide(state, False, 140 * 30), 'adapter')

    def test_does_not_interrupt_an_active_connection_attempt(self):
        class Status:
            returncode = 0
            def __init__(self, value):
                self.stdout = value
        for code in (40, 50, 60, 70, 80, 90):
            self.assertTrue(recovery.is_activating(Status(f'{code} (connecting)')))
        for code in (20, 30, 100, 110, 120):
            self.assertFalse(recovery.is_activating(Status(f'{code} (state)')))
        self.assertFalse(recovery.is_activating(None))
        self.assertFalse(recovery.is_activating(Status('invalid')))

    def test_main_defers_reconnect_during_activation(self):
        from types import SimpleNamespace
        calls = []
        def fake_command(args, timeout=35):
            calls.append(args)
            if args[0].endswith('systemctl'):
                return SimpleNamespace(returncode=0, stdout='')
            if 'radio' in args:
                return SimpleNamespace(returncode=0, stdout='enabled')
            return SimpleNamespace(returncode=0, stdout='50 (config)')
        args = ['watchdog', '--interface', 'wlan0', '--profile', 'wifi', '--pci', '0000:00:14.3']
        with patch('sys.argv', args), patch.object(recovery, 'ensure_bound'), \
             patch.object(recovery, 'command', side_effect=fake_command), \
             patch.object(recovery.Path, 'exists', return_value=True), \
             patch.object(recovery, 'read_state', return_value={'failures': 2}), \
             patch.object(recovery, 'save_state') as save:
            recovery.main()
        self.assertEqual(save.call_args.args[0]['failures'], 3)
        self.assertNotIn('last_reconnect', save.call_args.args[0])
        self.assertFalse(any('up' in call and 'connection' in call for call in calls))

    def test_recovery_clears_failure_streak_but_not_cooldowns(self):
        state = {'failures': 20, 'last_adapter': 100}
        self.assertIsNone(recovery.decide(state, True, 200))
        self.assertEqual(state, {'failures': 0, 'last_adapter': 100})
        self.assertIsNone(recovery.decide(state, False, 201))

    def test_state_file_is_atomically_replaced(self):
        with tempfile.TemporaryDirectory() as directory:
            state_file = Path(directory) / 'state.json'
            with patch.object(recovery, 'STATE', state_file):
                recovery.save_state({'failures': 3})
                self.assertEqual(recovery.read_state(), {'failures': 3})
                self.assertFalse(state_file.with_suffix('.tmp').exists())

    def test_unbound_device_is_rebound(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pci = root / 'pci'
            driver = root / 'driver'
            (pci / '0000:00:14.3').mkdir(parents=True)
            driver.mkdir()
            (driver / 'bind').touch()
            with patch.object(recovery, 'PCI', pci), patch.object(recovery, 'DRIVER', driver), patch.object(recovery, 'command'):
                recovery.ensure_bound('0000:00:14.3')
            self.assertEqual((driver / 'bind').read_text(), '0000:00:14.3')


if __name__ == '__main__':
    unittest.main()
