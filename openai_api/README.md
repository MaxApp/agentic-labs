# OpenAI API Examples

The OpenAI API standard has become an important interface in modern AI applications. Many model providers offer OpenAI-compatible APIs, allowing applications to use a relatively consistent request and response format across vendors and simplify switching or combining AI services.

This project demonstrates common ways to use OpenAI-compatible APIs to build applications for a variety of tasks. The most widely used is:

* **/v1/chat/completions:** chat-based interaction endpoint, where applications send a sequence of messages and receive model-generated responses. It supports conversational applications, instructions, structured output and tool calls.
* **/v1/responses:** agent-based interaction endpoint, which provides a unified interface for generating model output, using tools and maintaining state across multiple turns of agent workflow.

The OpenAI-compatible ecosystem also includes important APIs for specialized workloads:

- **/v1/moderations** checks text or images for safety-related categories and can help applications detect harmful or policy-violating content before or after generation.
- **/v1/realtime** enables low-latency, bidirectional voice and text interactions over a persistent connection.
- **/v1/embeddings** converts text or other supported inputs into vector representations for search, clustering and retrieval-augmented generation.
- **/v1/audio** provides speech synthesis and transcription capabilities.
- **/v1/images** supports image generation and image editing workflows.

Based on these APIs, we built several applications to demonstrate how they are used in workflows.

### Simple Chatbot

[simple_chatbot.py](simple_chatbot.py) demonstrates a terminal chatbot built on `chat.completions.create`. It sends a system prompt and the complete conversation history with each request, enabling the model to retain context across turns. Responses are requested in streaming mode and printed incrementally as they arrive. The loop continues until the user enters blank input.

### Base Model with Tool Calling

[tool_use.py](tool_use.py) demonstrates function-calling with a base model. The application declares `get_current_time` as an available tool and uses `tool_choice="auto"` to let the model decide whether to call it.

When the model requests the tool, the application:

1. Adds the tool call to the conversation.
2. Executes `get_current_time` locally.
3. Sends the result back with a `tool` message.
4. Calls the model again until it produces a normal text response.

This pattern gives a stateless base model access to local or real-time information while keeping tool execution under application control.

### Human-in-the-Loop Tool Approval

There are two approval demos:

- **Terminal CLI:** runs the approval flow entirely in the terminal.
- **Server-backed API:** provides an authenticated FastAPI application with session-based approval.

#### Terminal CLI Demo

[tool_approval_cli.py](tool_approval_cli.py) demonstrates the approval flow directly in a terminal, without starting a web server. Run it with `python tool_approval_cli.py` from the `openai_api` directory.

When the model requests `get_current_time`, the script displays the tool and its arguments and waits for your decision. Enter `y` or `yes` to run it; any other input denies the call. The result or denial is then sent back to the model, which continues the conversation. Enter a blank prompt to quit.

#### Server-Backed API Demo

[tool_approval.py](tool_approval.py) demonstrates a small server-backed AI application, not just a tool-calling example. FastAPI exposes an HTTP interface around an OpenAI-compatible LLM (configured here to use OpenRouter), while the server manages authenticated chat sessions and controls when requested tools are executed.

If the model requests `get_current_time`, the server pauses and returns the pending call. A person must approve or deny it before the conversation continues.

Configure the JWT signing secret and login account in the environment before starting the server:

```powershell
$env:JWT_SECRET_KEY="<a-long-random-secret>"
$env:JWT_ACCESS_TOKEN_EXPIRE_MINUTES="30"
$env:AUTH_USERNAME="demo"
$env:AUTH_PASSWORD="change-me"
```

For a hashed password instead of `AUTH_PASSWORD`, set `AUTH_PASSWORD_HASH` to a bcrypt hash. `JWT_SECRET_KEY` should be a long, random secret.

Authenticate with `POST /login`:

```json
{"username": "demo", "password": "change-me"}
```

The response contains a short-lived bearer access token. Include it on the protected `/request`, `/approve`, and `/logout` endpoints:

```text
Authorization: Bearer <access_token>
```

Send a prompt to `POST /request` to start a session:

```json
{"user_prompt": "What time is it?"}
```

The server returns a `session_id`, which identifies the conversation. Include it in later `/request` calls to continue that session. Sessions are associated with the authenticated user from the JWT, so a different user cannot continue or approve calls in another user's session.

If the model asks to use the time tool, the response also contains `status: "approval_required"` and a `pending_tools` list. Approve or deny a pending call by sending its `tool_id` and the same `session_id` to `POST /approve`:

```json
{"session_id": "<session_id from the response>", "tool_id": 1, "approved": true}
```

Set `approved` to `false` to deny the call. After the decision, the server resumes the model and returns its response, or another pending tool call if requested. Call `POST /logout` to revoke the current access token. Session data and revoked-token state are held in memory and are lost when the server stops.

### Base Model with Code Execution

[code_exec.py](code_exec.py) demonstrates a two-stage workflow for answering math requests. The model first generates a short Python script for the requested calculation. The application writes the script to a temporary file, runs it in a separate Python process with a timeout and character limitation, then sends the stdout or execution error back to the model. The model uses that result to produce the final answer.

Its subprocess is isolated by a temporary working directory and restricted Python environment, but it is explicitly **not** a security sandbox; generated code must not be run with untrusted inputs or beyond a properly isolated execution boundary.

### Multi-Agent Report Generator

[multi_agents.py](multi_agents.py) demonstrates a team workflow that turns a
user's tourism request into a researched Markdown report. The team consists of
four roles:

- **Team manager:** plans and coordinates the workflow.
- **Websearcher:** gathers current tourism information from the internet.
- **Copywriter:** turns the research into a Markdown draft.
- **Reviewer:** checks and polishes the draft into the final report.

To enable internet research, the example configures the third-party `Tavily`
client and adds search and page-extraction tools that the model can request.
The application executes those tools and returns their results to the
websearcher. Each role's output is logged on a separate line.


