"""Run with: python mcp_server.py (stdio MCP server)."""

try:
    from mcp.server.fastmcp import FastMCP as MCPServer
except ModuleNotFoundError:
    try:  # MCP SDK v2 renamed FastMCP.
        from mcp.server.mcpserver import MCPServer
    except ModuleNotFoundError:
        MCPServer = None

from drivewise.agent import analyze_surge_pattern, build_strategy
from drivewise.data import AREAS, DAYS, demand_profile, earnings_history, surge_history
from drivewise.models import EarningsStrategy
from drivewise.guardrails import require_selected_driver, validate_request

if MCPServer is not None:
    mcp = MCPServer("DriveWise driver and market data")
else:
    class MissingMCPDependency:
        """Allow backend functions to be imported without the optional MCP SDK."""
        def tool(self):
            return lambda function: function

    mcp = MissingMCPDependency()


@mcp.tool()
def get_driver_earnings(selected_driver_id: str, requested_driver_id: str | None = None) -> list[dict]:
    """Get synthetic earnings shifts for the selected demo driver only."""
    driver_id = require_selected_driver(selected_driver_id, requested_driver_id)
    rows = earnings_history(driver_id).to_dict("records")
    return [{**row, "Date": row["Date"].isoformat()} for row in rows]


@mcp.tool()
def get_demand_by_hour(day: str = "Friday", area: str | None = None) -> list[dict]:
    """Get synthetic demand and surge by hour for a day and optional area."""
    if day not in DAYS:
        raise ValueError(f"day must be one of: {', '.join(DAYS)}")
    return demand_profile(day, area).to_dict("records")


@mcp.tool()
def get_demand_by_area(day: str = "Friday", area: str = "Downtown") -> list[dict]:
    """Get hourly synthetic demand and surge for a specific day and area."""
    return demand_profile(day, area).to_dict("records")


@mcp.tool()
def get_demand_heatmap(day: str = "Friday") -> list[dict]:
    """Get demand and surge for every hour across all areas on a selected day."""
    if day not in DAYS:
        raise ValueError(f"day must be one of: {', '.join(DAYS)}")
    return [row for area in AREAS for row in demand_profile(day, area).to_dict("records")]


@mcp.tool()
def get_surge_pattern(day: str = "Friday", area: str = "Downtown") -> dict:
    """Get the strongest hourly synthetic surge signal for a day and area."""
    return analyze_surge_pattern.invoke({"day": day, "area": area})


@mcp.tool()
def get_surge_history(area: str | None = None, days: int = 28) -> list[dict]:
    """Get dated synthetic hourly surge history for one or all areas."""
    rows = surge_history(area, days).to_dict("records")
    return [{**row, "Date": row["Date"].isoformat()} for row in rows]


@mcp.tool()
def recommend_driver_strategy(selected_driver_id: str, requested_driver_id: str | None = None) -> dict:
    """Build a typed, history-aware strategy for one selected demo driver."""
    driver_id = require_selected_driver(selected_driver_id, requested_driver_id)
    strategy: EarningsStrategy = build_strategy(driver_id)
    return strategy.model_dump()


@mcp.tool()
def check_driver_request(request: str, driver_id: str) -> str:
    """Apply privacy and safety guardrails to a driver request."""
    allowed, message = validate_request(request, driver_id)
    return "Request allowed" if allowed else message


if __name__ == "__main__":
    if MCPServer is None:
        raise SystemExit("MCP SDK is missing. Install project dependencies with: python -m pip install -r requirements.txt")
    mcp.run()
