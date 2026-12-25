import unittest
import pyarrow as pa
from mcp_backtest.data.validation import validate_candles

class CandleValidation(unittest.TestCase):
    def test_valid_and_invalid(self):
        data = dict(timestamp=[60,120], open=[1.,2.], high=[2.,3.],
                    low=[0.,1.], close=[1.5,2.5], volume=[1,2])
        self.assertEqual(validate_candles(pa.table(data))["candles"], 2)
        for key, values in (("timestamp",[60,60]), ("high",[0.,3.]),
                            ("volume",[-1,2]), ("close",[float("nan"),2.5])):
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_candles(pa.table({**data,key:values}))
