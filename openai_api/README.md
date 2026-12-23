# OpenAI API usages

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


