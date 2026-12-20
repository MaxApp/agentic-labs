# OpenAI API usages

The project demonstrates how OpenAI SDK is used in common ways. it shows how to build applications for variety of tasks:

* summarizing
* inferring
* transforming
* expanding

## Prompt Engineering

Prompt engineering is the process of designing clear instructions that guide an OpenAI model toward the desired response. With the OpenAI SDK, prompts are typically provided through message roles such as system, developer, and user, and can include context, constraints, and examples. A well-designed prompt makes SDK calls more reliable and easier to control.

**Principle 1**: Write clear and specific instructions

**Principle 2**: Give the model time to think (**CoT** - chain-of-thought)

Some practical instructions:

1. Use delimiters
2. Ask for structured output
3. Use few-shot prompting

