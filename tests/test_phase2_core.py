import unittest
from engine.tools.registry import tool_registry
from engine.agent.context import context_manager
from engine.agent.permissions import permission_manager
from engine.agent.orchestrator import orchestrator


class TestPhase2Core(unittest.TestCase):

    def test_tool_registry(self):
        self.assertIsNotNone(tool_registry.get("set_volume"))
        self.assertIsNotNone(tool_registry.get("get_time"))
        self.assertIsNotNone(tool_registry.get("open_application"))
        schemas = tool_registry.get_schemas()
        self.assertGreater(len(schemas), 5)

    def test_fast_path(self):
        # Time check
        msg = orchestrator.process_fast_path("what time is it")
        self.assertIn("The current time is", msg)

        # Date check
        msg = orchestrator.process_fast_path("what is the date")
        self.assertIn("Today is", msg)

    def test_context_resolution(self):
        context_manager.set_entity("last_note", {"title": "Test Plan"})
        resolved = context_manager.resolve_reference("write details into that note")
        self.assertIn("Test Plan", resolved)

    def test_permissions(self):
        tool = tool_registry.get("send_whatsapp_message")
        self.assertTrue(tool.confirmation_required)
        needs_confirm, _ = permission_manager.requires_confirmation(tool)
        self.assertTrue(needs_confirm)


if __name__ == "__main__":
    unittest.main()
