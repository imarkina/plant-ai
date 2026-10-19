# app/agent/mcp_adapter.py
from google.genai import types


def mcp_tools_to_gemini(mcp_tools: list) -> types.Tool:
    """Превращает описания инструментов MCP в карточки для Gemini."""
    function_declarations = []
    for tool in mcp_tools:
        function_declarations.append(
            types.FunctionDeclaration(
                name=tool.name,
                description=tool.description,
                parameters_json_schema=tool.input_schema,
            )
        )
    return types.Tool(function_declarations=function_declarations)
