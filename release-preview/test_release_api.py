import unittest
from unittest.mock import patch
from release_api import evaluate

class ReleaseTests(unittest.TestCase):
    def test_missing_acceptance(self):
        with patch("release_api.subprocess.run") as run:
            code, body = evaluate({"fixture_id":"missing-acceptance"})
            self.assertEqual(code,200)
            self.assertEqual(body["status"],"WITHHELD_NOT_RUN")
            self.assertIsNone(body["receipt"])
            run.assert_not_called()
    def test_invalid(self):
        for request in (None, {}, {"fixture_id":[]}, {"fixture_id":"../x"}, {"fixture_id":"complete","command":"x"}):
            with self.subTest(request=request):
                self.assertEqual(evaluate(request)[0],400)
    def test_unavailable(self):
        with patch.dict("os.environ",{},clear=True):
            code,body=evaluate({"fixture_id":"complete"})
            self.assertEqual(code,503)
            self.assertIsNone(body["receipt"])
            self.assertEqual(body["authority"],"NONE")
if __name__=="__main__":
    unittest.main()
