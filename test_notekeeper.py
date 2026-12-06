"""Unit tests for the search_notes tool logic.

No model, no network, no OpenMinion import: these tests exercise the
pure search function only, so they run in any environment.
"""

import unittest

from notekeeper import search_notes_raw


class SearchNotesTests(unittest.TestCase):
    def test_prize_split_finds_hackathon_note(self):
        result = search_notes_raw("What is the Cortensor Hackathon prize split?")
        self.assertIn("cortensor-hackathon.md", result)
        self.assertIn("$500", result)

    def test_key_free_providers_finds_providers_note(self):
        result = search_notes_raw("Which providers can I use without an API key?")
        self.assertIn("providers.md", result)
        self.assertIn("Ollama", result)

    def test_no_match_says_so_plainly(self):
        result = search_notes_raw("zebra quantum banana")
        self.assertIn("No note mentions", result)

    def test_empty_query_is_handled(self):
        result = search_notes_raw("   ")
        self.assertIn("No search terms", result)

    def test_top_k_is_respected(self):
        result = search_notes_raw("provider model", top_k=1)
        self.assertEqual(result.count("[providers.md]") + result.count("[openminion-sdk.md]"), 1)

    def test_results_are_deterministic(self):
        query = "sessions and history"
        self.assertEqual(search_notes_raw(query), search_notes_raw(query))

    def test_title_match_outranks_body_match(self):
        # "sessions" is the title of sessions.md and only a body word elsewhere.
        result = search_notes_raw("sessions")
        first_line = result.splitlines()[0]
        self.assertIn("sessions.md", first_line)


if __name__ == "__main__":
    unittest.main()
