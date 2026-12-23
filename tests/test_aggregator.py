import unittest
from src.aggregator import extract_bounty_usd


class TestBountyAggregator(unittest.TestCase):
    def test_title_priority_prevents_pool_inflation(self):
        usd = extract_bounty_usd("Fix UI state bug - 5 U", [], "Total bounty pool: $1000 monthly budget")
        self.assertEqual(usd, 5.0)

    def test_sats_and_usdc_parsing(self):
        self.assertEqual(extract_bounty_usd("Lightning fix 5000 sats", [], ""), 4.5)
        self.assertEqual(extract_bounty_usd("Add parser", [], "Bounty reward: 15 USDC"), 15.0)


if __name__ == "__main__":
    unittest.main()
