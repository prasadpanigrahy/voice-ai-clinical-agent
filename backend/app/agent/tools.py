from app.engine.scheduler import AppointmentScheduler
import datetime

class AgentTools:
    def __init__(self, scheduler: AppointmentScheduler):
        self.scheduler = scheduler

    def get_tool_definitions(self) -> list:
        """Returns standard Open-AI structural function schemas for tracking mappings."""
        return [
            {
                "name": "check_availability",
                "description": "Checks the available slots for a specific medical specialist specialization.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "specialization": {"type": "string", "description": "e.g., cardiologist, dermatologist"},
                        "date": {"type": "string", "description": "ISO date format YYYY-MM-DD"}
                    },
                    "required": ["specialization", "date"]
                }
            }
        ]

    async def execute_tool(self, tool_name: str, arguments: dict) -> dict:
        """Routes conversational agent intents directly into the local execution logic layers."""
        if tool_name == "check_availability":
            date_obj = datetime.date.fromisoformat(arguments["date"])
            return await self.scheduler.check_availability(arguments["specialization"], date_obj)
        raise ValueError(f"Tool target implementation '{tool_name}' not found.")