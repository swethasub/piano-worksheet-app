"""MCP Server - Routes requests to Piano Tools and RAG tools"""

from mcp_server.piano_tools import piano_tools
from mcp_server.rag_tools import answer_piano_question


class PianoMCPServer:
    def __init__(self):
        self.version = "1.0"
        self.tools_registry = {
            "generate_treble_clef": {
                "name": "generate_treble_clef",
                "description": "Generate Treble Clef worksheet",
            },
            "generate_bass_clef": {
                "name": "generate_bass_clef",
                "description": "Generate Bass Clef worksheet",
            },
            "generate_mixed_clef": {
                "name": "generate_mixed_clef",
                "description": "Generate mixed clef worksheet",
            },
            "answer_piano_question": {
                "name": "answer_piano_question",
                "description": "Answer piano questions from the teaching notes",
            },
        }

    def process_request(self, request):
        method = request.get("method")
        params = request.get("params", {})
        request_id = request.get("id")

        if method == "tools/list":
            return self._list_tools(request_id)
        elif method == "tools/call":
            return self._call_tool(params, request_id)
        else:
            return self._error(f"Unknown method: {method}", request_id)

    def _list_tools(self, request_id):
        return {
            "jsonrpc": "2.0",
            "result": {"tools": list(self.tools_registry.values())},
            "id": request_id,
        }

    def _call_tool(self, params, request_id):
        tool_name = params.get("name")
        arguments = params.get("arguments", {})

        try:
            if tool_name == "generate_treble_clef":
                result = piano_tools.generate_treble_clef(arguments.get("num_problems", 10))
                text = f"Treble Clef Worksheet: {result['total_problems']} problems generated"
            elif tool_name == "generate_bass_clef":
                result = piano_tools.generate_bass_clef(arguments.get("num_problems", 10))
                text = f"Bass Clef Worksheet: {result['total_problems']} problems generated"
            elif tool_name == "generate_mixed_clef":
                result = piano_tools.generate_mixed_clef(arguments.get("num_problems", 10))
                text = f"Mixed Clef Worksheet: {result['total_problems']} problems generated"
            elif tool_name == "answer_piano_question":
                result = answer_piano_question(arguments.get("question", ""))
                return {
                    "jsonrpc": "2.0",
                    "result": {"type": "text", "text": result["answer"], "data": result},
                    "id": request_id,
                }
            else:
                return self._error(f"Unknown tool: {tool_name}", request_id)

            return {
                "jsonrpc": "2.0",
                "result": {"type": "text", "text": text, "data": result},
                "id": request_id,
            }
        except Exception as e:
            return self._error(str(e), request_id)

    def _error(self, message, request_id):
        return {
            "jsonrpc": "2.0",
            "error": {"code": -32603, "message": message},
            "id": request_id,
        }


mcp_server = PianoMCPServer()

