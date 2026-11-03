"""Retained SHARC research: per-track retirement and bounded fade cost."""
from pathlib import Path
import struct
import tempfile
import unittest

from x0x import sharc_field808 as dsp


class ChokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory(prefix='x0x-choke-')
        cls.receipt, cls.artifact = dsp.build(Path(cls.folder.name))

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def runner(self):
        return dsp.Runner(self.receipt, self.artifact)

    def test_both_models_retire_only_the_owning_track_with_a_bounded_ramp(self):
        for model in (0, 32512):
            with self.subTest(model=model):
                mixed, other = self.runner(), self.runner()
                for b in range(200):
                    previous, _ = mixed.call(12345, 17001, b == 0, model=model, track=3)
                    self.assertEqual(mixed.call(32512, 32512, b == 0, slot=15,
                                                model=model, track=7)[0],
                                     other.call(32512, 32512, b == 0, slot=15,
                                                model=model, track=7)[0])
                mixed.call(16384, 16384, True, slot=1, model=model, track=3)
                tail = []
                for _ in range(4):
                    y, count = mixed.call(12345, 17001, model=model, track=3)
                    tail.extend(y)
                    self.assertLess(count, 600)
                    self.assertEqual(mixed.call(32512, 32512, slot=15, model=model, track=7)[0],
                                     other.call(32512, 32512, slot=15, model=model, track=7)[0])
                for i, y in enumerate(tail):
                    expected = struct.unpack('<f', struct.pack('<f', previous[-1]*(127-i)/128))[0]
                    self.assertEqual(y, expected)
                for _ in range(8):
                    y, count = mixed.call(12345, 17001, model=model, track=3)
                    self.assertEqual(y, (0.,)*32)
                    self.assertLess(count, 400)
                mixed.check_tables()

    def test_sixteen_allocated_slots_leave_one_renderer_per_track(self):
        for models in ((0, 0), (32512, 32512), (0, 32512)):
            with self.subTest(models=models):
                runner = self.runner()
                for slot in range(16):
                    track = slot % 2
                    runner.call(16384, 16384, True, slot=slot, model=models[track], track=track)
                    for old in range(slot):
                        runner.call(16384, 16384, slot=old, model=models[old % 2], track=old % 2)
                for _ in range(4):
                    for slot in range(16):
                        runner.call(16384, 16384, slot=slot, model=models[slot % 2], track=slot % 2)
                alive = [v for v in range(16)
                         if runner.core.peek(self.receipt['state_base'] + v*dsp.STATE_BYTES + 500) == 0]
                self.assertEqual(alive, [14, 15])
                for slot in range(14):
                    self.assertEqual(runner.call(16384, 16384, slot=slot, model=models[slot % 2],
                                                 track=slot % 2)[0], (0.,)*32)
                # Component instructions for two live engines plus fourteen retired slots.
                for block in range(200):
                    total = sum(runner.call(16384, 16384, slot=slot,
                                           model=models[slot % 2], track=slot % 2)[1]
                                for slot in range(16))
                    self.assertLess(total, 90000, (models, block, total))

    def test_invalid_attack_or_missing_owner_cannot_choke_another_voice(self):
        runner = self.runner()
        runner.call(16384, 16384, True, track=3)
        base = self.receipt['state_base']
        before = [runner.core.peek(base + i) for i in range(0, dsp.STATE_BYTES, 4)]
        self.assertEqual(runner.call(16384, 16384, True, slot=1, model=32512,
                                     attack=32513, track=3)[0], (0.,)*32)
        self.assertEqual(before, [runner.core.peek(base+i) for i in range(0, dsp.STATE_BYTES, 4)])
        for tag in (None, -1, 16):
            runner.call(16384, 16384, True, slot=1, track=tag)
            self.assertEqual(before, [runner.core.peek(base+i) for i in range(0, dsp.STATE_BYTES, 4)])
