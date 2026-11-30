# Flask API layer: receives chat messages, asks the LLM router for a plan,
# runs the plan through the MCP server, and returns the result.

import os
import sys

from flask import Flask, request, jsonify
from flask_cors import CORS

# Make the project root importable so "mcp_server" and "backend" can be found
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp_server.server import mcp_server
from backend.llm_router import route_request

app = Flask(__name__)
CORS(app)

# Only these tools can ever run, no matter what the LLM returns
ALLOWED_TOOLS = {
    "generate_treble_clef",
    "generate_bass_clef",
    "generate_mixed_clef",
    "answer_piano_question",
}


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy", "message": "Piano Worksheet App is running"})


@app.route("/chat", methods=["POST"])
def chat():
    try:
        message = request.json.get("message", "")

        # 1. The LLM decides what to do
        plan = route_request(message)
        tool = plan.get("tool")
        args = plan.get("arguments", {})

        # 2. Plain answer, no tool needed
        if tool == "none":
            return jsonify({"response": args.get("reply", "")})

        # 3. Question tool (RAG): takes text, not a count, so it has its own path
        if tool == "answer_piano_question":
            mcp_response = mcp_server.process_request({
                "jsonrpc": "2.0",
                "method": "tools/call",
                "params": {"name": tool, "arguments": {"question": args.get("question", message)}},
                "id": 1,
            })
            if "error" in mcp_response:
                return jsonify({"error": mcp_response["error"]["message"]}), 500
            return jsonify({
                "response": mcp_response["result"]["text"],
                "sources": mcp_response["result"]["data"]["sources"],
            })

        # 4. Validate the worksheet plan before running anything
        if tool not in ALLOWED_TOOLS:
            return jsonify({"error": f"Unknown tool: {tool}"}), 400
        num = max(1, min(int(args.get("num_problems", 10)), 20))

        # 5. Run the worksheet tool through the MCP server
        mcp_response = mcp_server.process_request({
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {"name": tool, "arguments": {"num_problems": num}},
            "id": 1,
        })

        if "error" in mcp_response:
            return jsonify({"error": mcp_response["error"]["message"]}), 500

        return jsonify({
            "response": mcp_response["result"]["text"],
            "data": mcp_response["result"]["data"],
        })

    except Exception as e:
        print(f"Error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/tools", methods=["GET"])
def list_tools():
    mcp_response = mcp_server.process_request({"jsonrpc": "2.0", "method": "tools/list", "id": 1})
    return jsonify(mcp_response["result"])


if __name__ == "__main__":
    print("\nPiano Worksheet Generator")
    print("Server running on: http://localhost:5001\n")
    app.run(debug=True, port=5001)
