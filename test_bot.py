"""Offline tests: no network, no Claude calls, no account. Run: python test_bot.py"""
import os, pathlib, random, subprocess, sys, tempfile, unittest
from unittest import mock

os.environ["LEDGER"] = str(pathlib.Path(tempfile.mkdtemp()) / "ledger.csv")
os.environ["METACULUS_TOKEN"] = "test-value"
import bot


def num(lo=0, hi=100, zero=None, lower=False, upper=True, n=200, t="numeric"):
    return {"id": 1, "post_id": 9, "type": t, "title": "x", "inbound_outcome_count": n, "open_lower_bound": lower,
            "open_upper_bound": upper, "scaling": {"range_min": lo, "range_max": hi, "zero_point": zero}}


BIN = {"id": 7, "post_id": 8, "type": "binary", "title": "b"}


class Cdf(unittest.TestCase):
    def check(self, cdf, q):
        n = q["inbound_outcome_count"]
        self.assertEqual(len(cdf), n + 1)
        steps = [b - a for a, b in zip(cdf, cdf[1:])]
        self.assertGreaterEqual(min(steps), 0.01 / n - 1e-9)
        self.assertLessEqual(max(steps), 0.2 * 200 / n + 1e-6)
        self.assertTrue(cdf[0] >= 0.001 - 1e-9 if q["open_lower_bound"] else cdf[0] == 0)
        self.assertTrue(cdf[-1] <= 0.999 + 1e-9 if q["open_upper_bound"] else cdf[-1] == 1)

    def test_random_shapes_always_valid(self):
        random.seed(3)
        for _ in range(4000):
            q = num(lower=random.random() < .5, upper=random.random() < .5, n=random.choice([200, 200, 10, 41]),
                    zero=random.choice([None, None, -5]))
            c, w = random.uniform(-40, 140), random.choice([0, .01, 1, 20, 200])
            self.check(bot.make_cdf(sorted(random.gauss(c, w) for _ in range(7)), q), q)

    def test_median_lands_where_asked(self):
        cdf = bot.make_cdf([20, 25, 32, 40, 48, 55, 60], num())
        self.assertAlmostEqual(cdf[80], 0.5, delta=0.01)

    def test_mass_above_an_open_top(self):
        self.assertLess(bot.make_cdf([80, 90, 100, 120, 140, 160, 170], num())[-1], 0.35)

    def test_dates(self):
        q = num(1767225600, 1798761600, t="date")
        self.check(bot.make_cdf([f"2026-0{m}-01" for m in range(2, 9)], q), q)

    def test_unordered_is_rejected(self):
        with self.assertRaises(ValueError):
            bot.make_cdf([5, 4, 3, 2, 1, 0, -1], num())


class Flow(unittest.TestCase):
    def setUp(self):
        bot.LEDGER.unlink(missing_ok=True)

    def run_one(self, answer, api=None):
        with mock.patch.object(bot, "ask", return_value=(answer, 0.3, {})), mock.patch.object(bot, "api", api or mock.Mock()) as m:
            return bot.forecast(dict(BIN), "minibench", True, False), m

    def test_posts_forecast_then_comment(self):
        s, m = self.run_one({"probability": 1.0, "rationale": "why"})
        self.assertEqual(s, "submitted")
        self.assertEqual(m.call_args_list[0].kwargs["body"], [{"question": 7, "source": "api", "probability_yes": 0.98}])
        self.assertEqual(m.call_args_list[1].kwargs["body"]["on_post"], 8)
        self.assertTrue(m.call_args_list[1].kwargs["body"]["is_private"])

    def test_three_runs_are_averaged_and_one_may_fail(self):
        a = [({"probability": .2, "rationale": "x"}, .1, {}), RuntimeError("timeout"), ({"probability": .4, "rationale": "y"}, .1, {})]
        with mock.patch.object(bot, "ask", side_effect=a), mock.patch.object(bot, "api") as m:
            self.assertEqual(bot.forecast(dict(BIN), "spring-futureeval-2027", True, False), "submitted")
        self.assertAlmostEqual(m.call_args_list[0].kwargs["body"][0]["probability_yes"], 0.3)
        self.assertEqual(bot.rows()[-1]["cost_usd"], "0.2000")

    def test_average_of_cdfs_stays_valid(self):
        q = num()
        both = bot.average([{"continuous_cdf": bot.make_cdf(v, q)} for v in ([1, 2, 3, 4, 5, 6, 7], [50, 60, 70, 80, 90, 99, 120])])
        Cdf.check(self, both["continuous_cdf"], q)

    def test_no_answer_posts_nothing(self):
        s, m = self.run_one(None)
        self.assertEqual((s, m.call_count), ("failed", 0))

    def test_ledger_never_holds_a_forecast(self):
        self.run_one({"probability": 0.4321, "rationale": "secret"})
        text = bot.LEDGER.read_text()
        self.assertNotIn("0.4321", text)
        self.assertNotIn("secret", text)

    def test_answered_questions_are_skipped(self):
        self.assertEqual(list(bot.unpack({"id": 1, "question": {**BIN, "status": "open", "my_forecasts": {"latest": {"x": 1}}}})), [])
        self.assertEqual(len(list(bot.unpack({"id": 1, "question": {**BIN, "status": "open", "my_forecasts": {"latest": None}}}))), 1)

    def test_groups_are_unpacked(self):
        post = {"id": 5, "title": "G", "group_of_questions": {"resolution_criteria": "rc", "questions": [
            {"id": 1, "type": "binary", "label": "A", "status": "open"}, {"id": 2, "type": "binary", "label": "B", "status": "closed"}]}}
        qs = list(bot.unpack(post))
        self.assertEqual([(q["id"], q["title"], q["resolution_criteria"]) for q in qs], [(1, "G: A", "rc")])

    def test_paging_stops_when_next_is_always_present(self):
        def fake(method, path, params=None, body=None):
            if path != "/posts/":
                return {"id": 9, "question": {**BIN, "status": "open"}}
            if params["offset"] > 300:
                raise AssertionError("paging never stops")
            return {"next": "https://more", "results": [{"id": 9, "question": dict(BIN)}] if params["offset"] == 0 else []}
        with mock.patch.object(bot, "api", side_effect=fake):
            self.assertEqual(len(bot.open_questions("bot-testing-area")), 1)

    def test_daily_limit_holds_questions_back(self):
        bot.log(tournament="t", question_id=1, type="binary", status="submitted", cost_usd="8.1", seconds=1)
        with mock.patch.object(bot, "open_questions", return_value=[dict(BIN)]), mock.patch.object(bot, "ask") as ask, \
                mock.patch.object(sys, "argv", ["bot.py", "--tournament", "minibench", "--submit"]):
            with self.assertRaises(SystemExit):
                bot.main()
            ask.assert_not_called()

    def test_preview_of_a_tournament_is_refused(self):
        r = subprocess.run([sys.executable, "bot.py", "--tournament", "spring-futureeval-2027"], capture_output=True, text=True,
                           cwd=pathlib.Path(__file__).parent)
        self.assertIn("Refused", r.stderr)

    def test_token_is_not_passed_to_the_agent(self):
        with mock.patch.object(bot.subprocess, "run", return_value=mock.Mock(stdout='{"structured_output":{},"total_cost_usd":0}')) as run:
            bot.ask(dict(BIN))
        self.assertNotIn("METACULUS_TOKEN", run.call_args.kwargs["env"])


if __name__ == "__main__":
    unittest.main()
