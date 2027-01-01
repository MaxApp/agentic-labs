# Agentic Programming and Applications

## Introduction

Agentic programming builds software in which an AI model works toward a goal through a sequence of decisions and actions. Instead of returning one response and stopping, an agentic workflow can break a task into multiple steps, use tools, check the results and revise it by iteration.

Degrees of autonomy range from agent-assisted recommendations to agents that independently plan and execute actions within defined limits.

## Common design patterns

Common agentic workflow design patterns include:

1. **Reflection:** The model reviews an output against criteria or feedback, finds weaknesses, and revises it.
2. **Tool use:** The model calls tools such as search, databases, APIs or code execution to gather information or perform actions.
3. **Planning:** The model breaks a goal into multiple steps, executes them and adapts the plan as needed.
4. **Multi-agent collaboration:** Multiple agents take on different roles and combine or critique their work. Collaboration can help with complex tasks, but may also add cost, delay and errors.

### Highly autonomous agent patterns

* **Code generation and execution:** In addition to calling predefined tools, the agent can write code for a task-specific operation and execute it as a tool. This makes actions more flexible, but generated code should run in a restricted environment with limited permissions, resource limits and validation of its inputs and effects.

* **Multi-agent communication architectures:** Agents can coordinate in different ways:
   - **Coordinator:** A lead agent delegates tasks, gathers results and resolves conflicts. This is easy to supervise, but the coordinator can become a bottleneck.
   - **Pipeline:** Agents pass work and intermediate results in sequence. This suits tasks with clear stages, but errors can propagate downstream.
   - **Peer-to-peer:** Agents communicate directly to negotiate, critique or share findings. This supports flexible collaboration, but coordination and conflict resolution are harder.
   - **Shared workspace:** Agents publish findings and read shared state. This supports parallel work, but requires clear ownership and safeguards against conflicting updates.

Choose the simplest architecture and autonomy level that fit the task. Evaluate the complete workflow, keep actions observable, validate generated code and agent outputs, define clear stopping conditions, and require human approval for consequential or irreversible operations.

## Projects 

### Agentic programming with Openai API

This first lab introduces agentic programming through direct calls to the OpenAI-compatible API, without relying on agent frameworks such as LangChain or CrewAI. The [openai_api](openai_api) directory demonstrates the underlying workflow primitives: maintaining chat history, requesting tool calls and executing them locally, requiring human approval before actions, running generated Python code, and coordinating roles in a simple multi-agent report generator. Building these patterns from basic API calls makes the model-action loop and application-controlled state explicit.

