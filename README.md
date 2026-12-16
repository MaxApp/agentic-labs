# Agentic Programming and Applications

## Introduction

Agentic programming builds software in which an AI model works toward a goal through a sequence of decisions and actions. Instead of returning one response and stopping, an agentic workflow can break a task into steps, use tools, check the results, and adjust its approach. The workflow typically combines a model with instructions, context or state, available tools, and rules for when to continue, stop, or ask a person for help.

Agentic systems range from assistants that recommend the next step to workflows that perform several steps with limited supervision. They are useful for tasks involving multiple stages, changing information, or feedback, such as research and analysis, software development, customer support, business operations, and personal assistants. Greater autonomy does not guarantee correctness, so workflows should be tested and given appropriate limits and human oversight.

## Common design patterns

A workflow can use one or combine several of these patterns:

1. **Reflection:** The model reviews an output against criteria or feedback, finds weaknesses, and revises it. For example, it can check a draft for unsupported claims before returning it.
2. **Tool use:** The model calls tools such as search, databases, APIs, or code execution to gather information or perform actions. Limit tool permissions and require confirmation for consequential actions.
3. **Planning:** The model breaks a goal into steps, executes them, and adapts the plan as it learns more. A research workflow might gather sources, compare evidence, and then prepare a summary.
4. **Multi-agent collaboration:** Multiple agents take on different roles and combine or critique their work. For example, one agent can collect sources while another checks the evidence. Collaboration can help with complex tasks, but may also add cost, delay, and errors.

Choose the simplest pattern that meets the task's needs. Evaluate the complete workflow, define clear stopping conditions, and keep a person involved when errors could have significant consequences.
