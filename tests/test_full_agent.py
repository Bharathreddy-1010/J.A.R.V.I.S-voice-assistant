import unittest
from engine.tools.registry import tool_registry
from engine.agent.context import context_manager
from engine.agent.permissions import permission_manager
from engine.agent.memory import memory_manager
from engine.agent.orchestrator import orchestrator


class TestFullAgenticJARVIS(unittest.TestCase):

    def test_tool_count_and_schemas(self):
        tools = tool_registry.list_tools()
        self.assertGreaterEqual(len(tools), 40)
        schemas = tool_registry.get_schemas()
        self.assertEqual(len(schemas), len(tools))

    def test_fast_path_intents(self):
        # Time
        res = orchestrator.process_fast_path("tell me the time")
        self.assertIn("The current time is", res)

        # Date
        res = orchestrator.process_fast_path("today's date")
        self.assertIn("Today is", res)

        # Volume
        res = orchestrator.process_fast_path("set volume to 50")
        self.assertIn("Volume set to 50%", res)

    def test_file_tools(self):
        create_res = tool_registry.execute("create_file", path="scratch_test.txt", content="Jarvis agent test")
        self.assertTrue(create_res.success)

        read_res = tool_registry.execute("read_file", path="scratch_test.txt")
        self.assertTrue(read_res.success)
        self.assertEqual(read_res.data["content"], "Jarvis agent test")

        del_res = tool_registry.execute("delete_file", path="scratch_test.txt")
        self.assertTrue(del_res.success)

    def test_notes_tool(self):
        note_res = tool_registry.execute("search_notes", query="Date")
        self.assertTrue(note_res.success)

    def test_email_tool(self):
        email_res = tool_registry.execute("list_recent_emails", limit=2)
        self.assertTrue(email_res.success)
        self.assertGreater(email_res.data["count"], 0)

    def test_web_search_tool(self):
        web_res = tool_registry.execute("search_web", query="Artificial Intelligence")
        self.assertTrue(web_res.success)
        self.assertGreater(len(web_res.data["results"]), 0)

    def test_memory_tools(self):
        set_res = tool_registry.execute("remember_preference", key="favorite_agent", value="Jarvis 2.0")
        self.assertTrue(set_res.success)

        recall_res = tool_registry.execute("recall_preference", key="favorite_agent")
        self.assertTrue(recall_res.success)
        self.assertIn("Jarvis 2.0", recall_res.data["value"])

        # Clean up
        memory_manager.delete("favorite_agent")

    def test_context_resolution(self):
        context_manager.set_entity("last_contact", {"name": "Tony Stark", "phone": "+919999999999"})
        resolved = context_manager.resolve_reference("send message to him")
        self.assertIn("Tony Stark", resolved)


if __name__ == "__main__":
    unittest.main()
