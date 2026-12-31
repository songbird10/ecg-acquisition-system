"""Run from the repository root with python software/test_dashboard.py."""
from io import StringIO
import unittest

import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest

from ecg_simulator_and_processor import process, simulate


class DashboardTest(unittest.TestCase):
    def test_replay_and_export(self):
        app = AppTest.from_file("dashboard.py", default_timeout=90).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "71.8 BPM")
        app.toggle[0].set_value(False).run()
        self.assertFalse(app.exception)
        from ecg_record import build_record
        t, raw, _ = simulate()
        frame, peaks = build_record(t, raw, True, True)
        exported = pd.read_csv(StringIO(frame.to_csv(index=False)))
        expected, reference, rr, _ = process(raw)
        np.testing.assert_allclose(exported.output_mV, expected, atol=1e-12)
        np.testing.assert_array_equal(exported.index[exported.r_peak], reference)
        np.testing.assert_allclose(exported.rr_ms.dropna(), rr * 1000)
        self.assertEqual(len(exported), 3000)
        app.slider[1].set_value(.4)
        for box in app.checkbox:
            box.uncheck()
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertTrue(app.warning)


if __name__ == "__main__":
    unittest.main()
