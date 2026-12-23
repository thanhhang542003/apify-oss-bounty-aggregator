import unittest
from src.aggregator import extract_bounty_usd, extract_usd_amount, parse_lightning_rsc_html, parse_opire_rows


class TestBountyAggregator(unittest.TestCase):
    def test_title_priority_prevents_pool_inflation(self):
        usd = extract_bounty_usd("Fix UI state bug - 5 U", [], "Total bounty pool: $1000 monthly budget")
        self.assertEqual(usd, 5.0)

    def test_sats_and_usdc_parsing(self):
        self.assertEqual(extract_bounty_usd("Lightning fix 5000 sats", [], ""), 4.5)
        self.assertEqual(extract_bounty_usd("Add parser", [], "Bounty reward: 15 USDC"), 15.0)

    def test_url_percent20_usdc_not_parsed_as_20(self):
        url_txt = "Draft https://example.com/post?title=fix%20USDC&body=hello bounty 2 USDC"
        self.assertEqual(extract_usd_amount(url_txt), 2.0)

    def test_direct_opire_and_lightning_parsers(self):
        op = parse_opire_rows([{
            "url": "https://github.com/org/repo/issues/7",
            "title": "Add test",
            "pendingPrice": {"value": 1500, "unit": "USD_CENT"},
            "claimerUsers": [],
            "tryingUsers": [],
        }])
        self.assertEqual(len(op), 1)
        self.assertEqual(op[0]["amountUsd"], 15.0)
        rsc = '{"id":"1","title":"Fix bug","html_url":"https://github.com/org/app/issues/3","is_closed":false,"winner_id":null,"claimed_at":null,"total_reward_sats":5000,"unlocked_total_rewards":5000,"unexpired_total_rewards":5000}'
        lb = parse_lightning_rsc_html(rsc, btc_usd=90000.0)
        self.assertEqual(len(lb), 1)
        self.assertEqual(lb[0]["amountUsd"], 4.5)


if __name__ == "__main__":
    unittest.main()
